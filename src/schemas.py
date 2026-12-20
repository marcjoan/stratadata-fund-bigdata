"""Esquemas explícitos de los archivos originales de FinPlus.

Escribimos los tipos a mano en lugar de usar inferSchema por tres motivos:
1. Spark no tiene que leer el archivo entero para adivinar los tipos.
2. Los tipos no dependen de lo que adivine Spark: por ejemplo, los códigos
   como EMPLOYER_ORGANIZATION_TYPE ("0005") se leen siempre como texto y
   DATE se lee como fecha.
3. Si el archivo cambia (columna nueva, nombre distinto o valor que no encaja
   con el tipo), la lectura falla y nos enteramos en vez de seguir con datos
   incorrectos.

Los nombres son los del CSV tal cual, incluida la errata CREDICT_CARD_BALANCE.
El cambio de nombre se hace después, en transform.py.
"""

from pyspark.sql.types import (
    DateType,
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)


def _fields(names: list[str], data_type) -> list[StructField]:
    """Crea varios campos del mismo tipo. Todos admiten nulos."""
    return [StructField(name, data_type, True) for name in names]


CLIENTS_SCHEMA = StructType(
    _fields(["CLIENT_ID"], StringType())
    + _fields(["NON_COMPLIANT_CONTRACT"], IntegerType())
    + _fields(["NAME_PRODUCT_TYPE", "GENDER"], StringType())
    + _fields(["TOTAL_INCOME", "AMOUNT_PRODUCT", "INSTALLMENT"], DoubleType())
    + _fields(["EDUCATION", "MARITAL_STATUS", "HOME_SITUATION"], StringType())
    + _fields(
        [
            "REGION_SCORE",
            "AGE_IN_YEARS",
            "JOB_SENIORITY",
            "HOME_SENIORITY",
            "LAST_UPDATE",
        ],
        DoubleType(),
    )
    + _fields(["OWN_INSURANCE_CAR"], StringType())
    + _fields(
        [
            "CAR_AGE",
            "FAMILY_SIZE",
            "REACTIVE_SCORING",
            "PROACTIVE_SCORING",
            "BEHAVIORAL_SCORING",
            "DAYS_LAST_INFO_CHANGE",
            "NUMBER_OF_PRODUCTS",
        ],
        DoubleType(),
    )
    + _fields(["OCCUPATION"], StringType())
    + _fields(["DIGITAL_CLIENT"], IntegerType())
    + _fields(
        ["HOME_OWNER", "EMPLOYER_ORGANIZATION_TYPE", "CURRENCY"],
        StringType(),
    )
    + _fields(
        [
            "NUM_PREVIOUS_LOAN_APP",
            "LOAN_ANNUITY_PAYMENT_MAX",
            "LOAN_ANNUITY_PAYMENT_MIN",
            "LOAN_ANNUITY_PAYMENT_SUM",
            "LOAN_APPLICATION_AMOUNT_MAX",
            "LOAN_APPLICATION_AMOUNT_MIN",
            "LOAN_APPLICATION_AMOUNT_SUM",
            "LOAN_CREDIT_GRANTED_MAX",
            "LOAN_CREDIT_GRANTED_MIN",
            "LOAN_CREDIT_GRANTED_SUM",
            "LOAN_VARIABLE_RATE_MAX",
            "LOAN_VARIABLE_RATE_MIN",
            "NUM_STATUS_ANNULLED",
            "NUM_STATUS_AUTHORIZED",
            "NUM_STATUS_DENIED",
            "NUM_STATUS_NOT_USED",
            "NUM_FLAG_INSURED",
        ],
        DoubleType(),
    )
)


BEHAVIOURAL_SCHEMA = StructType(
    _fields(["CONTRACT_ID", "CLIENT_ID"], StringType())
    + _fields(["DATE"], DateType())
    + _fields(
        [
            "CREDICT_CARD_BALANCE",
            "CREDIT_CARD_LIMIT",
            "CREDIT_CARD_DRAWINGS_ATM",
            "CREDIT_CARD_DRAWINGS",
            "CREDIT_CARD_DRAWINGS_POS",
            "CREDIT_CARD_DRAWINGS_OTHER",
            "CREDIT_CARD_PAYMENT",
            "NUMBER_DRAWINGS_ATM",
        ],
        DoubleType(),
    )
    + _fields(["NUMBER_DRAWINGS"], IntegerType())
    + _fields(["NUMBER_INSTALMENTS"], DoubleType())
    + _fields(["CURRENCY"], StringType())
)
