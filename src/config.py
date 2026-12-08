import os, sys, time
from contextlib import contextmanager
from pathlib import Path
from pyspark.sql import SparkSession

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW    = DATA / "raw"      # JSONL descargado
BRONZE = DATA / "bronze"   # mismos datos en Parquet
SILVER = DATA / "silver"   # datos limpios + tipo de accesorio
GOLD   = DATA / "gold"     # canastas por usuario
SAMPLE = DATA / "sample"   # 1 % para Josué y Max
OUTPUTS = ROOT / "outputs" # CSV chicos para el dashboard
OUTPUTS.mkdir(parents=True, exist_ok=True)
CATEGORIAS = os.environ.get("CATEGORIAS", "Cell_Phones_and_Accessories").split(",")

def get_spark(app="amazon-canasta", cores=None, hive=False):
    cores = cores or os.environ.get("SPARK_CORES", "*")
    (DATA / "tmp").mkdir(parents=True, exist_ok=True)
    os.environ.pop("HADOOP_CONF_DIR", None)   # que no lea la config de tu Hadoop

    previa = SparkSession.getActiveSession()
    if previa is not None:                    # si algo ya creó una sesión, la cerramos
        previa.stop()

    builder = (SparkSession.builder.appName(app)
             .master(f"local[{cores}]")
             .config("spark.hadoop.fs.defaultFS", "file:///")
             .config("spark.driver.memory", os.environ.get("SPARK_DRIVER_MEMORY", "8g"))
             .config("spark.sql.shuffle.partitions", os.environ.get("SPARK_SHUFFLE_PARTITIONS", "96"))
             .config("spark.local.dir", str(DATA / "tmp"))
             .config("spark.sql.warehouse.dir", str(ROOT / "spark-warehouse"))
             .config("spark.driver.bindAddress", "127.0.0.1"))
    if hive:
        builder = (builder.config("spark.hadoop.javax.jdo.option.ConnectionURL",
                   f"jdbc:derby:;databaseName={ROOT / 'metastore_db'};create=true")
                   .enableHiveSupport())
    spark = builder.getOrCreate()
    # por si acaso: forzar disco local también en la config de Hadoop de esta sesión
    spark.sparkContext._jsc.hadoopConfiguration().set("fs.defaultFS", "file:///")
    spark.sparkContext.setLogLevel("WARN")
    return spark

def usar_muestra():
    return "--sample" in sys.argv

@contextmanager
def cronometro(etiqueta):
    t0 = time.perf_counter()
    yield
    print(f"[tiempo] {etiqueta}: {time.perf_counter() - t0:,.1f} s")

def tamano_gb(ruta):
    ruta = Path(ruta)
    if ruta.is_file():
        return ruta.stat().st_size / 1024**3
    return sum(f.stat().st_size for f in ruta.rglob("*") if f.is_file()) / 1024**3