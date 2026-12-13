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

import pandas as pd

from src.quality import (
    compare_columns_with_dictionary,
    date_range_summary,
    duplicate_key_summary,
    numeric_range_summary,
    value_distribution,
)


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

def test_duplicate_contract_and_date(spark) -> None:
    dataframe = spark.createDataFrame(
        [
            ("C1", "2026-01-01"),
            ("C1", "2026-01-01"),
            ("C1", "2026-02-01"),
        ],
        ["CONTRACT_ID", "DATE"],
    )

    result = duplicate_key_summary(
        dataframe,
        ["CONTRACT_ID", "DATE"],
    )

    assert result == {
        "duplicated_combinations": 1,
        "extra_rows": 1,
    }


def test_numeric_ranges(spark) -> None:
    dataframe = spark.createDataFrame(
        [(18, 1000.0), (40, 2500.0)],
        ["AGE_IN_YEARS", "TOTAL_INCOME"],
    )

    result = numeric_range_summary(
        dataframe,
        ["AGE_IN_YEARS", "TOTAL_INCOME"],
    )

    assert result["AGE_IN_YEARS"] == {
        "minimum": 18,
        "maximum": 40,
    }


def test_dictionary_comparison(spark) -> None:
    dataframe = spark.createDataFrame(
        [(1, 100.0)],
        ["CLIENT_ID", "UNKNOWN_COLUMN"],
    )

    dictionary = pd.DataFrame(
        {
            "Table": ["CLIENT.CSV", "CLIENT.CSV"],
            "Field": ["CLIENT_ID", "TOTAL_INCOME"],
        }
    )

    result = compare_columns_with_dictionary(
        dataframe,
        dictionary,
        "CLIENT.CSV",
    )

    assert result == {
        "undocumented_columns": ["UNKNOWN_COLUMN"],
        "missing_documented_fields": ["TOTAL_INCOME"],
    }