# Limitaciones y riesgos de interpretación

## Alcance

El proyecto proporciona una solución académica y reproducible para explorar los datos de FinPlus. Los resultados permiten describir la muestra y comparar modelos, pero no acreditan un sistema preparado para tomar decisiones crediticias reales.

Las limitaciones siguientes deben considerarse al interpretar el EDA, el dashboard y el experimento de Machine Learning.

## 1. Falta de referencia temporal del resultado

Los datos no incluyen una fecha fiable de contratación, una fecha de decisión y una fecha de incumplimiento que permitan ordenar todos los eventos.

BEHAVIOURAL cubre desde diciembre de 2013 hasta diciembre de 2021, pero no se puede demostrar que cada observación sea anterior al incumplimiento asociado al cliente. Esta falta de secuencia temporal impide:

- Construir un corte de información completamente causal.
- Definir un horizonte de predicción.
- Realizar una validación temporal representativa.
- Afirmar que el rendimiento se mantendrá en clientes futuros.

La división aleatoria del experimento mide discriminación dentro de la muestra disponible, no rendimiento prospectivo.

## 2. Riesgo de fuga de información

Algunas variables pueden haberse calculado después del resultado. El caso más claro es **BEHAVIORAL_SCORING**, descrito como análisis a posteriori para revisar contratos vigentes.

Para reducir este riesgo, el modelo inicial excluye:

- Scores cuyo momento de disponibilidad no está acreditado.
- Agregados **BEH_** del histórico.
- Antecedentes cuya temporalidad no puede verificarse.
- Variables demográficas no necesarias para el experimento inicial.

Esta exclusión reduce la capacidad predictiva potencial, pero ofrece una evaluación más prudente.

## 3. Cobertura incompleta del comportamiento

Solo 46.046 de 162.977 clientes tienen registros en BEHAVIOURAL, una cobertura del 28,25 %. Los 116.931 restantes se conservan mediante una unión izquierda.

No disponer de historial no equivale a no tener actividad. Puede indicar:

- Ausencia de producto de tarjeta.
- Falta de cobertura en el archivo entregado.
- Incorporación fuera del periodo observado.
- Otra causa no documentada.

Por ello, **HAS_BEHAVIOUR** mide disponibilidad de datos, no comportamiento financiero.

## 4. Valores nulos

CLIENTS contiene variables con porcentajes elevados de nulos:

| Variable | Porcentaje de nulos |
| --- | ---: |
| CAR_AGE | 65,99 % |
| REACTIVE_SCORING | 56,39 % |
| EDUCATION | 24,32 % |
| BEHAVIORAL_SCORING | 19,79 % |
| EMPLOYER_ORGANIZATION_TYPE | 18,08 % |
| JOB_SENIORITY | 17,90 % |
| NUMBER_OF_PRODUCTS | 13,44 % |

El ETL no imputa estos valores de forma general. En Machine Learning, la imputación se ajusta únicamente con entrenamiento dentro del pipeline para evitar utilizar información de validación o prueba.

## 5. Desbalance de clases

La clase positiva representa 13.236 clientes, un 8,12 % de la muestra. Un modelo que predijera siempre ausencia de incumplimiento tendría una accuracy elevada sin aportar utilidad.

Por este motivo:

- La selección usa average precision.
- Se informan precision, recall y F1.
- Se muestra la matriz de confusión.
- La accuracy no se usa como criterio principal.

Incluso el modelo seleccionado mantiene una precision aproximada del 12,64 %. Muchas alertas serían falsos positivos, por lo que no debe utilizarse de forma operativa.

## 6. Umbral sin costes de negocio

El umbral 0,5322 maximiza F1 en validación. Esta elección trata precision y recall de forma equilibrada, pero FinPlus no ha proporcionado el coste de:

- No detectar un incumplimiento.
- Revisar una falsa alerta.
- Rechazar o retrasar una operación válida.

Sin una función de costes, el umbral es experimental. Un uso real debería optimizarse según impacto económico y política de riesgo.

## 7. Calibración

Los modelos con ponderación de clases pueden producir puntuaciones que no representan probabilidades calibradas. El proyecto evalúa principalmente la ordenación de casos.

Antes de interpretar una puntuación como probabilidad serían necesarias curvas de calibración, Brier score, calibración sobre una muestra separada y seguimiento posterior.

## 8. Equidad y variables sensibles

La evaluación de equidad queda fuera del experimento actual. Aunque el modelo reducido no utiliza atributos demográficos, pueden existir relaciones indirectas a través de otras variables.

Antes de un uso real sería necesario evaluar rendimiento y tasas de error por grupos relevantes, revisar discriminación directa e indirecta y cumplir la normativa aplicable.

## 9. Calidad y coherencia de las fuentes

Se han detectado incidencias que no pueden resolverse sin una regla de negocio adicional:

- Diferencia entre CREDICT_CARD_BALANCE y CREDIT_CARD_BALANCE.
- Descripción de fecha distinta al formato real.
- Nombre CLIENT.CSV en el diccionario frente a CLIENTS.csv.
- Categorías traducidas de forma diferente entre diccionario y CSV.
- 3.023 filas donde las disposiciones no coinciden con la suma de componentes.
- 338.109 filas con límite de tarjeta igual a cero.
- Utilización de tarjeta superior a cuatro veces el límite en valores extremos.

El proyecto documenta estas incidencias y evita corregirlas mediante supuestos no confirmados.

## 10. Evolución temporal y composición

Las gráficas mensuales no representan necesariamente una cohorte fija. Los clientes observados pueden cambiar de un mes a otro. Por tanto, una variación en la media puede deberse a:

- Cambio real de comportamiento.
- Cambio en la composición de clientes.
- Diferente cobertura de contratos.
- Falta de observaciones en un periodo.

Abril de 2017 no contiene datos. Las visualizaciones conservan el hueco en lugar de interpolarlo.

## 11. Comparaciones descriptivas

Las diferencias entre productos, edades, propiedad de vivienda o tramos de importe son asociaciones descriptivas. No demuestran causalidad y pueden estar influidas por variables no observadas.

Los segmentos pequeños deben interpretarse junto a sus recuentos. El dashboard oculta determinadas medias temporales cuando la base es inferior a diez clientes.

## 12. Privacidad y publicación

Los archivos originales y los Parquet procesados no se incluyen en Git. El dashboard exporta agregados y no incorpora **CLIENT_ID**.

Aun así, una aplicación real necesitaría controles adicionales de acceso, retención, trazabilidad, minimización de datos y revisión de posibles grupos demasiado pequeños.

## 13. Alcance técnico

La solución está diseñada para ejecución local con Docker. No incluye:

- Despliegue productivo.
- Autenticación de usuarios.
- Orquestación programada.
- Registro centralizado de ejecuciones.
- Monitorización de deriva de datos o modelos.
- Versionado formal de datasets y modelos.
- API de inferencia.

Estas funcionalidades no son necesarias para el alcance académico, pero serían obligatorias en producción.

## Mejoras futuras

Para avanzar hacia una evaluación más sólida se recomienda:

1. Incorporar fechas de decisión, contratación e incumplimiento.
2. Definir un horizonte de predicción y una partición temporal.
3. Confirmar el momento de disponibilidad de cada variable.
4. Acordar costes de falsos positivos y falsos negativos.
5. Calibrar las puntuaciones.
6. Evaluar equidad y estabilidad por segmentos.
7. Validar sobre un periodo o conjunto externo.
8. Añadir seguimiento de deriva y rendimiento.
9. Resolver las incidencias del diccionario con el responsable del dato.

## Conclusión

El proyecto es válido como análisis descriptivo y experimento de clasificación dentro de la muestra proporcionada. La documentación y las comprobaciones realizadas permiten reproducirlo y entender sus riesgos, pero no justifican automatizar decisiones individuales ni afirmar rendimiento futuro.
