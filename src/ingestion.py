"""Lectura de los archivos originales del proyecto FinPlus.

En este módulo solo leemos los datos. La limpieza y las transformaciones se
realizarán más adelante para no mezclar responsabilidades.
"""

from pathlib import Path

import pandas as pd
from pyspark.sql import DataFrame, SparkSession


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


def _read_csv(spark: SparkSession, path: Path) -> DataFrame:
    """Lee un CSV con las opciones comunes de los archivos de FinPlus."""
    absolute_path = path.resolve()

    return (
        spark.read.option("header", True)
        .option("inferSchema", True)
        .option("delimiter", ",")
        .option("encoding", "UTF-8")
        .csv(str(absolute_path))
    )

def read_clients(spark: SparkSession, data_dir: Path = RAW_DATA_DIR) -> DataFrame:
    """Lee CLIENTS.csv como un DataFrame de PySpark."""
    return _read_csv(spark, data_dir / CLIENTS_FILE)


def read_behavioural(
    spark: SparkSession,
    data_dir: Path = RAW_DATA_DIR,
) -> DataFrame:
    """Lee BEHAVIOURAL.csv como un DataFrame de PySpark."""
    return _read_csv(spark, data_dir / BEHAVIOURAL_FILE)


def read_data_dictionary(data_dir: Path = RAW_DATA_DIR) -> pd.DataFrame:
    """Lee el diccionario de Excel con pandas.

    El diccionario es pequeño y no necesita procesamiento distribuido, por eso
    pandas resulta más sencillo que añadir una dependencia extra para Spark.
    """
    return pd.read_excel(data_dir / DICTIONARY_FILE)
