"""Comprueba que Python, Java y PySpark funcionan correctamente."""

import platform

import pyspark

from src.spark_session import get_spark_session


def main() -> None:
    spark = get_spark_session("FinPlusEnvironmentCheck")

    try:
        # Creamos un DataFrame pequeño para verificar que Spark
        # puede procesar información de verdad.
        sample = spark.createDataFrame(
            [
                (1, "cliente_a"),
                (2, "cliente_b"),
            ],
            [
                "id",
                "cliente",
            ],
        )

        number_of_rows = sample.count()

        if number_of_rows != 2:
            raise RuntimeError(
                f"Spark devolvió {number_of_rows} filas en vez de 2"
            )

        print(f"Python: {platform.python_version()}")
        print(f"PySpark: {pyspark.__version__}")
        print(f"Spark: {spark.version}")
        print(f"Filas procesadas: {number_of_rows}")
        print("Entorno FinPlus verificado correctamente.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()