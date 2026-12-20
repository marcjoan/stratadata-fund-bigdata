"""Funciones básicas para revisar la calidad de los datos de FinPlus."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

import pandas as pd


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

def duplicate_key_summary(
    dataframe: DataFrame,
    key_columns: list[str],
) -> dict[str, int]:
    """Comprueba repeticiones de una clave formada por varias columnas."""
    missing = [
        column for column in key_columns
        if column not in dataframe.columns
    ]

    if missing:
        raise ValueError(f"Faltan columnas para formar la clave: {missing}")

    grouped = (
        dataframe.groupBy(*key_columns)
        .count()
        .filter(F.col("count") > 1)
    )

    result = grouped.agg(
        F.count("*").alias("duplicated_combinations"),
        F.sum(F.col("count") - 1).alias("extra_rows"),
    ).first()

    return {
        "duplicated_combinations": result["duplicated_combinations"] or 0,
        "extra_rows": result["extra_rows"] or 0,
    }


def date_range_summary(
    dataframe: DataFrame,
    date_column: str,
) -> dict:
    """Devuelve las fechas mínima y máxima de una columna."""
    if date_column not in dataframe.columns:
        raise ValueError(f"La columna {date_column} no existe")

    result = dataframe.agg(
        F.min(date_column).alias("minimum_date"),
        F.max(date_column).alias("maximum_date"),
        F.sum(
            F.col(date_column).isNull().cast("integer")
        ).alias("null_dates"),
    ).first()

    return {
        "minimum_date": result["minimum_date"],
        "maximum_date": result["maximum_date"],
        "null_dates": result["null_dates"],
    }


def value_distribution(
    dataframe: DataFrame,
    column: str,
) -> DataFrame:
    """Calcula la frecuencia y porcentaje de los valores de una columna."""
    if column not in dataframe.columns:
        raise ValueError(f"La columna {column} no existe")

    total_rows = dataframe.count()

    return (
        dataframe.groupBy(column)
        .count()
        .withColumn(
            "percentage",
            F.round(
                F.col("count") * 100 / F.lit(total_rows),
                2,
            ),
        )
        .orderBy(F.desc("count"))
    )


def numeric_range_summary(
    dataframe: DataFrame,
    columns: list[str],
) -> dict:
    """Obtiene el mínimo y máximo de varias columnas numéricas."""
    missing = [
        column for column in columns
        if column not in dataframe.columns
    ]

    if missing:
        raise ValueError(f"Faltan columnas numéricas: {missing}")

    expressions = []

    for column in columns:
        expressions.append(
            F.min(column).alias(f"{column}_minimum")
        )
        expressions.append(
            F.max(column).alias(f"{column}_maximum")
        )

    result = dataframe.agg(*expressions).first().asDict()

    return {
        column: {
            "minimum": result[f"{column}_minimum"],
            "maximum": result[f"{column}_maximum"],
        }
        for column in columns
    }


def compare_columns_with_dictionary(
    dataframe: DataFrame,
    dictionary: pd.DataFrame,
    table_name: str,
) -> dict[str, list[str]]:
    """Compara las columnas reales con los campos del diccionario."""
    required_dictionary_columns = {"Table", "Field"}

    if not required_dictionary_columns.issubset(dictionary.columns):
        raise ValueError(
            "El diccionario debe contener las columnas Table y Field"
        )

    table_rows = dictionary[
        dictionary["Table"]
        .astype(str)
        .str.strip()
        .str.upper()
        == table_name.upper()
    ]

    documented_fields = set(
        table_rows["Field"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    actual_columns = set(dataframe.columns)

    # Algunos campos del diccionario representan varias columnas,
    # como LOAN_ANNUITY_PAYMENT_MIN, MAX y SUM.
    def column_is_documented(column: str) -> bool:
        return any(
            column == field or column.startswith(f"{field}_")
            for field in documented_fields
        )

    undocumented_columns = sorted(
        column
        for column in actual_columns
        if not column_is_documented(column)
    )

    missing_documented_fields = sorted(
        field
        for field in documented_fields
        if not any(
            column == field or column.startswith(f"{field}_")
            for column in actual_columns
        )
    )

    return {
        "undocumented_columns": undocumented_columns,
        "missing_documented_fields": missing_documented_fields,
    }