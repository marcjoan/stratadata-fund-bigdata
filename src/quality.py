"""Funciones básicas para revisar la calidad de los datos de FinPlus."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def missing_required_columns(
    dataframe: DataFrame,
    required_columns: set[str],
) -> list[str]:
    """Devuelve las columnas obligatorias que no existen en el DataFrame."""
    current_columns = set(dataframe.columns)
    return sorted(required_columns - current_columns)


def duplicate_count(dataframe: DataFrame) -> int:
    """Calcula el número de filas completamente duplicadas."""
    total_rows = dataframe.count()
    unique_rows = dataframe.dropDuplicates().count()
    return total_rows - unique_rows


def null_counts(dataframe: DataFrame) -> DataFrame:
    """Devuelve el número y porcentaje de nulos de cada columna."""
    total_rows = dataframe.count()

    # Primero generamos una expresión de conteo para cada columna.
    expressions = [
        F.sum(F.col(column).isNull().cast("integer")).alias(column)
        for column in dataframe.columns
    ]
    counts_in_one_row = dataframe.agg(*expressions)

    # Convertimos la fila horizontal en una tabla: columna, nulos, porcentaje.
    rows = F.array(
        *[
            F.struct(
                F.lit(column).alias("column"),
                F.col(column).cast("long").alias("null_count"),
            )
            for column in dataframe.columns
        ]
    )

    result = (
        counts_in_one_row.select(F.explode(rows).alias("result"))
        .select("result.*")
        .withColumn(
            "null_percentage",
            F.when(
                F.lit(total_rows) > 0,
                F.round(F.col("null_count") * 100 / F.lit(total_rows), 2),
            ).otherwise(F.lit(0.0)),
        )
    )

    return result.orderBy(F.desc("null_percentage"), F.asc("column"))


def key_summary(dataframe: DataFrame, key_column: str) -> dict[str, int]:
    """Resume nulos, valores distintos y duplicados de una clave."""
    if key_column not in dataframe.columns:
        raise ValueError(f"La columna {key_column} no existe")

    total_rows = dataframe.count()
    null_keys = dataframe.filter(F.col(key_column).isNull()).count()
    distinct_keys = (
        dataframe.filter(F.col(key_column).isNotNull())
        .select(key_column)
        .distinct()
        .count()
    )

    duplicated_keys = (
        dataframe.filter(F.col(key_column).isNotNull())
        .groupBy(key_column)
        .count()
        .filter(F.col("count") > 1)
        .count()
    )

    return {
        "total_rows": total_rows,
        "null_keys": null_keys,
        "distinct_keys": distinct_keys,
        "duplicated_keys": duplicated_keys,
    }


def client_coverage(
    clients: DataFrame,
    behavioural: DataFrame,
) -> dict[str, int]:
    """Compara la presencia de CLIENT_ID entre los dos datasets."""
    clients_ids = clients.select("CLIENT_ID").where(
        F.col("CLIENT_ID").isNotNull()
    ).distinct()

    behavioural_ids = behavioural.select("CLIENT_ID").where(
        F.col("CLIENT_ID").isNotNull()
    ).distinct()

    clients_without_behaviour = clients_ids.join(
        behavioural_ids,
        on="CLIENT_ID",
        how="left_anti",
    ).count()

    behaviour_without_client = behavioural_ids.join(
        clients_ids,
        on="CLIENT_ID",
        how="left_anti",
    ).count()

    return {
        "clients_with_master_record": clients_ids.count(),
        "clients_with_behaviour": behavioural_ids.count(),
        "clients_without_behaviour": clients_without_behaviour,
        "behaviour_clients_without_master": behaviour_without_client,
    }
