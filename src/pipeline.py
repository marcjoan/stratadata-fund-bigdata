"""Pipeline ETL completo de FinPlus.

Orden: ingesta con esquema explícito -> controles de entrada -> limpieza ->
agregación -> integración -> controles de salida -> guardado en Parquet.

Si un control falla se lanza un ValueError y no se guarda nada, para no
dejar en data/processed/ resultados a medias.
"""

from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from src.ingestion import (
    RAW_DATA_DIR,
    PROJECT_ROOT,
    read_behavioural,
    read_clients,
    validate_input_files,
)
from src.quality import key_summary
from src.schemas import BEHAVIOURAL_SCHEMA, CLIENTS_SCHEMA
from src.transform import (
    aggregate_behaviour_by_client,
    build_analytical_dataset,
    clean_behavioural,
    clean_clients,
)


PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"


def check_input(clients: DataFrame, behavioural: DataFrame) -> None:
    """Controles que deben cumplirse antes de transformar."""
    keys = key_summary(clients, "CLIENT_ID")
    if keys["null_keys"] > 0 or keys["duplicated_keys"] > 0:
        raise ValueError(f"CLIENT_ID no es una clave única: {keys}")

    target_values = {
        row["NON_COMPLIANT_CONTRACT"]
        for row in clients.select("NON_COMPLIANT_CONTRACT").distinct().collect()
    }
    if not target_values.issubset({0, 1}):
        raise ValueError(
            f"NON_COMPLIANT_CONTRACT tiene valores no válidos: {target_values}"
        )

    for name, dataframe in [("CLIENTS", clients), ("BEHAVIOURAL", behavioural)]:
        currencies = {
            row["CURRENCY"]
            for row in dataframe.select("CURRENCY").distinct().collect()
        }
        if currencies != {"euros"}:
            raise ValueError(f"{name}: monedas inesperadas {currencies}")

    if behavioural.filter(F.col("DATE").isNull()).count() > 0:
        raise ValueError("BEHAVIOURAL tiene fechas nulas o mal formadas")

    orphans = (
        behavioural.select("CLIENT_ID")
        .distinct()
        .join(clients.select("CLIENT_ID"), on="CLIENT_ID", how="left_anti")
        .count()
    )
    if orphans > 0:
        raise ValueError(
            f"{orphans} clientes de BEHAVIOURAL no existen en CLIENTS"
        )


def check_output(clients: DataFrame, analytical: DataFrame) -> None:
    """Controles sobre el dataset final."""
    expected_rows = clients.count()
    keys = key_summary(analytical, "CLIENT_ID")

    if keys["total_rows"] != expected_rows:
        raise ValueError(
            f"El dataset analítico tiene {keys['total_rows']} filas "
            f"y se esperaban {expected_rows}"
        )
    if keys["duplicated_keys"] > 0:
        raise ValueError("El join ha duplicado clientes")


def write_parquet(dataframe: DataFrame, output_dir: Path, name: str) -> Path:
    """Guarda un DataFrame en Parquet, sobrescribiendo la versión anterior."""
    path = output_dir / name
    dataframe.write.mode("overwrite").parquet(str(path))
    return path


def run_pipeline(
    spark: SparkSession,
    raw_dir: Path = RAW_DATA_DIR,
    output_dir: Path = PROCESSED_DATA_DIR,
) -> dict:
    """Ejecuta el ETL completo y devuelve un resumen con los recuentos."""
    validate_input_files(raw_dir)

    # 1. Ingesta con esquema explícito.
    clients_raw = read_clients(spark, raw_dir, schema=CLIENTS_SCHEMA).cache()
    behavioural_raw = read_behavioural(
        spark, raw_dir, schema=BEHAVIOURAL_SCHEMA
    ).cache()

    # 2. Controles de entrada.
    check_input(clients_raw, behavioural_raw)

    # 3. Limpieza.
    clients = clean_clients(clients_raw).cache()
    behavioural = clean_behavioural(behavioural_raw).cache()

    # 4. Agregación e integración.
    behaviour_by_client = aggregate_behaviour_by_client(behavioural).cache()
    analytical = build_analytical_dataset(clients, behaviour_by_client).cache()

    # 5. Controles de salida.
    check_output(clients, analytical)

    # 6. Persistencia.
    output_dir.mkdir(parents=True, exist_ok=True)
    write_parquet(clients, output_dir, "clients_clean")
    write_parquet(behavioural, output_dir, "behavioural_clean")
    write_parquet(behaviour_by_client, output_dir, "behaviour_by_client")
    write_parquet(analytical, output_dir, "analytical_dataset")

    return {
        "clients_rows": clients.count(),
        "behavioural_rows": behavioural.count(),
        "clients_with_behaviour": behaviour_by_client.count(),
        "analytical_rows": analytical.count(),
        "analytical_columns": len(analytical.columns),
        "output_dir": str(output_dir),
    }
