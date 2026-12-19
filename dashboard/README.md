# FinPlus · Dashboard de cartera

Desde la raíz del proyecto en la rama feat/dashboard, con el servicio finplus iniciado y el Parquet ya generado, ejecutar en la terminal de Windows.

```bash
docker compose exec finplus python -m pytest dashboard/test_dashboard.py -q
docker compose exec finplus python dashboard/generar.py
```

Abrir dashboard/FinPlus.html en el navegador. Si falta data/processed/analytical_dataset o data/processed/behavioural_clean, ejecutar primero el ETL del equipo con docker compose exec finplus python scripts/run_pipeline.py. No se requieren dependencias adicionales a las del proyecto. La actualización del HTML es manual. Para aplicar cambios en el Parquet o en plantilla.html, repetir el segundo comando y recargar el navegador.

El HTML del ZIP permite una vista previa sin conexión. El generador usa pandas y PyArrow para leer 20 columnas de analytical_dataset y 6 de behavioural_clean. Solo exporta agregados. No incluir datos crudos, identificadores ni Parquet en Git. La comparación con el EDA usa dos filas de referencia del notebook 03 en dev ce1c3e3. Si hay diferencias, revisar antes de entregar. La plantilla presupone los dos tipos de producto documentados.

## Cómo usarlo

1. Resumen. Pulsar una tarjeta para cambiar las columnas. Elegir un producto desde el anillo o las columnas. Pulsarlo de nuevo para volver a la cartera. La cuadrícula representa la cobertura, redondeada al punto porcentual más cercano.
2. Comparar. Elegir dos segmentos. El primer valor menos el segundo da la diferencia antes del redondeo. La flecha intercambia el orden. Alternar entre recuentos y porcentajes. El CSV contiene ambas unidades. La cartera incluye a los productos. Los controles de esta vista son independientes.
3. Perfil. Seleccionar una barra para comparar el mismo tramo de edad o ingreso entre productos. El diccionario define TOTAL_INCOME como ingreso anual en euros. Conviene confirmar la periodicidad con FinPlus antes de usarla en decisiones de negocio. La mediana reduce la influencia de importes extremos.
4. Actividad. Seleccionar un tramo de utilización, alternar entre pagos y disposiciones o pulsar las barras para cambiar el producto. Las comparaciones conservan el contexto de ambos productos y del total.
5. Incumplimiento. Pulsar un tramo de importe para ver su diferencia con la tasa del segmento seleccionado. El botón de comparación abre las tasas generales por producto. Los cortes sirven para resumir los datos, sin función predictiva.
6. Modelo. Alternar entre validación y prueba. Pulsar los gráficos para ver la interpretación. Las métricas son globales y se leen desde dashboard/metricas_ml.json al regenerar el HTML. La exportación incluida se calculó ejecutando las celdas del notebook 02 de dev ce1c3e3 con scikit-learn 1.6.1.

El filtro de producto se comparte entre Resumen, Perfil, Actividad e Incumplimiento. La exportación PDF imprime las seis pestañas en ocho páginas con sus selecciones en A4 horizontal. Activar fondos y desactivar encabezados del navegador.

## Definiciones y límites

- Una fila por CLIENT_ID válido y único. Se comprueba antes de agregar. Clientes es el recuento de filas. Las tasas de NON_COMPLIANT_CONTRACT y DIGITAL_CLIENT dividen los códigos 1 entre los códigos 0 y 1. La cobertura divide HAS_BEHAVIOUR igual a 1 entre todos los clientes. Ver docs/kpis.md.
- En Perfil se usan las medianas de AGE_IN_YEARS, TOTAL_INCOME y AMOUNT_PRODUCT. Los tramos incluyen el extremo inferior y excluyen el superior. Los nulos forman un grupo separado. Las barras de distribución se escalan al tramo más numeroso.
- En Actividad solo entran clientes con historial. Se calcula la mediana entre clientes de BEH_AVG_BALANCE, BEH_AVG_UTILIZATION, BEH_NUM_RECORDS, BEH_TOTAL_PAYMENT y BEH_TOTAL_DRAWINGS, excluyendo nulos para cada mediana. El ETL calcula la utilización como media de saldo entre límite cuando este es positivo. Sin dato figura en la distribución sobre clientes con historial. Los acumulados cubren duraciones distintas. Un registro puede corresponder a un contrato y una fecha, por lo que su recuento no equivale a meses únicos.
- La falta de historial no demuestra inactividad. Los resultados son descriptivos. En grupos pequeños revisar los recuentos antes de interpretar una tasa. Las diferencias no demuestran causalidad y la validación aleatoria de ML no acredita rendimiento futuro.

## Filtros y solicitudes

Edad y propiedad de la vivienda filtran las cinco vistas descriptivas, incluido el comparador y su CSV. Restablecer devuelve la cartera completa. Se recalculan medianas directamente sobre las filas seleccionadas al generar el HTML. Los tramos de edad usan 35 y 50 años como cortes, con 35 incluido en el grupo central y 50 en el superior. HOME_OWNER toma 1 para propietarios y 0 para los demás clientes clasificados. Son cortes de exploración, sin uso en decisiones individuales. El modelo permanece global. Cada combinación disponible exige que estén representados ambos productos.

En Perfil → Productos y solicitudes, NUMBER_OF_PRODUCTS cuenta otros productos contratados en el pasado. Los nulos y recuentos no enteros o negativos se excluyen del indicador. Se conservan los ceros válidos. Para la distribución de solicitudes se comprueban NUM_PREVIOUS_LOAN_APP y los contadores NUM_STATUS_AUTHORIZED, NUM_STATUS_DENIED, NUM_STATUS_ANNULLED y NUM_STATUS_NOT_USED. Se exigen cinco enteros no negativos y que los cuatro estados sumen el total. La base del gráfico es la suma de solicitudes válidas, no el número de clientes. Se informa por separado de datos incompletos y de incoherencias, sin imputar ni modificar el Parquet. Estas exclusiones afectan solo al indicador correspondiente.

En la entrega inicial hay 747.851 solicitudes válidas de 154.203 clientes. Se omiten 8.770 clientes sin información y 4 con recuentos incoherentes para este cálculo. El recuento de otros productos tiene 141.073 clientes válidos. Los filtros y gráficos descriptivos se calculan sobre agregados del Parquet. Revisar los grupos pequeños al interpretar comparaciones.

## Evolución mensual y recomendaciones

En Actividad → Evolución mensual se selecciona el intervalo. El marcador sincroniza las tres gráficas. Las fechas solo afectan a esta vista. La edad y la propiedad de vivienda son atributos de la ficha actual. No se conoce su valor en cada mes histórico. El producto procede de CLIENTS y no identifica el tipo de cada tarjeta.

A partir de behavioural_clean se comprueba que cada contrato tenga una sola observación por mes y que exista una única fecha por mes en el archivo. Primero se suman saldo, pagos y disposiciones de los contratos de cada cliente por mes y después se promedian entre los clientes observados. El resultado representa la media de los totales por cliente. Se pondera igual a cada cliente, independientemente de sus contratos. Los saldos son fotografías mensuales y no se acumulan entre meses.

Se conserva el calendario desde diciembre de 2013 hasta diciembre de 2021. Abril de 2017 carece de datos. Se muestran los recuentos, pero se ocultan las medias de grupos con menos de diez observaciones de clientes por precaución ante grupos pequeños. Este corte es una decisión de visualización. Los comentarios comparan el primer y último mes con media visible. La población cambia y los resultados no miden la evolución de una cohorte fija.

Las recomendaciones son reglas descriptivas ligadas a los indicadores visibles. Orientan la revisión de cobertura, composición, importes y costes de error. No son predicciones ni decisiones de concesión.

## Actualización del modelo

El ZIP ya incluye la exportación de las métricas. Para conectar el notebook del equipo, guardarlo y cerrarlo en Jupyter. Desde la raíz ejecutar una sola vez el siguiente comando.

```bash
docker compose exec finplus python dashboard/conectar_ml.py
```

El comando añade una celda al final de notebooks/02_machine_learning.ipynb. Mantiene el código y resultados anteriores y no duplica la celda si se repite. Se basa en las variables del notebook de dev ce1c3e3. Si cambian sus nombres o la evaluación, revisar la celda. La celda calcula los cuatro recuentos de la matriz y exporta el JSON de forma atómica.

Después de cambiar datos o modelo, ejecutar todas las celdas desde JupyterLab o utilizar estos comandos desde la raíz. El primero ejecuta el notebook sin reemplazarlo y escribe una copia temporal dentro de Docker. El segundo reconstruye el HTML.

```bash
docker compose exec finplus jupyter nbconvert --to notebook --execute notebooks/02_machine_learning.ipynb --output-dir=/tmp --output=finplus_ml.ipynb --ExecutePreprocessor.timeout=900
docker compose exec finplus python dashboard/generar.py
```

Recargar el HTML en el navegador. El generador comprueba el total de clientes y positivos y la coherencia de las matrices. Estos controles no detectan todos los cambios posibles con los mismos recuentos. Reejecutar siempre el notebook tras cambios en el ETL, las variables o el entrenamiento.
