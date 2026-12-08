"""Métricas de coocurrencia, independientes de Spark para pruebas unitarias."""

def medir(patrones, antecedente, consecuente):
    a, b = set(antecedente), set(consecuente)
    n = sum(patrones.values())
    na = nb = nab = 0
    for items, frecuencia in patrones.items():
        s = set(items)
        ea, eb = a <= s, b <= s
        na += frecuencia * ea
        nb += frecuencia * eb
        nab += frecuencia * (ea and eb)
    soporte = nab/n if n else None
    confianza = nab/na if na else None
    base = nb/n if n else None
    lift = confianza/base if confianza is not None and base else None
    return dict(n=n,n_antecedente=na,n_consecuente=nb,n_ambos=nab,soporte=soporte,confianza=confianza,prob_base=base,lift=lift)
