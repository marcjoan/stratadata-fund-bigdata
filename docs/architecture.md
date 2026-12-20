# ETL de FinPlus: decisiones e incidencias

## Flujo

```
data/raw/*.csv
  └─ ingesta con esquema explícito (src/schemas.py, FAILFAST + cabecera validada)
      └─ controles de entrada (CLIENT_ID único, objetivo ∈ {0,1}, moneda, fechas, huérfanos)
          └─ limpieza (src/transform.py)
              └─ agregación de BEHAVIOURAL por cliente
                  └─ left join con CLIENTS + HAS_BEHAVIOUR
                      └─ controles de salida (162.977 filas, sin duplicados)
                          └─ data/processed/*.parquet
```

Comando: `docker compose run --rm finplus python scripts/run_pipeline.py` (≈30 s).

## Salidas (data/processed/, Parquet)

| Dataset | Granularidad | Filas |
| --- | --- | ---: |
| `clients_clean` | 1 fila por cliente | 162.977 |
| `behavioural_clean` | 1 fila por contrato y mes | 1.724.854 |
| `behaviour_by_client` | 1 fila por cliente con tarjeta | 46.046 |
| `analytical_dataset` | 1 fila por cliente | 162.977 (62 columnas) |

## Decisiones

- **Esquema explícito** en lugar de `inferSchema`: tipos estables, lectura más rápida y fallo inmediato si cambia el archivo.
- **`CREDICT_CARD_BALANCE` → `CREDIT_CARD_BALANCE`**, nombre documentado en el diccionario.
- **Y/N → 1/0** en `OWN_INSURANCE_CAR` y `HOME_OWNER`.
- **`CURRENCY` se elimina**: siempre vale "euros" (se comprueba antes).
- **Variables mensuales**: `CARD_UTILIZATION` = saldo / límite (nulo si el límite es 0) y `OVER_LIMIT` (saldo > límite).
- **Agregación por cliente** (prefijo `BEH_`): nº de contratos y registros, primera/última fecha, meses de historial, saldo medio y máximo, límite medio, uso medio y máximo, % de meses por encima del límite, disposiciones totales (y en cajero), pagos totales, pagos/disposiciones, nº medio de disposiciones y de plazos.
- **Left join**: se conservan los 116.931 clientes (72 %) sin tarjeta, marcados con `HAS_BEHAVIOUR = 0`. Su tasa de incumplimiento es 7,88 % frente al 8,72 % de los que tienen tarjeta.
- **No se imputan nulos** en el ETL. La imputación se hará dentro de la validación de ML para evitar fugas.

## Incidencias detectadas (sin corregir, documentadas)

1. Nombre de columna: `CREDICT_CARD_BALANCE` en el CSV frente a `CREDIT_CARD_BALANCE` en el diccionario.
2. Formato de `DATE`: el diccionario dice dd/mm/YYYY y el archivo usa `yyyy-MM-dd`.
3. El diccionario cita `CLIENT.CSV`; el archivo se llama `CLIENTS.csv`.
4. Los valores de `EDUCATION`, etc. están en inglés en el CSV y en español en el diccionario.
5. `CREDIT_CARD_DRAWINGS` ≠ ATM + POS + OTHER en **3.023 filas** (diferencia > 0,01 €), aunque el diccionario lo define como la suma.
6. **338.109 filas (19,6 %)** tienen `CREDIT_CARD_LIMIT = 0`: no se puede calcular el uso de la tarjeta.
7. El uso de la tarjeta llega a 4,14 (saldo 4 veces el límite).

## Riesgos para Machine Learning (momento de disponibilidad)

- `BEHAVIORAL_SCORING` es, según el diccionario, "un análisis a posteriori" para revisar contratos vigentes: posible **fuga de información** respecto a `NON_COMPLIANT_CONTRACT`.
- No hay fecha de contratación ni de incumplimiento: no se puede garantizar que los meses de BEHAVIOURAL (2013-12-08 a 2021-12-31) sean anteriores al incumplimiento.
- Solo el 28 % de los clientes tiene comportamiento: las variables `BEH_*` son nulas para el resto.
