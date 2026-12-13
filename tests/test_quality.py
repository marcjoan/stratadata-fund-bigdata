"""Pruebas de las funciones básicas de calidad."""

import pytest

from src.quality import (
    client_coverage,
    duplicate_count,
    key_summary,
    missing_required_columns,
    null_counts,
)
from src.spark_session import get_spark_session


@pytest.fixture(scope="module")
def spark():
    """Crea una sesión Spark compartida para no iniciar una por cada prueba."""
    session = get_spark_session("FinPlusQualityTests")
    yield session
    session.stop()


def test_missing_required_columns(spark) -> None:
    dataframe = spark.createDataFrame([(1, "A")], ["CLIENT_ID", "CATEGORY"])

    missing = missing_required_columns(
        dataframe,
        {"CLIENT_ID", "NON_COMPLIANT_CONTRACT"},
    )

    assert missing == ["NON_COMPLIANT_CONTRACT"]


def test_duplicates_nulls_and_key_summary(spark) -> None:
    dataframe = spark.createDataFrame(
        [(1, "A"), (1, "A"), (2, None)],
        ["CLIENT_ID", "CATEGORY"],
    )

    assert duplicate_count(dataframe) == 1
    assert key_summary(dataframe, "CLIENT_ID") == {
        "total_rows": 3,
        "null_keys": 0,
        "distinct_keys": 2,
        "duplicated_keys": 1,
    }

    null_result = {
        row["column"]: row["null_count"]
        for row in null_counts(dataframe).collect()
    }
    assert null_result == {"CATEGORY": 1, "CLIENT_ID": 0}


def test_client_coverage(spark) -> None:
    clients = spark.createDataFrame([(1,), (2,), (3,)], ["CLIENT_ID"])
    behavioural = spark.createDataFrame([(1,), (1,), (4,)], ["CLIENT_ID"])

    assert client_coverage(clients, behavioural) == {
        "clients_with_master_record": 3,
        "clients_with_behaviour": 2,
        "clients_without_behaviour": 2,
        "behaviour_clients_without_master": 1,
    }
