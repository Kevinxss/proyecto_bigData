"""Dashboard de resultados agregados; no inicia Spark ni lee los datos crudos."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'


def cargar(ruta, columnas):
    df = pd.read_csv(OUT / ruta)
    faltan = set(columnas) - set(df.columns)
    if faltan or df.empty:
        raise ValueError(f'{ruta}: datos vacíos o columnas faltantes: {faltan}')
    return df


def datos():
    archivos = {
        'ingesta': ('ingesta_resumen.csv', ['tabla', 'registros', 'gb_json', 'gb_parquet']),
        'bench': ('benchmark.csv', ['nucleos', 'segundos', 'speedup', 'eficiencia']),
        'resumen': ('eda/resumen.csv', ['resenas', 'productos_catalogo', 'canastas_modelo', 'canastas_disponibles']),
        'anio': ('eda/resenas_anio.csv', ['anio', 'count']),
        'estrellas': ('eda/estrellas.csv', ['rating', 'count']),
        'verificadas': ('eda/compras_verificadas.csv', ['verified_purchase', 'count']),
        'tipos': ('eda/tipos_accesorio.csv', ['tipo_producto', 'count']),
        'marcas': ('eda/top_marcas.csv', ['marca_tienda', 'count']),
        'productos': ('eda/top_productos.csv', ['parent_asin', 'producto', 'count']),
        'canastas': ('eda/tamano_canastas.csv', ['n_tipos', 'count']),
        'prob': ('modelo/p_condicional.csv', ['split', 'poblacion', 'confianza', 'prob_base', 'soporte', 'lift', 'n', 'n_antecedente', 'n_consecuente', 'n_ambos']),
        'experimentos': ('modelo/experimentos.csv', ['minSupport', 'minConfidence', 'itemsets', 'reglas']),
        'reglas': ('modelo/reglas.csv', ['antecedente', 'consecuente', 'soporte_test', 'confianza_test', 'lift_test']),
        'alcance_eda': ('eda/alcance.csv', ['modo']),
        'alcance_modelo': ('modelo/alcance.csv', ['modo']),
    }
    d = {k: cargar(*v) for k, v in archivos.items()}
    if any(d[k].iloc[0]['modo'] != 'completo' for k in ['alcance_eda', 'alcance_modelo']):
        raise ValueError('Se requieren resultados completos; no mezclar muestra o datos artificiales.')
    total = int(d['resumen'].iloc[0]['resenas'])
    for k in ('anio', 'estrellas', 'verificadas', 'tipos'):
        if int(d[k]['count'].sum()) != total:
            raise ValueError(f'Conteos inconsistentes: {k}')
    if int(d['canastas']['count'].sum()) != int(d['resumen'].iloc[0]['canastas_disponibles']):
        raise ValueError('Conteos de canastas inconsistentes')
    test = d['prob'].query("split == 'test' and poblacion == '2+ tipos'")
    if len(test) != 1:
        raise ValueError('Falta la regla principal en prueba')
    return d


def numero(n):
    return f'{int(n):,}'


def main():
    import streamlit as st
    st.set_page_config(page_title='Amazon | Canastas de accesorios', layout='wide')
    st.title('¿Quién reseña un cargador también reseña una funda?')
    st.caption('Amazon Reviews 2023 · Cell Phones and Accessories · Apache Spark local · Resultados completos')
    try:
        d = datos()
    except (OSError, ValueError) as e:
        st.error(f'No se pudieron validar los CSV: {e}')
        st.stop()
    r = d['resumen'].iloc[0]
    a,b,c,e = st.columns(4)
    a.metric('Reseñas limpias', numero(r.resenas))
    b.metric('Productos', numero(r.productos_catalogo))
    c.metric('Canastas 1+ tipos', numero(r.canastas_disponibles))
    e.metric('Canastas 2+ tipos', numero(r.canastas_modelo))
    st.caption('Las reseñas verificadas aproximan compras; las canastas agrupan el historial de cada usuario, no una orden ni una predicción futura.')
    t1,t2,t3 = st.tabs(['Análisis exploratorio', 'Reglas de asociación', 'Almacenamiento y rendimiento'])
    with t1:
        st.subheader('Evolución de reseñas')
        st.line_chart(d['anio'].set_index('anio')['count'])
        st.caption('El último año puede tener cobertura parcial; no equivale a evolución de ventas.')
        a,b=st.columns(2)
        with a:
            st.subheader('Tipos de accesorios')
            st.bar_chart(d['tipos'].set_index('tipo_producto')['count'])
        with b:
            st.subheader('Calificaciones')
            st.bar_chart(d['estrellas'].set_index('rating')['count'])
        a,b=st.columns(2)
        with a:
            st.subheader('Compras verificadas')
            v=d['verificadas'].copy(); v['verified_purchase']=v['verified_purchase'].astype(str)
            st.bar_chart(v.set_index('verified_purchase')['count'])
        with b:
            st.subheader('Tamaño de canastas')
            st.bar_chart(d['canastas'].set_index('n_tipos')['count'])
        st.subheader('Productos y tiendas con más reseñas')
        st.dataframe(d['productos'], use_container_width=True, hide_index=True)
        st.dataframe(d['marcas'], use_container_width=True, hide_index=True)
        st.caption('La variable store identifica una tienda o aproximación de marca, no una marca verificada.')
    with t2:
        test=d['prob'].query("split == 'test'")
        poblacion=st.radio('Población', test.poblacion.tolist(), horizontal=True)
        p=test.loc[test.poblacion==poblacion].iloc[0]
        ant, con = p.antecedente, p.consecuente
        st.subheader(f'Regla {ant} → {con}, conjunto de prueba')
        a,b,c,e=st.columns(4)
        a.metric('Probabilidad condicional', f'{p.confianza:.2%}')
        b.metric('Probabilidad base', f'{p.prob_base:.2%}')
        c.metric('Lift', f'{p.lift:.4f}')
        e.metric('Soporte', f'{p.soporte:.2%}')
        st.bar_chart(pd.DataFrame({'Probabilidad': [p.prob_base, p.confianza]}, index=['Base', f'Dado {ant}']))
        st.write(f'Usuarios de prueba: {numero(p.n)} · con {ant}: {numero(p.n_antecedente)} · con ambos: {numero(p.n_ambos)}')
        if p.lift < 1:
            st.info(f'La probabilidad condicional es menor que la base. No respalda recomendar {con} solo por haber reseñado {ant}.')
        st.subheader('Explorar reglas validadas')
        reglas=d['reglas'].copy()
        opciones=['Todos']+sorted(reglas.consecuente.unique().tolist())
        objetivo=st.selectbox('Consecuente', opciones)
        minimo=st.slider('Lift mínimo de prueba', 0.0, 2.0, 1.0, 0.05)
        if objetivo != 'Todos': reglas=reglas[reglas.consecuente==objetivo]
        reglas=reglas[reglas.lift_test>=minimo].sort_values('lift_test', ascending=False)
        st.write(f'{len(reglas)} reglas de {len(d["reglas"])}')
        st.dataframe(reglas, use_container_width=True, hide_index=True)
        st.subheader('Experimentos de FP-Growth (entrenamiento)')
        st.dataframe(d['experimentos'], use_container_width=True, hide_index=True)
        st.caption('La configuración principal es soporte 0.005 y confianza 0.20; las métricas de prueba no demuestran causalidad.')
    with t3:
        st.subheader('Tamaño JSONL frente a Parquet')
        i=d['ingesta'].copy(); i['reduccion_pct']=100*(1-i.gb_parquet/i.gb_json)
        st.bar_chart(i.set_index('tabla')[['gb_json','gb_parquet']], stack=False, y_label='Tamaño (GiB)')
        st.dataframe(i, use_container_width=True, hide_index=True)
        st.caption('Tamaños en GiB registrados durante la ingesta de Kevin.')
        st.subheader('Benchmark de núcleos (Kevin)')
        bench=d['bench'].sort_values('nucleos')
        st.line_chart(bench.set_index('nucleos')['segundos'])
        st.line_chart(bench.set_index('nucleos')['speedup'])
        st.dataframe(bench, use_container_width=True, hide_index=True)
        st.caption('Spark local; eficiencia = speedup / núcleos. No es una comparación entre formatos de archivo.')
        st.subheader('Tiempos de lectura JSONL/Parquet')
        try:
            estado=cargar('eda/almacenamiento_estado.csv',['estado'])
            if not estado.estado.eq('medido').all(): raise ValueError('Medición incompleta')
            m=cargar('eda/almacenamiento.csv',['tabla','seg_jsonl','seg_parquet','speedup_lectura'])
            st.bar_chart(m.set_index('tabla')[['seg_jsonl','seg_parquet']], stack=False, y_label='Tiempo (s)')
            st.dataframe(m, use_container_width=True, hide_index=True)
        except (OSError, ValueError):
            st.warning('Pendiente: medición real de tiempos de lectura con Raw y Bronze. No se estiman tiempos a partir de los tamaños.')


if __name__ == '__main__':
    main()
