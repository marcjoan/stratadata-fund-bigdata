"""Ejecuta el ETL de FinPlus de principio a fin.

Uso:
    docker compose run --rm finplus python scripts/run_pipeline.py
"""

from src.pipeline import run_pipeline
from src.spark_session import get_spark_session


def main() -> None:
    spark = get_spark_session("FinPlusETL")

    try:
        summary = run_pipeline(spark)
    finally:
        spark.stop()

    print("\nETL terminado correctamente:")
    for key, value in summary.items():
        print(f"- {key}: {value}")


if __name__ == "__main__":
    main()
