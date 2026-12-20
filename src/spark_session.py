"""Configuración compartida de la sesión local de Spark."""

from pyspark.sql import SparkSession


def get_spark_session(app_name: str = "FinPlus") -> SparkSession:
    """
    Crea una sesión de Spark para trabajar localmente.

    Se utiliza local[*] para aprovechar los núcleos disponibles
    en el ordenador durante el desarrollo.
    """
    return (
        SparkSession.builder
        .appName(app_name)
        .master("local[*]")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.port", "4040")
        .getOrCreate()
    )