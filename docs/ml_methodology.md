# Metodología de Machine Learning

## Objetivo

El experimento evalúa si un conjunto reducido de variables contractuales permite discriminar el incumplimiento observado mejor que una referencia basada únicamente en la prevalencia.

La unidad de análisis es el cliente y la clase positiva corresponde a **NON_COMPLIANT_CONTRACT = 1**. De 162.977 clientes, 13.236 pertenecen a la clase positiva, un 8,12 %.

El resultado debe interpretarse como una comparación experimental dentro de la muestra disponible. No se plantea como un modelo listo para producción.

## Dataset de entrada

El notebook utiliza **data/processed/analytical_dataset**, generado por el ETL de PySpark. Antes de entrenar comprueba que:

- Cada fila representa un cliente.
- **CLIENT_ID** no contiene nulos ni duplicados.
- La etiqueta solo contiene 0 y 1.
- El número de filas coincide con el resultado del ETL.

El experimento se reproduce en **notebooks/02_machine_learning.ipynb**.

## Selección de variables

Se utiliza un conjunto reducido para disminuir el riesgo de fuga de información.

| Variable | Tipo | Motivo de inclusión |
| --- | --- | --- |
| TOTAL_INCOME | Numérica | Capacidad económica registrada |
| AMOUNT_PRODUCT | Numérica | Importe asociado al producto |
| INSTALLMENT | Numérica | Cuota contractual |
| NAME_PRODUCT_TYPE | Categórica | Segmento de producto |

Se excluyen del experimento inicial:

- **CLIENT_ID**, porque es un identificador y no una característica predictiva.
- **HAS_BEHAVIOUR** y variables **BEH_**, porque no se puede acreditar que todo el historial sea anterior al resultado.
- Scores reactivos, proactivos o conductuales cuyo momento de cálculo no está confirmado.
- Antecedentes de solicitudes con temporalidad no verificada.
- Atributos demográficos, al quedar fuera del alcance inicial la evaluación de equidad.

La selección es deliberadamente conservadora. Puede limitar el rendimiento, pero evita presentar como válidas variables potencialmente posteriores al resultado.

## División de datos

La muestra se divide por cliente y de forma estratificada:

- 60 % para entrenamiento.
- 20 % para validación.
- 20 % para prueba.

Se utiliza semilla 42 para reproducibilidad. La estratificación conserva aproximadamente la proporción de positivos en los tres subconjuntos.

El conjunto de prueba permanece reservado hasta haber seleccionado modelo y umbral.

## Preprocesamiento

Todo el preprocesamiento se integra en pipelines de scikit-learn y se ajusta únicamente con entrenamiento.

### Variables numéricas

- Imputación de valores ausentes mediante una estrategia aprendida con entrenamiento.
- Escalado para la regresión logística cuando corresponde.

### Variable categórica

- Imputación de categorías ausentes.
- Codificación one-hot.
- Tratamiento de categorías desconocidas para evitar errores en validación o prueba.

Encapsular estos pasos dentro del pipeline evita que estadísticas calculadas con validación o prueba influyan en el entrenamiento.

## Modelos comparados

### Referencia de prevalencia

Se utiliza **DummyClassifier** como línea base. Asigna una puntuación relacionada con la prevalencia sin aprender relaciones entre variables y resultado.

La referencia permite comprobar si los candidatos aportan información real respecto a una estrategia trivial.

### Regresión logística

Modelo lineal interpretable que actúa como primer candidato. Utiliza ponderación de clases para tener en cuenta el desbalance.

### Gradient boosting

Modelo no lineal capaz de capturar interacciones y relaciones más complejas entre variables. También se configura para tratar el desbalance de la clase positiva.

## Métrica de selección

La métrica principal es **average precision (AP)**. Esta métrica resume la relación entre precision y recall a lo largo de los posibles umbrales y es adecuada cuando la clase positiva es minoritaria.

No se selecciona por accuracy, porque predecir siempre la clase negativa produciría un valor elevado sin identificar incumplimientos.

También se informan:

- **Precision**: positivos reales entre las alertas.
- **Recall**: positivos detectados entre todos los positivos.
- **F1**: media armónica de precision y recall.
- **Matriz de confusión**: verdaderos negativos, falsos positivos, falsos negativos y verdaderos positivos.

## Selección del modelo y umbral

1. Los modelos se ajustan con entrenamiento.
2. Se calcula average precision en validación.
3. Se selecciona el candidato con mayor AP si mejora la referencia.
4. Para el modelo seleccionado se busca el umbral que maximiza F1 en validación.
5. En caso de empate, se conserva el umbral más bajo.
6. Modelo y umbral se evalúan una sola vez sobre prueba.

Este procedimiento evita elegir el umbral mirando directamente el conjunto final.

## Resultados de validación

| Modelo | Average precision |
| --- | ---: |
| Referencia de prevalencia | 0,0812 |
| Regresión logística | 0,0881 |
| Gradient boosting | 0,1278 |

Gradient boosting obtiene la mejor AP y se selecciona con un umbral de 0,5322, elegido sobre validación.

## Resultados de prueba

| Modelo | AP | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| Referencia de prevalencia | 0,0812 | 0,0000 | 0,0000 | 0,0000 |
| Gradient boosting | 0,1274 | 0,1264 | 0,4216 | 0,1944 |

El modelo mejora la ordenación de casos respecto a la prevalencia. Con el umbral elegido identifica aproximadamente el 42 % de los positivos, pero solo alrededor del 13 % de sus alertas corresponde a positivos reales.

La mejora es medible, aunque limitada. El número de falsas alertas sería demasiado alto para utilizar el modelo sin definir costes y controles adicionales.

## Interpretación

- Una AP de 0,1274 supera la prevalencia aproximada de 0,0812.
- El recall de 0,4216 indica que se detecta una parte relevante, pero no la mayoría completa, de los positivos.
- La precision de 0,1264 implica una proporción alta de falsos positivos.
- F1 resume el compromiso del umbral seleccionado, pero no sustituye una función de costes de negocio.

Las puntuaciones no se interpretan como probabilidades calibradas.

## Limitaciones metodológicas

1. No existen fechas suficientes para construir una partición temporal.
2. No se conoce el horizonte exacto del incumplimiento.
3. La disponibilidad previa al resultado no está acreditada para todas las variables.
4. El umbral se optimiza por F1 y no por coste económico.
5. No se evalúa calibración.
6. No se realiza evaluación de equidad.
7. No existe validación externa.
8. La muestra histórica puede no representar clientes futuros.

Estas limitaciones se desarrollan en [limitations.md](limitations.md).

## Reproducción

Desde la raíz del proyecto:

~~~bash
docker compose build
docker compose run --rm finplus python scripts/run_pipeline.py
docker compose up -d
~~~

Después:

1. Abrir http://localhost:8888.
2. Entrar en **notebooks/**.
3. Abrir **02_machine_learning.ipynb**.
4. Seleccionar **Run All Cells**.
5. Comprobar que los recuentos, métricas y matrices coinciden con esta documentación.

También puede ejecutarse sin reemplazar el notebook original:

~~~bash
docker compose run --rm finplus jupyter nbconvert --to notebook --execute notebooks/02_machine_learning.ipynb --output-dir=/tmp --output=finplus_ml.ipynb --ExecutePreprocessor.timeout=1200
~~~

## Relación con el dashboard

Las métricas globales se exportan a **dashboard/metricas_ml.json** y se incorporan al HTML al regenerarlo. Los filtros descriptivos del dashboard no recalculan el modelo; la vista de ML muestra los resultados globales de validación y prueba.

Después de modificar el ETL, las variables o el entrenamiento, deben repetirse el notebook, la exportación de métricas y la generación del dashboard.

## Trabajo futuro

Para avanzar hacia un modelo utilizable serían necesarios:

- Definir fecha de decisión y horizonte de predicción.
- Utilizar validación temporal.
- Confirmar disponibilidad de variables.
- Acordar costes de errores.
- Calibrar puntuaciones.
- Evaluar equidad y estabilidad.
- Validar sobre un periodo externo.
- Monitorizar deriva de datos y rendimiento.
