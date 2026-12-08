"""Utilidades de las etapas 04/05: rutas, CSV pequeños y validaciones."""
import csv
from pathlib import Path
from config import SAMPLE, SILVER, GOLD, OUTPUTS


def rutas(sample=False, synthetic=False):
    if synthetic:
        base = SAMPLE.parent / 'synthetic'
        return base / 'silver', base / 'gold', OUTPUTS / 'synthetic'
    return (SAMPLE, SAMPLE, OUTPUTS / 'sample') if sample else (SILVER, GOLD, OUTPUTS)


def exigir(path):
    path = Path(path)
    if not path.is_dir() or not any(path.rglob('*.parquet')):
        raise FileNotFoundError(f'Falta Parquet en {path}. Solicita los datos a Kevin o ejecuta las etapas 01–03.')
    return path


def guardar_csv(path, columnas, filas):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    with temp.open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(columnas)
        w.writerows(filas)
    temp.replace(path)
    print(f'CSV: {path}')


def exportar_df(df, path, limite=10000):
    filas = df.limit(limite + 1).collect()
    if len(filas) > limite:
        raise ValueError(f'Agregado demasiado grande: {path}')
    guardar_csv(path, df.columns, filas)
