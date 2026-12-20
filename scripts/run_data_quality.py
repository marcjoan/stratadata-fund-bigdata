"""Ejecuta una primera revisión de calidad sobre los datos reales."""

from src.ingestion import (
    read_behavioural,
    read_clients,
    read_data_dictionary,
    validate_input_files,
)
from src.quality import (
    client_coverage,
    compare_columns_with_dictionary,
    date_range_summary,
    duplicate_count,
    duplicate_key_summary,
    key_summary,
    missing_required_columns,
    null_counts,
    numeric_range_summary,
    value_distribution,
)
from src.spark_session import get_spark_session


CLIENTS_REQUIRED_COLUMNS = {"CLIENT_ID", "NON_COMPLIANT_CONTRACT"}
BEHAVIOURAL_REQUIRED_COLUMNS = {"CONTRACT_ID", "CLIENT_ID", "DATE"}


def print_dataset_summary(name: str, dataframe, key_column: str) -> None:
    """Muestra por terminal los principales controles de un dataset."""
    print(f"\n{'=' * 20} {name} {'=' * 20}")
    print(f"Filas: {dataframe.count()}")
    print(f"Columnas: {len(dataframe.columns)}")
    print(f"Duplicados completos: {duplicate_count(dataframe)}")
    print(f"Resumen de {key_column}: {key_summary(dataframe, key_column)}")
    print("\nEsquema detectado:")
    dataframe.printSchema()
    print("\nNulos por columna:")
    null_counts(dataframe).show(len(dataframe.columns), truncate=False)


def main() -> None:
    # Antes de iniciar Spark comprobamos que los archivos están disponibles.
    paths = validate_input_files()
    print("Archivos encontrados:")
    for name, path in paths.items():
        print(f"- {name}: {path}")

    spark = get_spark_session("FinPlusDataQuality")

    try:
        clients = read_clients(spark).cache()
        behavioural = read_behavioural(spark).cache()
        dictionary = read_data_dictionary()

        missing_clients = missing_required_columns(
            clients,
            CLIENTS_REQUIRED_COLUMNS,
        )
        missing_behavioural = missing_required_columns(
            behavioural,
            BEHAVIOURAL_REQUIRED_COLUMNS,
        )

        if missing_clients or missing_behavioural:
            raise ValueError(
                "Columnas obligatorias ausentes. "
                f"CLIENTS: {missing_clients}. "
                f"BEHAVIOURAL: {missing_behavioural}."
            )

        print_dataset_summary("CLIENTS", clients, "CLIENT_ID")
        print_dataset_summary("BEHAVIOURAL", behavioural, "CONTRACT_ID")

        print("\n==================== COBERTURA ====================")
        print(client_coverage(clients, behavioural))

        print("\n==================== FECHAS ====================")
        print(date_range_summary(behavioural, "DATE"))

        print("\n============ CONTRATO Y FECHA ============")
        print(
            duplicate_key_summary(
                behavioural,
                ["CONTRACT_ID", "DATE"],
            )
        )

        print("\n============= VARIABLE OBJETIVO =============")
        value_distribution(
            clients,
            "NON_COMPLIANT_CONTRACT",
        ).show(truncate=False)

        print("\n==================== RANGOS ====================")
        ranges = numeric_range_summary(
            clients,
            [
                "AGE_IN_YEARS",
                "TOTAL_INCOME",
                "AMOUNT_PRODUCT",
                "INSTALLMENT",
            ],
        )

        for column, values in ranges.items():
            print(f"{column}: {values}")

        print("\n================== DICCIONARIO ==================")

        clients_dictionary_check = compare_columns_with_dictionary(
            clients,
            dictionary,
            "CLIENT.CSV",
        )

        behavioural_dictionary_check = compare_columns_with_dictionary(
            behavioural,
            dictionary,
            "BEHAVIOURAL.CSV",
        )

        print("CLIENTS:", clients_dictionary_check)
        print("BEHAVIOURAL:", behavioural_dictionary_check)

        print("\n==================== DICCIONARIO ====================")
        print(f"Filas: {len(dictionary)}")
        print(f"Columnas: {list(dictionary.columns)}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
