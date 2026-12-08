"""FP-Growth de Spark ML; ajuste en entrenamiento y evaluación por usuarios no vistos."""
import argparse
import time
from pyspark.sql import functions as F
from pyspark.storagelevel import StorageLevel
from pyspark.ml.fpm import FPGrowth
from config import get_spark
from analisis_comun import rutas, exigir, guardar_csv
from metricas_asociacion import medir

SOPORTES = (0.001, 0.005, 0.01)
CONFIANZAS = (0.1, 0.2, 0.4)
# Configuración principal fijada a priori; no se elige con el conjunto de prueba.
PRINCIPAL = (0.005, 0.2)
A,B = ['cargador'],['funda']
CAMPOS = ['n','n_antecedente','n_consecuente','n_ambos','soporte','confianza','prob_base','lift']


def patrones(df):
    return {tuple(row.items_tipo): row['count'] for row in df.groupBy('items_tipo').count().collect()}


def fila(m): return [m[k] for k in CAMPOS]


def preparar(spark,path):
    df = spark.read.parquet(str(exigir(path))).select('user_id','items_tipo')
    # La fuente debe contener una fila por usuario y listas sin repetición.
    invalidas = df.filter(F.col('user_id').isNull() | F.col('items_tipo').isNull() | (F.size('items_tipo') < 1) | (F.size('items_tipo') != F.size(F.array_distinct('items_tipo'))) | F.exists('items_tipo',lambda x: x.isNull())).limit(1).count()
    if invalidas: raise ValueError(f'Canastas inválidas en {path}')
    if df.groupBy('user_id').count().filter('count > 1').limit(1).count():
        raise ValueError(f'Usuarios duplicados en {path}')
    return df.withColumn('items_tipo',F.sort_array('items_tipo')).withColumn('split',F.when(F.pmod(F.xxhash64('user_id',F.lit(42)),F.lit(100)) < 80,'train').otherwise('test'))


def main():
    global A,B
    p=argparse.ArgumentParser(); g=p.add_mutually_exclusive_group()
    g.add_argument('--sample',action='store_true'); g.add_argument('--synthetic',action='store_true')
    p.add_argument('--particiones',type=int,default=8)
    p.add_argument('--antecedente', default='cargador')
    p.add_argument('--consecuente', default='funda')
    args=p.parse_args()
    A, B = [args.antecedente], [args.consecuente]
    if args.particiones < 1: p.error('particiones debe ser >= 1')
    if A == B: p.error('antecedente y consecuente deben ser distintos')
    _,gold,base=rutas(args.sample,args.synthetic); out=base/'modelo'
    exigir(gold/'canastas')
    spark=get_spark('05_modelo')
    df=None
    try:
        df=preparar(spark,gold/'canastas').persist(StorageLevel.DISK_ONLY)
        if df.filter(F.size('items_tipo')<2).limit(1).count(): raise ValueError('Gold canastas debe contener 2+ tipos')
        # Validar que los tipos elegidos existan en los datos
        tipos_validos={r[0] for r in df.select(F.explode('items_tipo')).distinct().collect()}
        for t in (A[0],B[0]):
            if t not in tipos_validos:
                raise ValueError(f"Tipo '{t}' no existe. Opciones: {', '.join(sorted(tipos_validos))}")
        print(f'Regla objetivo: {A[0]} -> {B[0]}')
        train=df.filter("split='train'").select('items_tipo')
        test=df.filter("split='test'").select('items_tipo')
        pt,pv=patrones(train),patrones(test)
        mt,mv=medir(pt,A,B),medir(pv,A,B)
        if not mt['n'] or not mv['n']: raise ValueError('División 80/20 vacía; requiere más usuarios')
        print('Usuarios train/test:', mt['n'],mv['n'])
        print('Regla directa train:',mt,'test:',mv)
        grid=[]; reglas_principales=[]; entrenado=False
        for soporte in SOPORTES:
            t=time.perf_counter()
            modelo=FPGrowth(itemsCol='items_tipo',minSupport=soporte,minConfidence=min(CONFIANZAS),numPartitions=args.particiones).fit(train)
            # El soporte y la confianza no se seleccionan usando prueba. Se ajusta una vez por soporte.
            itemsets=modelo.freqItemsets.count()
            reglas=modelo.associationRules.collect()
            tiempo=time.perf_counter()-t
            for conf in CONFIANZAS:
                aceptadas=[r for r in reglas if r.confidence >= conf]
                target=any(set(r.antecedent)==set(A) and set(r.consequent)==set(B) for r in aceptadas)
                principal=(soporte,conf)==PRINCIPAL
                grid.append((soporte,conf,itemsets,len(aceptadas),target,tiempo,principal))
                if principal:
                    entrenado=target
                    for r in aceptadas:
                        ant,con=sorted(r.antecedent),sorted(r.consequent)
                        tr,te=medir(pt,ant,con),medir(pv,ant,con)
                        soporte_spark = r.asDict().get('support', tr['soporte'])
                        if abs(tr['confianza']-r.confidence)>1e-8 or abs(tr['soporte']-soporte_spark)>1e-8 or abs(tr['lift']-r.lift)>1e-8:
                            raise ValueError('Métricas Spark y conteos de entrenamiento inconsistentes')
                        reglas_principales.append((' + '.join(ant),' + '.join(con),soporte_spark,r.confidence,r.lift,te['soporte'],te['confianza'],te['lift'],te['n_antecedente'],te['n_ambos']))
            print(f'minSupport={soporte}: {itemsets} itemsets; {len(reglas)} reglas con confianza >= {min(CONFIANZAS)}')
        reglas_principales.sort(key=lambda r:(-r[4],-r[3],r[0],r[1]))
        guardar_csv(out/'reglas.csv',['antecedente','consecuente','soporte','confianza','lift','soporte_test','confianza_test','lift_test','n_antecedente_test','n_ambos_test'],reglas_principales)
        guardar_csv(out/'experimentos.csv',['minSupport','minConfidence','itemsets','reglas','regla_objetivo','segundos_ajuste_y_reglas','principal'],grid)
        guardar_csv(out/'metricas.csv',['split','poblacion']+CAMPOS,[('train','2+ tipos',*fila(mt)),('test','2+ tipos',*fila(mv))])
        cond=[('train','2+ tipos',A[0],B[0],entrenado,*fila(mt)),('test','2+ tipos',A[0],B[0],entrenado,*fila(mv))]
        # Sensibilidad a excluir usuarios de un solo tipo: misma partición hash, solo test.
        todas=gold/'canastas_todas'
        if todas.is_dir() and any(todas.rglob('*.parquet')):
            general=preparar(spark,todas).filter("split='test'").select('items_tipo')
            mg=medir(patrones(general),A,B)
            cond.append(('test','1+ tipos',A[0],B[0],entrenado,*fila(mg)))
        guardar_csv(out/'p_condicional.csv',['split','poblacion','antecedente','consecuente','regla_en_modelo']+CAMPOS,cond)
        guardar_csv(out/'alcance.csv',['modo','semilla_hash','minSupport_principal','minConfidence_principal','nota'],[(('muestra' if args.sample else 'sintetico' if args.synthetic else 'completo'),42,*PRINCIPAL,'coocurrencia de tipos reseñados; no predicción temporal ni compras en la misma orden')])
        print('MODELO FINALIZADO',out)
    finally:
        if df is not None: df.unpersist()
        spark.stop()

if __name__=='__main__': main()