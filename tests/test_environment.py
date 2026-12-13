"""Prueba mínima para comprobar el funcionamiento de Spark."""

from src.spark_session import get_spark_session


def test_spark_session() -> None:
    spark = get_spark_session("FinPlusTests")

    try:
        dataframe = spark.range(5)

        assert dataframe.count() == 5
        assert dataframe.columns == ["id"]

    finally:
        spark.stop()