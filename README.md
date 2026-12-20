# FinPlus Analytics Challenge

Proyecto de Fundamentos de Big Data para analizar la cartera de clientes de
FinPlus mediante PySpark, análisis exploratorio, Machine Learning y un
dashboard ejecutivo.

## Requisitos

- Docker Desktop con Docker Compose.
- Git.
- Los archivos facilitados por la asignatura. No se incluyen en el repositorio.

No es necesario instalar Java, Python ni PySpark en el ordenador: se ejecutan
dentro del contenedor.

## Puesta en marcha

1. Clonar el repositorio y entrar en la carpeta:

   ```bash
   git clone https://github.com/marcjoan/stratadata-fund-bigdata.git
   cd stratadata-fund-bigdata
   ```

2. Copiar los datos de la asignatura en `data/raw/` (ver [Datos](#datos)).

3. Construir la imagen:

   ```bash
   docker compose build
   ```

4. Comprobar Python, Java y PySpark:

   ```bash
   docker compose run --rm finplus python scripts/check_environment.py
   ```

5. Ejecutar las pruebas:

   ```bash
   docker compose run --rm finplus pytest
   ```

Para detener el entorno:

```bash
docker compose down
```

## Ejecución completa (en este orden)

| Paso | Comando | Resultado |
| --- | --- | --- |
| 1. Calidad de datos | `docker compose run --rm finplus python scripts/run_data_quality.py` | Informe por terminal. Resumen en `docs/reports/data_quality_report.md` |
| 2. ETL | `docker compose run --rm finplus python scripts/run_pipeline.py` | Parquet en `data/processed/` (≈30 s) |
| 3. EDA y KPIs | `docker compose up` y abrir `notebooks/03_eda_kpis.ipynb` en [http://localhost:8888](http://localhost:8888) | Indicadores de `docs/kpis.md` |
| 4. Machine Learning | Ejecutar todas las celdas de `notebooks/02_machine_learning.ipynb` | Métricas de `docs/ml_methodology.md` |
| 5. Dashboard | `docker compose exec finplus python dashboard/generar.py` | `dashboard/FinPlus.html` (ver `dashboard/README.md`) |

El paso 2 debe ejecutarse antes que los notebooks 02 y el dashboard, porque
leen `data/processed/analytical_dataset`. Los notebooks deben ejecutarse con el
kernel del contenedor (JupyterLab en el puerto 8888), no con el Python local.

## Datos

Los archivos de la asignatura deben colocarse localmente en `data/raw/`:

```text
data/raw/CLIENTS.csv
data/raw/BEHAVIOURAL.csv
data/raw/Data_Dictionary.xlsx
```

El ETL genera en `data/processed/`:

| Dataset | Granularidad | Filas |
| --- | --- | ---: |
| `clients_clean` | 1 fila por cliente | 162.977 |
| `behavioural_clean` | 1 fila por contrato y mes | 1.724.854 |
| `behaviour_by_client` | 1 fila por cliente con tarjeta | 46.046 |
| `analytical_dataset` | 1 fila por cliente | 162.977 |

`data/raw/` y `data/processed/` están excluidas de Git para no publicar datos
ni archivos generados.

## Estructura

| Ruta | Uso |
| --- | --- |
| `data/raw/` | Datos originales, sin modificar |
| `data/processed/` | Datos limpios y datasets analíticos (Parquet) |
| `src/` | Código reutilizable de PySpark: ingesta, esquemas, calidad, transformación y pipeline |
| `scripts/` | Puntos de entrada: comprobación del entorno, calidad y ETL |
| `notebooks/` | Calidad (01), Machine Learning (02) y EDA/KPIs (03) |
| `tests/` | Pruebas automáticas con pytest |
| `dashboard/` | Generador y exportación HTML del dashboard |
| `docs/` | Negocio, arquitectura, KPIs, metodología de ML, limitaciones e informes |

## Documentación

- [Arquitectura y ETL](docs/architecture.md)
- [Planteamiento de negocio](docs/business.md)
- [KPIs](docs/kpis.md)
- [Metodología de Machine Learning](docs/ml_methodology.md)
- [Limitaciones](docs/limitations.md)
- [Informe de calidad de datos](docs/reports/data_quality_report.md)

## Flujo de trabajo

- `main`: versión estable.
- `dev`: integración del equipo.
- `feat/*`: desarrollo de cada bloque.
- `docs/*`: memoria y documentación final.

Las ramas de trabajo se integran primero en `dev` mediante pull request.
`main` se actualiza cuando la versión integrada ha sido probada.
