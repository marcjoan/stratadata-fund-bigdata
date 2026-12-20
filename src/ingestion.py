"""Lectura de los archivos originales del proyecto FinPlus.

En este módulo solo leemos los datos. La limpieza y las transformaciones se
realizarán más adelante para no mezclar responsabilidades.
"""

from pathlib import Path

import pandas as pd
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import StructType


# Ruta por defecto de los archivos entregados por la asignatura.
#RAW_DATA_DIR = Path("data/raw")

# Obtenemos la raíz del proyecto a partir de la ubicación de este archivo.
# ingestion.py está en /workspace/src, por eso parents[1] es /workspace.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Utilizamos una ruta absoluta para que funcione desde scripts y notebooks.
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

CLIENTS_FILE = "CLIENTS.csv"
BEHAVIOURAL_FILE = "BEHAVIOURAL.csv"
DICTIONARY_FILE = "Data_Dictionary.xlsx"


def validate_input_files(data_dir: Path = RAW_DATA_DIR) -> dict[str, Path]:
    """Comprueba que los tres archivos existen y no están vacíos.

    Devuelve un diccionario con las rutas para poder reutilizarlas después.
    Si falta algún archivo, se detiene el programa con un mensaje claro.
    """
    expected_files = {
        "clients": data_dir / CLIENTS_FILE,
        "behavioural": data_dir / BEHAVIOURAL_FILE,
        "dictionary": data_dir / DICTIONARY_FILE,
    }

    missing_files = [
        str(path)
        for path in expected_files.values()
        if not path.is_file() or path.stat().st_size == 0
    ]

    if missing_files:
        files_text = "\n- ".join(missing_files)
        raise FileNotFoundError(
            "Faltan archivos de entrada o están vacíos:\n- " + files_text
        )

    return expected_files


def _read_csv(
    spark: SparkSession,
    path: Path,
    schema: StructType | None = None,
) -> DataFrame:
    """Lee un CSV con las opciones comunes de los archivos de FinPlus.

    Sin esquema, Spark infiere los tipos (útil para explorar).
    Con esquema, se aplican los tipos de src/schemas.py y además:
    - enforceSchema=False obliga a que la cabecera del CSV coincida con
      los nombres del esquema.
    - mode=FAILFAST detiene la lectura si un valor no encaja con su tipo.
    """
    absolute_path = path.resolve()

    reader = (
        spark.read.option("header", True)
        .option("delimiter", ",")
        .option("encoding", "UTF-8")
    )

    if schema is None:
        reader = reader.option("inferSchema", True)
    else:
        reader = (
            reader.schema(schema)
            .option("enforceSchema", False)
            .option("mode", "FAILFAST")
            .option("dateFormat", "yyyy-MM-dd")
        )

    return reader.csv(str(absolute_path))


def read_clients(
    spark: SparkSession,
    data_dir: Path = RAW_DATA_DIR,
    schema: StructType | None = None,
) -> DataFrame:
    """Lee CLIENTS.csv como un DataFrame de PySpark."""
    return _read_csv(spark, data_dir / CLIENTS_FILE, schema)


def read_behavioural(
    spark: SparkSession,
    data_dir: Path = RAW_DATA_DIR,
    schema: StructType | None = None,
) -> DataFrame:
    """Lee BEHAVIOURAL.csv como un DataFrame de PySpark."""
    return _read_csv(spark, data_dir / BEHAVIOURAL_FILE, schema)


def read_data_dictionary(data_dir: Path = RAW_DATA_DIR) -> pd.DataFrame:
    """Lee el diccionario de Excel con pandas.

    El diccionario es pequeño y no necesita procesamiento distribuido, por eso
    pandas resulta más sencillo que añadir una dependencia extra para Spark.
    """
    return pd.read_excel(data_dir / DICTIONARY_FILE)

