"""Visualizaciones reproducibles a partir de los CSV pequeños, sin arrancar Spark."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]

def graficas(base):
    base=Path(base); dest=base/'graficas'; dest.mkdir(parents=True,exist_ok=True)
    marca=' · MUESTRA (usuarios 2+ tipos)' if base.name=='sample' else (' · DATOS ARTIFICIALES' if base.name=='synthetic' else '')
    def cargar(ruta):
        p=base/ruta
        return pd.read_csv(p) if p.exists() else pd.DataFrame()
    def barras(ruta,x,y,titulo,nombre,h=False,limite=None):
        d=cargar(ruta)
        if d.empty: return
        if limite: d=d.head(limite)
        fig,ax=plt.subplots(figsize=(10,5.5))
        if h:
            ax.barh(d[x].astype(str).str.slice(0,55)[::-1],d[y][::-1]); ax.set_xlabel('Reseñas' if y=='count' else y)
        else:
            ax.bar(d[x].fillna('Sin dato').astype(str),d[y]); ax.tick_params(axis='x',rotation=45 if len(d)>8 else 0)
        ax.set_title(titulo+marca); ax.grid(axis='y',alpha=.2); ax.ticklabel_format(style='plain',axis='x' if h else 'y'); fig.tight_layout(); fig.savefig(dest/nombre,dpi=160); plt.close(fig)
    for n,x,t,h,l in [('resenas_anio','anio','Reseñas por año',False,None),('estrellas','rating','Distribución de estrellas',False,None),('compras_verificadas','verified_purchase','Reseñas de compra verificada',False,None),('top_productos','producto','Productos más reseñados',True,10),('top_marcas','marca_tienda','Tiendas/marcas más reseñadas (campo store)',True,10),('tipos_accesorio','tipo_producto','Tipos de accesorio más reseñados',True,None),('tamano_canastas','n_tipos','Usuarios por número de tipos distintos',False,None)]:
        barras('eda/'+n+'.csv',x,'count',t,n+'.png',h,l)
    d=cargar('eda/almacenamiento.csv')
    if not d.empty:
        for c1,c2,lab,n in [('gib_jsonl','gib_parquet','Tamaño (GiB)','almacenamiento'),('seg_jsonl','seg_parquet','Tiempo mediano (s)','lectura')]:
            fig,ax=plt.subplots(figsize=(8,4.5)); d.assign(tabla_etiqueta=d['categoria']+' / '+d['tabla']).set_index('tabla_etiqueta')[[c1,c2]].rename(columns={c1:'JSONL',c2:'Parquet'}).plot.bar(ax=ax,rot=10); ax.set_ylabel(lab); ax.set_xlabel(''); ax.set_title('Comparación JSONL frente a Parquet'); fig.tight_layout(); fig.savefig(dest/(n+'.png'),dpi=160); plt.close(fig)
    d=cargar('modelo/p_condicional.csv')
    if not d.empty:
        d=d[d['split']=='test'].copy(); fig,ax=plt.subplots(figsize=(8,4.5)); d.set_index('poblacion')[['prob_base','confianza']].rename(columns={'prob_base':f'P({d.consecuente.iloc[0]})','confianza':f'P({d.consecuente.iloc[0]} | {d.antecedente.iloc[0]})'}).plot.bar(ax=ax,rot=0); ax.set_ylim(0,1); ax.set_ylabel('Proporción'); ax.set_xlabel('Población de prueba'); ax.set_title('Probabilidad base y condicional'+marca); fig.tight_layout(); fig.savefig(dest/'probabilidad.png',dpi=160); plt.close(fig)
    d=cargar('modelo/reglas.csv')
    if not d.empty:
        d=d.sort_values('lift',ascending=False).head(12).copy(); d['regla']=d['antecedente']+' → '+d['consecuente']; fig,ax=plt.subplots(figsize=(10,6)); ax.barh(d['regla'][::-1],d['lift'][::-1]); ax.axvline(1,linestyle='--'); ax.set_xlabel('Lift de entrenamiento'); ax.set_title('Reglas de mayor lift'+marca); fig.tight_layout(); fig.savefig(dest/'lift.png',dpi=160); plt.close(fig)
    d=cargar('modelo/experimentos.csv')
    if not d.empty:
        fig,ax=plt.subplots(figsize=(7,4.5)); d.pivot(index='minSupport',columns='minConfidence',values='reglas').plot.bar(ax=ax,rot=0); ax.set_ylabel('Reglas'); ax.set_title('Sensibilidad a soporte y confianza'+marca); fig.tight_layout(); fig.savefig(dest/'experimentos.png',dpi=160); plt.close(fig)
    print('Gráficas:',dest)

if __name__=='__main__':
    p=argparse.ArgumentParser(); g=p.add_mutually_exclusive_group(); g.add_argument('--sample',action='store_true'); g.add_argument('--synthetic',action='store_true'); a=p.parse_args(); graficas(ROOT/'outputs'/('sample' if a.sample else 'synthetic' if a.synthetic else ''))
