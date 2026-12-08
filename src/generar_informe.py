"""Genera el borrador del informe de Josué y Max desde resultados reales completos."""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'outputs'
def leer(path):
    if not path.exists(): return []
    with path.open(encoding='utf-8',newline='') as f: return list(csv.DictReader(f))
def pct(v): return f'{100*float(v):.2f}%' if v not in (None,'') else 'no definida'
def num(v): return f'{float(v):.3f}' if v not in (None,'') else 'no definido'
def tabla(rows,keys):
    return '\n'.join(['| '+' | '.join(keys)+' |','| '+' | '.join(['---']*len(keys))+' |']+['| '+' | '.join(str(r.get(k,'')).replace('|','/') for k in keys)+' |' for r in rows])
def main():
    s=['# Informe técnico parcial — Josué y Max','## Problema y motivación','Identificar tipos de accesorios que aparecen juntos en el historial de reseñas verificadas de usuarios de Amazon. El análisis puede orientar recomendaciones, pero no demuestra que los productos se compren en la misma orden ni predice compras futuras.','## Arquitectura','Consultar `arquitectura.md` para el diagrama del pipeline completo. Spark local, capas Bronze, Silver y Gold en Parquet; EDA en Spark SQL, reglas FP-Growth y CSV para el dashboard.','## Dataset y volumen','Amazon Reviews 2023, categoría Cell Phones and Accessories. Resultados de ingesta suministrados por Kevin:']
    ing=leer(OUT/'ingesta_resumen.csv')
    if ing:
        rows=[{'tabla':r['tabla'],'registros':r['registros'],'JSONL GiB':num(r['gb_json']),'Parquet GiB':num(r['gb_parquet']),'reducción':pct(1-float(r['gb_parquet'])/float(r['gb_json']))} for r in ing]
        s.append(tabla(rows,list(rows[0])))
    can=leer(OUT/'canastas_tamano.csv')
    if can:
        n=sum(int(r['count']) for r in can); m=sum(int(r['count']) for r in can if int(r['n_tipos'])>=2)
        s.append(f'Según el resumen de Kevin, existen {n:,} canastas con 1+ tipos; {m:,} ({m/n:.2%}) tienen 2+ tipos y son elegibles para el modelo.')
    s+=['## EDA y almacenamiento','Las consultas usan Spark SQL sobre tablas externas, con particiones por año en Silver completa. Se comparan tamaños y tiempos con agregaciones equivalentes y mediana de repeticiones. `store` es un indicador de tienda o marca, no marca confirmada.']
    alcance=leer(OUT/'eda'/'alcance.csv'); resumen=leer(OUT/'eda'/'resumen.csv')
    if alcance and resumen and alcance[0]['modo']=='completo':
        s.append(tabla(resumen,list(resumen[0])))
        for name,cols in [('resenas_anio',['anio','count']),('estrellas',['rating','count']),('compras_verificadas',['verified_purchase','count']),('tipos_accesorio',['tipo_producto','count']),('top_productos',['parent_asin','producto','count']),('top_marcas',['marca_tienda','count']),('tamano_canastas',['n_tipos','count'])]:
            r=leer(OUT/'eda'/(name+'.csv'))
            if r:
                s+=['### '+name.replace('_',' ').capitalize(),tabla(r[:10] if name.startswith('top') else r,cols)]
        a=leer(OUT/'eda'/'almacenamiento.csv')
        if a:
            rows=[{k:num(v) if k in ['gib_jsonl','gib_parquet','seg_jsonl','seg_parquet','speedup_lectura'] else v for k,v in x.items()} for x in a]
            s+=['### Comparación de lectura',tabla(rows,['tabla','gib_jsonl','gib_parquet','seg_jsonl','seg_parquet','speedup_lectura'])]
        else: s.append('PENDIENTE: benchmark de lectura sobre JSONL y bronze completos.')
    else: s.append('PENDIENTE: ejecutar 04 sobre Silver y Gold completos. No hay resultados EDA completos verificados en este paquete.')
    s+=['## Modelo FP-Growth y métricas','Se ajusta FP-Growth con usuarios de entrenamiento (~80%) y se valida sobre usuarios distintos (~20%), mediante hash determinista. Configuración principal fijada antes de usar prueba: minSupport=0.005 y minConfidence=0.2. Se prueban nueve combinaciones sin seleccionar con test. Soporte=N(A∩B)/N; confianza=N(A∩B)/N(A); línea base=N(B)/N; lift=confianza/línea base.']
    ac=leer(OUT/'modelo'/'alcance.csv'); r=leer(OUT/'modelo'/'p_condicional.csv')
    if ac and r and ac[0]['modo']=='completo':
        m=[x for x in r if x['split']=='test' and x['poblacion']=='2+ tipos'][0]
        s.append(f"En prueba (usuarios con 2+ tipos), P(funda | cargador) = {pct(m['confianza'])}, frente a P(funda) = {pct(m['prob_base'])}; lift = {num(m['lift'])}. Se observaron {m['n_ambos']} usuarios con ambos tipos de {m['n_antecedente']} con cargador. Regla aceptada por FP-Growth: {m['regla_en_modelo']}.")
        s.append(tabla([{**x,'confianza':pct(x['confianza']),'prob_base':pct(x['prob_base']),'soporte':pct(x['soporte']),'lift':num(x['lift'])} for x in r],['split','poblacion','n','n_antecedente','n_ambos','soporte','confianza','prob_base','lift']))
        exp=leer(OUT/'modelo'/'experimentos.csv')
        if exp: s.append(tabla(exp,['minSupport','minConfidence','itemsets','reglas','regla_objetivo']))
        reglas=leer(OUT/'modelo'/'reglas.csv')
        if reglas: s.append(tabla(sorted(reglas,key=lambda x:float(x['lift']),reverse=True)[:10],['antecedente','consecuente','soporte','confianza','lift','confianza_test','lift_test']))
        l=m['lift']; conclusion='No se puede calcular el lift por falta de denominador.' if not l else ('Se observa asociación positiva frente a la línea base.' if float(l)>1 else 'No se observa asociación positiva frente a la línea base.')
        s+=['## Conclusión del modelo',conclusion+' El resultado está condicionado a la población analizada y no prueba causalidad.']
    else: s.append('PENDIENTE: ejecutar 05 sobre Gold completo; no se cuenta con una probabilidad de Amazon calculada en este paquete.')
    s.append('## Visualizaciones')
    for img in sorted((OUT/'graficas').glob('*.png')): s.append(f'![{img.stem}](../outputs/graficas/{img.name})')
    s+=['## Conclusiones y trabajo futuro','El formato Parquet reduce el volumen almacenado respecto de JSONL en los resultados de ingesta disponibles. La comparación de tiempos debe ejecutarse para respaldar cualquier afirmación de velocidad. Las reseñas no equivalen a pedidos; el tipo se asigna mediante palabras clave y se excluyen tipos no reconocidos. La selección de canastas con 2+ tipos puede sesgar las probabilidades. Como mejora, analizar ventanas temporales, comprobar la clasificación con revisión manual y validar en un periodo posterior.','## Repositorio y reproducción','Código: `src/04_eda.py`, `src/05_modelo.py`, `src/graficas.py`, `notebooks/eda.ipynb`. Ver `README.md` y los documentos por etapa. El dashboard y la integración final corresponden a Kevin.']
    p=ROOT/'docs'/'informe_josue_max.md'; p.write_text('\n\n'.join(s)+'\n',encoding='utf-8'); print(p)
if __name__=='__main__': main()
