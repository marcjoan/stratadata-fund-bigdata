# FinPlus Analytics Challenge

Proyecto de Fundamentos de Big Data orientado al análisis de la cartera de clientes de FinPlus. La solución integra control de calidad, procesamiento distribuido con PySpark, análisis exploratorio, un experimento de Machine Learning y un dashboard ejecutivo reproducible con Docker.

## Estado del proyecto

La versión integrada se encuentra en la rama **dev**. El entorno Docker, el ETL, los tres notebooks y el dashboard se han ejecutado de extremo a extremo con los datos proporcionados. La validación actual incluye 28 pruebas: 12 del núcleo y 16 del dashboard.

Resultados principales:

- 162.977 clientes procesados.
- 1.724.854 registros mensuales de comportamiento.
- 46.046 clientes con historial de comportamiento.
- Dataset analítico final de 162.977 filas y 62 columnas.
- Tasa de incumplimiento observada del 8,12 %.
- Dashboard HTML con vistas de resumen, comparación, perfil, actividad, incumplimiento y modelo.

## Requisitos

- Docker Desktop con Docker Compose.
- Git.
- Los tres archivos de datos facilitados por la asignatura.

No es necesario instalar Java, Python, PySpark ni Jupyter en el sistema. Todo se ejecuta dentro del contenedor.

## Datos de entrada

Los datos no se publican en Git. Después de clonar el repositorio, deben copiarse respetando exactamente estos nombres:

~~~text
data/raw/CLIENTS.csv
data/raw/BEHAVIOURAL.csv
data/raw/Data_Dictionary.xlsx
~~~

Las carpetas **data/raw/** y **data/processed/** están excluidas del control de versiones para evitar publicar información original o resultados generados.

## Inicio rápido

### 1. Clonar el repositorio

~~~bash
git clone https://github.com/marcjoan/stratadata-fund-bigdata.git
cd stratadata-fund-bigdata
~~~

Durante el desarrollo, la versión integrada puede obtenerse con:

~~~bash
git switch dev
~~~

### 2. Añadir los datos

Copiar los tres archivos indicados en **data/raw/**.

### 3. Construir el entorno

~~~bash
docker compose build
~~~

### 4. Comprobar Python, Java y Spark

~~~bash
docker compose run --rm finplus python scripts/check_environment.py
~~~

El resultado esperado termina con el mensaje **Entorno FinPlus verificado correctamente**.

### 5. Ejecutar todas las pruebas

~~~bash
docker compose run --rm finplus python -m pytest tests dashboard/test_dashboard.py -q
~~~

La validación completa debe finalizar con 28 pruebas superadas.

## Ejecución completa

Los pasos deben realizarse en el orden indicado porque los notebooks de Machine Learning y el dashboard utilizan los Parquet generados por el ETL.

| Paso | Comando o acción | Resultado |
| --- | --- | --- |
| 1. Calidad | docker compose run --rm finplus python scripts/run_data_quality.py | Resumen de estructura, nulos, claves, cobertura, fechas y rangos |
| 2. ETL | docker compose run --rm finplus python scripts/run_pipeline.py | Cuatro datasets Parquet en data/processed/ |
| 3. JupyterLab | docker compose up -d | Servicio disponible en http://localhost:8888 |
| 4. EDA y KPIs | Ejecutar notebooks/03_eda_kpis.ipynb | Indicadores descriptivos de cartera |
| 5. Machine Learning | Ejecutar notebooks/02_machine_learning.ipynb | Comparación de modelos y métricas de prueba |
| 6. Dashboard | docker compose run --rm finplus python dashboard/generar.py | Archivo dashboard/FinPlus.html |

El notebook **01_data_quality_eda.ipynb** conserva el análisis reproducible de calidad. Los tres notebooks deben abrirse desde JupyterLab y ejecutarse con el kernel del contenedor.

Para abrir JupyterLab:

1. Ejecutar **docker compose up -d**.
2. Abrir http://localhost:8888.
3. Entrar en la carpeta **notebooks/**.
4. Abrir el notebook deseado.
5. Seleccionar **Run All Cells**.

Para detener el entorno:

~~~bash
docker compose down
~~~

## Salidas del ETL

| Dataset | Granularidad | Filas |
| --- | --- | ---: |
| clients_clean | Una fila por cliente | 162.977 |
| behavioural_clean | Una fila por contrato y fecha | 1.724.854 |
| behaviour_by_client | Una fila por cliente con historial | 46.046 |
| analytical_dataset | Una fila por cliente | 162.977 |

El dataset analítico conserva a los clientes sin historial mediante una unión izquierda y añade la variable **HAS_BEHAVIOUR** para distinguir la disponibilidad de información.

## Dashboard interactivo

El dashboard es una aplicación HTML interactiva y autocontenida. No utiliza Streamlit ni necesita mantener Docker ejecutándose después de generar el archivo. Los filtros, pestañas, gráficos y comparaciones funcionan mediante JavaScript dentro del navegador.

### Opción rápida: abrir el dashboard ya generado

El repositorio incluye el archivo **dashboard/FinPlus.html**. Desde la raíz del proyecto puede abrirse directamente:

**macOS:**

~~~bash
open dashboard/FinPlus.html
~~~

**Windows:**

~~~powershell
start dashboard/FinPlus.html
~~~

**Linux:**

~~~bash
xdg-open dashboard/FinPlus.html
~~~

También se puede abrir desde el explorador de archivos entrando en **dashboard/** y haciendo doble clic en **FinPlus.html**.

### Opción recomendada: abrirlo mediante un servidor local

Si el navegador bloquea alguna función al abrir el archivo directamente, iniciar un servidor web local desde la raíz del repositorio:

~~~bash
python3 -m http.server 8765 --directory dashboard
~~~

Mientras esa terminal permanezca abierta, acceder desde el navegador a:

**http://localhost:8765/FinPlus.html**

Para detener el servidor, volver a la terminal y pulsar **Ctrl + C**.

### Regenerar el dashboard con los datos procesados

Cuando cambien los datos, el ETL, las métricas del modelo o la plantilla HTML, es necesario generar de nuevo el archivo:

~~~bash
docker compose run --rm finplus python dashboard/generar.py
~~~

Al finalizar debe aparecer la ruta **/workspace/dashboard/FinPlus.html** y el mensaje **Comparación con EDA por producto: coincide**. Después hay que recargar la página del navegador.

Si todavía no existen los Parquet de **data/processed/**, ejecutar primero el pipeline:

~~~bash
docker compose run --rm finplus python scripts/run_pipeline.py
docker compose run --rm finplus python dashboard/generar.py
~~~

El dashboard exporta únicamente resultados agregados: no incorpora identificadores, datos crudos ni los archivos Parquet. El generador también comprueba que los totales principales coinciden con el EDA antes de guardar el HTML.

### Controles disponibles

- **Resumen:** visión general de clientes, productos, incumplimiento y cobertura del historial.
- **Comparar:** comparación de productos o segmentos en porcentajes y recuentos.
- **Perfil:** análisis por edad, ingresos, vivienda, productos y solicitudes.
- **Actividad:** evolución temporal, saldos, pagos, disposiciones y utilización.
- **Incumplimiento:** tasas descriptivas por producto y tramos de importe.
- **Modelo:** métricas de validación y prueba del experimento de Machine Learning.
- **Filtros globales:** edad, vivienda y producto.
- **Exportar PDF:** prepara las vistas del dashboard para impresión desde el navegador.

Para una explicación detallada de cada vista, consultar [Funcionamiento del dashboard](dashboard/README.md).

## Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| data/raw/ | Archivos originales no versionados |
| data/processed/ | Resultados Parquet generados por el ETL |
| src/ | Ingesta, esquemas, calidad, transformaciones y pipeline PySpark |
| scripts/ | Comprobación del entorno y puntos de entrada del proceso |
| notebooks/ | Calidad, Machine Learning y EDA/KPIs |
| tests/ | Pruebas del entorno, calidad y transformaciones |
| dashboard/ | Generador, plantilla, pruebas y exportación HTML |
| docs/ | Arquitectura, negocio, KPIs, metodología y limitaciones |

## Documentación

- [Arquitectura y ETL](docs/architecture.md)
- [Planteamiento de negocio](docs/business.md)
- [KPIs](docs/kpis.md)
- [Metodología de Machine Learning](docs/ml_methodology.md)
- [Limitaciones](docs/limitations.md)
- [Informe de calidad de datos](docs/reports/data_quality_report.md)
- [Funcionamiento del dashboard](dashboard/README.md)

## Alcance e interpretación

Los resultados son descriptivos y experimentales. La etiqueta representa incumplimiento observado, pero los datos no incluyen una fecha fiable de decisión ni de incumplimiento. Por ello, el modelo no debe interpretarse como una herramienta lista para aprobar o rechazar operaciones. Las diferencias entre segmentos tampoco demuestran causalidad.

## Uso de inteligencia artificial

La documentación del proyecto se ha preparado y revisado con ayuda del modelo **GPT-5.6 Sol**, utilizando un nivel de razonamiento medio. El equipo ha supervisado el contenido, contrastado las cifras con las ejecuciones del proyecto y conserva la responsabilidad sobre la versión final.

## Flujo de trabajo Git

- **main**: versión estable para entrega.
- **dev**: integración y validación del equipo.
- **feat/**: desarrollo de funcionalidades.
- **docs/**: documentación y memoria final.

Las ramas se integran primero en **dev** mediante pull request. Después de validar código, notebooks, dashboard y documentación, **dev** se fusiona en **main**.
