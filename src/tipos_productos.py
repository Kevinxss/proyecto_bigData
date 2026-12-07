from pyspark.sql import functions as F

REGLAS = [
    ("power_bank", r"power bank|portable charger|battery pack"),
    ("mica",       r"screen protector|tempered glass|lens protector"),
    ("cable",      r"\bcables?\b|\bcords?\b"),
    ("cargador",   r"charger|charging|power adapter|wall adapter|car adapter"),
    ("funda",      r"\bcases?\b|holster|sleeve|\bskins?\b|\bcovers?\b|bumper"),
    ("audifonos",  r"headphone|earbud|earphone|headset"),
    ("soporte",    r"\bmounts?\b|holder|\bstands?\b|selfie stick|tripod|popsocket"),
    ("smartwatch", r"smartwatch|smart watch|watch band"),
    ("bocina",     r"speaker"),
    ("memoria",    r"memory card|micro ?sd|flash drive"),
]

def texto_para_clasificar(categories, title):
    # quita el primer nivel ("Cell Phones & Accessories") porque lo tienen todos
    sin_raiz = F.when(F.size(categories) > 1, F.slice(categories, 2, 10)).otherwise(categories)
    cats = F.lower(F.concat_ws(" | ", sin_raiz))
    # si no hay categorías, usa el título
    return F.when(F.length(cats) > 0, cats).otherwise(F.lower(F.coalesce(title, F.lit(""))))

def clasificar(texto):
    # arma un CASE WHEN ... en orden: la primera regla que coincide gana
    expr = F.lit("otro")
    for tipo, patron in reversed(REGLAS):
        expr = F.when(texto.rlike(patron), F.lit(tipo)).otherwise(expr)
    return expr
def tipo_producto(categories, title):
    """Primero intenta con las categorías; si da 'otro', intenta con el título."""
    sin_raiz = F.when(F.size(categories) > 1, F.slice(categories, 2, 10)).otherwise(categories)
    por_cat = clasificar(F.lower(F.concat_ws(" | ", sin_raiz)))
    por_titulo = clasificar(F.lower(F.coalesce(title, F.lit(""))))
    return F.when(por_cat != "otro", por_cat).otherwise(por_titulo)