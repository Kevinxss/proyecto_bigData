from pathlib import Path
import pandas as pd
import streamlit as st

OUT = Path(__file__).resolve().parents[2] / "outputs" / "explorador"
st.set_page_config(page_title="Explorador de pares", layout="wide")

@st.cache_data
def cargar(nombre):
    ruta = OUT / nombre
    return pd.read_csv(ruta) if ruta.exists() else None

patrones = cargar("patrones.csv")
if patrones is None:
    st.error("Faltan los datos. Corre primero: `python src/08_explorador.py`")
    st.stop()
resumen = cargar("resumen_tipos.csv")
palabras = cargar("palabras.csv")
utiles = cargar("resenas_utiles.csv")

patrones["conjunto"] = patrones["items"].str.split("|").apply(frozenset)
tipos = sorted({t for s in patrones["conjunto"] for t in s})

def medir(df, a, b):
    n = df["count"].sum()
    tiene_a = df["conjunto"].apply(lambda s: a in s)
    tiene_b = df["conjunto"].apply(lambda s: b in s)
    n_a = df.loc[tiene_a, "count"].sum()
    n_b = df.loc[tiene_b, "count"].sum()
    n_ab = df.loc[tiene_a & tiene_b, "count"].sum()
    conf = n_ab / n_a if n_a else 0.0
    base = n_b / n if n else 0.0
    return dict(n=n, n_a=n_a, n_b=n_b, n_ab=n_ab, confianza=conf, base=base,
                lift=conf / base if base else 0.0)

def nombre(t):
    return t.replace("_", " ")

# ---------- Entradas ----------
st.title("Explorador de pares de accesorios")
st.caption("Elige dos tipos de accesorio y mira qué tan seguido los reseñan los mismos clientes.")
c1, c2, c3 = st.columns(3)
a = c1.selectbox("Si el cliente compró…", tipos,
                 index=tipos.index("cargador") if "cargador" in tipos else 0)
opciones_b = [t for t in tipos if t != a]
b = c2.selectbox("…¿qué tan probable es que compre?", opciones_b,
                 index=opciones_b.index("funda") if "funda" in opciones_b else 0)
poblacion = c3.radio("Población", patrones["poblacion"].unique().tolist(), horizontal=True,
                     help="2+ tipos: clientes con al menos dos tipos. 1+ tipos: todos.")

datos = patrones[patrones["poblacion"] == poblacion]
m, inv = medir(datos, a, b), medir(datos, b, a)

# ---------- Resultado ----------
st.subheader(f"{nombre(a)} → {nombre(b)}")
k1, k2, k3, k4 = st.columns(4)
k1.metric(f"P({nombre(b)} | {nombre(a)})", f"{m['confianza']:.1%}")
k2.metric(f"P({nombre(b)}) base", f"{m['base']:.1%}")
k3.metric("Lift", f"{m['lift']:.2f}")
k4.metric(f"P({nombre(a)} | {nombre(b)})", f"{inv['confianza']:.1%}", help="La regla al revés")

if m["lift"] > 1.1:
    st.success(f"Quien compra **{nombre(a)}** compra **{nombre(b)}** {m['lift']:.2f} veces más "
               "de lo esperado por azar: se compran juntos.")
elif m["lift"] >= 0.9:
    st.info("El lift está cerca de 1: comprar uno casi no cambia la probabilidad del otro.")
else:
    st.warning(f"Quien compra **{nombre(a)}** compra **{nombre(b)}** *menos* que el cliente "
               f"promedio (lift {m['lift']:.2f}). No conviene recomendarlo por esa razón.")

st.bar_chart(pd.DataFrame({"Probabilidad": [m["base"], m["confianza"]]},
                          index=["Cualquier cliente", f"Compró {nombre(a)}"]))
st.caption(f"Clientes: {m['n']:,} · con {nombre(a)}: {m['n_a']:,} · "
           f"con {nombre(b)}: {m['n_b']:,} · con ambos: {m['n_ab']:,}")

# ---------- Reseñas ----------
st.divider()
st.subheader("¿Qué dicen las reseñas?")

def panel(col, t):
    col.markdown(f"### {nombre(t).capitalize()}")
    if resumen is not None:
        r = resumen[resumen["tipo_producto"] == t]
        if len(r):
            r = r.iloc[0]
            x1, x2, x3 = col.columns(3)
            x1.metric("Reseñas", f"{int(r.resenas):,}")
            x2.metric("Rating promedio", f"{r.rating_promedio:.2f} ★")
            x3.metric("Negativas", f"{r.pct_negativas:.1%}")
    if palabras is not None:
        for sent, titulo in [("positiva", "Palabras en reseñas positivas (4-5 ★)"),
                             ("negativa", "Palabras en reseñas negativas (1-2 ★)")]:
            p = palabras[(palabras.tipo_producto == t) & (palabras.sentimiento == sent)]
            if len(p):
                col.caption(titulo)
                col.bar_chart(p.head(10).set_index("palabra")["count"], horizontal=True, height=260)
    if utiles is not None:
        for sent, titulo in [("positiva", "Reseñas positivas más útiles"),
                             ("negativa", "Reseñas negativas más útiles")]:
            with col.expander(titulo):
                filas = utiles[(utiles.tipo_producto == t) & (utiles.sentimiento == sent)]
                for _, f in filas.iterrows():
                    st.markdown(f"**{'★' * int(f.rating)} {f.titulo}** · {int(f.helpful_vote):,} votos útiles")
                    st.write(str(f.texto) + ("…" if len(str(f.texto)) >= 500 else ""))

izq, der = st.columns(2)
panel(izq, a)
panel(der, b)
st.caption("Reseñas de compras verificadas. Una reseña no es exactamente una compra: "
           "se mide qué accesorios reseñan los mismos clientes.")