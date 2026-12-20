"""Pruebas del ETL con DataFrames pequeños inventados."""

import datetime as dt

import pytest

from src.pipeline import check_input
from src.spark_session import get_spark_session
from src.transform import (
    aggregate_behaviour_by_client,
    build_analytical_dataset,
    clean_behavioural,
    clean_clients,
)


@pytest.fixture(scope="module")
def spark():
    session = get_spark_session("FinPlusTransformTests")
    yield session
    session.stop()


@pytest.fixture
def clients(spark):
    return spark.createDataFrame(
        [
            (" C1 ", 0, "Y", "N", "euros", "0005"),
            ("C2", 1, "N", "Y", "euros", None),
            ("C3", 0, None, "y", "euros", "0001"),
        ],
        [
            "CLIENT_ID",
            "NON_COMPLIANT_CONTRACT",
            "OWN_INSURANCE_CAR",
            "HOME_OWNER",
            "CURRENCY",
            "EMPLOYER_ORGANIZATION_TYPE",
        ],
    )


@pytest.fixture
def behavioural(spark):
    columns = [
        "CONTRACT_ID",
        "CLIENT_ID",
        "DATE",
        "CREDICT_CARD_BALANCE",
        "CREDIT_CARD_LIMIT",
        "CREDIT_CARD_DRAWINGS",
        "CREDIT_CARD_DRAWINGS_ATM",
        "CREDIT_CARD_PAYMENT",
        "NUMBER_DRAWINGS",
        "NUMBER_INSTALMENTS",
        "CURRENCY",
    ]
    return spark.createDataFrame(
        [
            ("K1", "C1", dt.date(2021, 1, 31), 500.0, 1000.0, 100.0, 0.0, 50.0, 2, 1.0, "euros"),
            ("K1", "C1", dt.date(2021, 2, 28), 1200.0, 1000.0, 300.0, 100.0, 100.0, 4, 1.0, "euros"),
            ("K2", "C2", dt.date(2021, 1, 31), 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0.0, "euros"),
        ],
        columns,
    )


def test_clean_clients(clients) -> None:
    result = {row["CLIENT_ID"]: row for row in clean_clients(clients).collect()}

    assert "CURRENCY" not in clean_clients(clients).columns
    assert result["C1"]["OWN_INSURANCE_CAR"] == 1
    assert result["C1"]["HOME_OWNER"] == 0
    assert result["C3"]["OWN_INSURANCE_CAR"] is None
    assert result["C3"]["HOME_OWNER"] == 1
    assert result["C1"]["EMPLOYER_ORGANIZATION_TYPE"] == "0005"


def test_clean_behavioural(behavioural) -> None:
    result = clean_behavioural(behavioural)
    rows = result.orderBy("CLIENT_ID", "DATE").collect()

    assert "CREDIT_CARD_BALANCE" in result.columns
    assert "CREDICT_CARD_BALANCE" not in result.columns
    assert rows[0]["CARD_UTILIZATION"] == pytest.approx(0.5)
    assert rows[1]["OVER_LIMIT"] == 1
    # Límite 0: no se puede calcular el uso.
    assert rows[2]["CARD_UTILIZATION"] is None
    assert rows[2]["OVER_LIMIT"] == 0


def test_aggregate_one_row_per_client(behavioural) -> None:
    aggregated = aggregate_behaviour_by_client(clean_behavioural(behavioural))
    rows = {row["CLIENT_ID"]: row for row in aggregated.collect()}

    assert set(rows) == {"C1", "C2"}
    assert rows["C1"]["BEH_NUM_RECORDS"] == 2
    assert rows["C1"]["BEH_NUM_CONTRACTS"] == 1
    assert rows["C1"]["BEH_TOTAL_DRAWINGS"] == pytest.approx(400.0)
    assert rows["C1"]["BEH_PAYMENT_TO_DRAWINGS"] == pytest.approx(150 / 400)
    assert rows["C1"]["BEH_PCT_MONTHS_OVER_LIMIT"] == pytest.approx(0.5)
    assert rows["C2"]["BEH_PAYMENT_TO_DRAWINGS"] is None


def test_analytical_dataset_keeps_all_clients(clients, behavioural) -> None:
    analytical = build_analytical_dataset(
        clean_clients(clients),
        aggregate_behaviour_by_client(clean_behavioural(behavioural)),
    )
    rows = {row["CLIENT_ID"]: row for row in analytical.collect()}

    assert analytical.count() == 3
    assert rows["C1"]["HAS_BEHAVIOUR"] == 1
    assert rows["C3"]["HAS_BEHAVIOUR"] == 0
    assert rows["C3"]["BEH_NUM_RECORDS"] is None


def test_check_input_detects_orphans(clients, behavioural, spark) -> None:
    extra = spark.createDataFrame(
        [("K9", "C99", behavioural.first()["DATE"], 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0.0, "euros")],
        behavioural.schema,
    )

    with pytest.raises(ValueError, match="no existen en CLIENTS"):
        check_input(clients, behavioural.unionByName(extra))
