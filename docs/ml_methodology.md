# Metodología de Machine Learning

## Objetivo y datos

Evaluar si un conjunto reducido de variables contractuales permite discriminar el incumplimiento observado en FinPlus. La unidad de análisis es el cliente y la clase positiva corresponde a `NON_COMPLIANT_CONTRACT = 1`. En la revisión inicial, 13.236 de 162.977 clientes pertenecen a la clase positiva (8,12 %).

La entrada es `data/processed/analytical_dataset`, el Parquet generado por el ETL de PySpark. El notebook comprueba que cada cliente tiene un identificador válido y único y que las etiquetas pertenecen a las clases 0 y 1.

| Variables | Uso en el experimento |
| --- | --- |
| `TOTAL_INCOME`, `AMOUNT_PRODUCT`, `INSTALLMENT`, `NAME_PRODUCT_TYPE` | Candidatas por su relación con la ficha contractual. La fecha real de captura sigue sin verificarse. |
| `CLIENT_ID` y `NON_COMPLIANT_CONTRACT` | El identificador se usa para comprobar la granularidad y ordenar las filas antes de la partición. La etiqueta se usa como variable objetivo. |
| `HAS_BEHAVIOUR`, agregados `BEH_*`, *scores* y antecedentes | Se excluyen del experimento inicial porque su disponibilidad antes del resultado no está acreditada. |
| Atributos demográficos | Se excluyen de la selección inicial. La evaluación de equidad queda fuera de este experimento. |

## Protocolo experimental

1. Dividir por cliente y estratificar por clase en entrenamiento (60 %), validación (20 %) y prueba (20 %), con semilla 42.
2. Ajustar la referencia de prevalencia (`DummyClassifier`), una regresión logística y un clasificador de *gradient boosting*. Los dos modelos candidatos ponderan las clases. La imputación, la escala y la codificación categórica se ajustan solo con entrenamiento.
3. Seleccionar el modelo por *average precision* (AP) en validación. Si ningún candidato mejora la referencia, conservarla. Para un candidato seleccionado, fijar el umbral que maximiza F1 en validación. En caso de empate se toma el umbral más bajo.
4. Evaluar la referencia y el modelo seleccionado en la prueba reservada. Mostrar AP, precisión, recall y F1. La matriz de confusión del modelo seleccionado muestra cuántos aciertos, falsas alertas e incumplimientos omitidos hubo.

## Resultados verificados con el ETL en Docker

En validación, la AP fue 0,1278 para *gradient boosting*, 0,0881 para regresión logística y 0,0812 para la referencia. Se seleccionó *gradient boosting* con umbral 0,5322.

| Modelo en prueba | AP | Precisión | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| Referencia de prevalencia | 0,0812 | 0,0000 | 0,0000 | 0,0000 |
| Gradient boosting | 0,1274 | 0,1264 | 0,4216 | 0,1944 |

El candidato mejora la capacidad de ordenar casos respecto a la referencia. En el umbral elegido identifica alrededor del 42 % de los positivos, y alrededor del 13 % de sus alertas corresponde a positivos reales. Las métricas se verificaron ejecutando todas las celdas en Jupyter con el Parquet `analytical_dataset` generado directamente por el ETL en Docker (162.977 filas y 62 columnas).

## Interpretación y límites

- Las métricas describen la discriminación de la etiqueta en una muestra histórica. Sin fechas fiables de captura y de resultado, la evaluación aleatoria no permite estimar rendimiento futuro ni descartar fuga temporal.
- Las puntuaciones de modelos con ponderación de clases pueden estar descalibradas. El umbral es exploratorio y responde a F1 porque no se han definido los costes de los errores.
- Para evaluar un uso prospectivo hacen falta una fecha de decisión, un horizonte de incumplimiento y una partición temporal. Para fijar un umbral de operación hacen falta costes de falsos positivos y falsos negativos y una evaluación de equidad.

## Reproducción

Desde la raíz del proyecto, ejecutar el ETL y arrancar JupyterLab.

```bash
docker compose run --rm finplus python scripts/run_pipeline.py
docker compose up
```

Abrir [02_machine_learning.ipynb](../notebooks/02_machine_learning.ipynb) y ejecutar todas las celdas. Las tablas y gráficas muestran los resultados agregados de validación y prueba.
