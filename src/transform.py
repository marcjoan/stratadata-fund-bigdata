"""Limpieza, agregación e integración de los datos de FinPlus.

Decisiones principales (documentadas también en docs/architecture.md):
- CLIENTS mantiene la granularidad de una fila por cliente.
- BEHAVIOURAL tiene una fila por contrato y mes. Se agrega a una fila por
  cliente antes de unirlo con CLIENTS.
- Los clientes sin comportamiento se conservan (left join) y se marcan con
  HAS_BEHAVIOUR = 0. No se imputan sus valores aquí.
- No se imputan nulos en el ETL. La imputación depende del modelo y debe
  hacerse dentro de la validación de Machine Learning para evitar fugas.
"""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


# Columnas de CLIENTS con valores Y/N que pasamos a 1/0.
YES_NO_COLUMNS = ["OWN_INSURANCE_CAR", "HOME_OWNER"]

# Columnas de texto en las que quitamos espacios sobrantes.
CLIENTS_TEXT_COLUMNS = [
    "CLIENT_ID",
    "NAME_PRODUCT_TYPE",
    "GENDER",
    "EDUCATION",
    "MARITAL_STATUS",
    "HOME_SITUATION",
    "OCCUPATION",
    "EMPLOYER_ORGANIZATION_TYPE",
]


def yes_no_to_int(column: str) -> F.Column:
    """Convierte Y/N en 1/0. Cualquier otro valor queda como nulo."""
    value = F.upper(F.trim(F.col(column)))
    return (
        F.when(value == "Y", F.lit(1))
        .when(value == "N", F.lit(0))
        .otherwise(F.lit(None).cast("integer"))
    )


def clean_clients(clients: DataFrame) -> DataFrame:
    """Limpia CLIENTS sin cambiar su granularidad (una fila por cliente)."""
    result = clients

    # Solo tocamos las columnas que existan (así las pruebas pueden usar
    # DataFrames pequeños con menos columnas).
    for column in CLIENTS_TEXT_COLUMNS:
        if column in result.columns:
            result = result.withColumn(column, F.trim(F.col(column)))

    for column in YES_NO_COLUMNS:
        if column in result.columns:
            result = result.withColumn(column, yes_no_to_int(column))

    # CURRENCY siempre vale "euros" (se comprueba en pipeline.py),
    # así que no aporta información.
    return result.drop("CURRENCY")


def clean_behavioural(behavioural: DataFrame) -> DataFrame:
    """Limpia BEHAVIOURAL y añade variables mensuales derivadas."""
    result = (
        behavioural
        # Errata del CSV: el diccionario documenta CREDIT_CARD_BALANCE.
        .withColumnRenamed("CREDICT_CARD_BALANCE", "CREDIT_CARD_BALANCE")
        .withColumn("CLIENT_ID", F.trim(F.col("CLIENT_ID")))
        .withColumn("CONTRACT_ID", F.trim(F.col("CONTRACT_ID")))
        .drop("CURRENCY")
    )

    # Uso de la tarjeta: saldo / límite. Si el límite es 0 no se puede
    # calcular y lo dejamos nulo en vez de inventar un valor.
    result = result.withColumn(
        "CARD_UTILIZATION",
        F.when(
            F.col("CREDIT_CARD_LIMIT") > 0,
            F.col("CREDIT_CARD_BALANCE") / F.col("CREDIT_CARD_LIMIT"),
        ),
    )

    # Marca de los meses en los que el saldo supera el límite.
    result = result.withColumn(
        "OVER_LIMIT",
        (
            (F.col("CREDIT_CARD_LIMIT") > 0)
            & (F.col("CREDIT_CARD_BALANCE") > F.col("CREDIT_CARD_LIMIT"))
        ).cast("integer"),
    )

    return result


def aggregate_behaviour_by_client(behavioural: DataFrame) -> DataFrame:
    """Agrega BEHAVIOURAL limpio a una fila por cliente.

    Todas las columnas resultantes empiezan por BEH_ para saber de dónde
    vienen cuando se unan con CLIENTS.
    """
    aggregated = behavioural.groupBy("CLIENT_ID").agg(
        F.countDistinct("CONTRACT_ID").alias("BEH_NUM_CONTRACTS"),
        F.count("*").alias("BEH_NUM_RECORDS"),
        F.min("DATE").alias("BEH_FIRST_DATE"),
        F.max("DATE").alias("BEH_LAST_DATE"),
        F.avg("CREDIT_CARD_BALANCE").alias("BEH_AVG_BALANCE"),
        F.max("CREDIT_CARD_BALANCE").alias("BEH_MAX_BALANCE"),
        F.avg("CREDIT_CARD_LIMIT").alias("BEH_AVG_LIMIT"),
        F.avg("CARD_UTILIZATION").alias("BEH_AVG_UTILIZATION"),
        F.max("CARD_UTILIZATION").alias("BEH_MAX_UTILIZATION"),
        F.avg("OVER_LIMIT").alias("BEH_PCT_MONTHS_OVER_LIMIT"),
        F.sum("CREDIT_CARD_DRAWINGS").alias("BEH_TOTAL_DRAWINGS"),
        F.sum("CREDIT_CARD_DRAWINGS_ATM").alias("BEH_TOTAL_DRAWINGS_ATM"),
        F.sum("CREDIT_CARD_PAYMENT").alias("BEH_TOTAL_PAYMENT"),
        F.avg("NUMBER_DRAWINGS").alias("BEH_AVG_NUMBER_DRAWINGS"),
        F.avg("NUMBER_INSTALMENTS").alias("BEH_AVG_INSTALMENTS"),
    )

    # Meses entre el primer y el último registro del cliente.
    aggregated = aggregated.withColumn(
        "BEH_MONTHS_SPAN",
        F.round(
            F.months_between(F.col("BEH_LAST_DATE"), F.col("BEH_FIRST_DATE")),
            1,
        ),
    )

    # Proporción del dinero dispuesto que el cliente ha devuelto.
    aggregated = aggregated.withColumn(
        "BEH_PAYMENT_TO_DRAWINGS",
        F.when(
            F.col("BEH_TOTAL_DRAWINGS") > 0,
            F.col("BEH_TOTAL_PAYMENT") / F.col("BEH_TOTAL_DRAWINGS"),
        ),
    )

    return aggregated


def build_analytical_dataset(
    clients: DataFrame,
    behaviour_by_client: DataFrame,
) -> DataFrame:
    """Une clientes y comportamiento agregado: una fila por cliente.

    Se usa left join para no perder al ~72 % de clientes sin tarjeta.
    """
    joined = clients.join(behaviour_by_client, on="CLIENT_ID", how="left")

    return joined.withColumn(
        "HAS_BEHAVIOUR",
        F.col("BEH_NUM_RECORDS").isNotNull().cast("integer"),
    )
