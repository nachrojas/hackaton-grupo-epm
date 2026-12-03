# ICE Meta · del medidor inteligente a un plan por hogar y una central virtual ante El Niño

> *«Cada hogar ya tiene una meta. El ICE le da el plan; a EPM, una central virtual.»*

Solución para el **Hackatón Innóvate · Grupo EPM 2026** (*Analítica del Comportamiento Energético del Cliente*).

## 1. Qué es ICE Meta

ICE Meta convierte lo que EPM ya mide —el **consumo horario** de los medidores inteligentes (AMI) y las **facturas**— en cuatro salidas por hogar:

- un **Índice de Comportamiento Energético (ICE)** de 0 a 100;
- un **semáforo** frente a su **meta CREG** (Res. 101 120 de 2026) y a su riesgo de pago;
- un **plan de hasta 3 productos** del portafolio EPM, cuantificado en **kWh/mes, COP/mes y W a las 8 p. m.**;
- su aporte a una **central virtual de hogares** («Pico Cero EPM») que EPM puede ofertar en la bolsa como agregador de demanda (Res. CREG 101 111 de 2026).

**Cómo:** segmentación no supervisada de días-hogar, descomposición física de usos (NILM), consumo de referencia horario, réplica de la meta CREG y un modelo supervisado de mora.
**Para qué:** GWh que protegen los embalses, MW evitados en la punta y clientes en riesgo por alza tarifaria, con rango y escalables a la base de EPM.

## 2. Resultados clave · por cada 100.000 hogares

> ⏳ **Pendiente de los datos reales** (`artifacts/real/kpis_nino.json`, escenario base). Los valores se completan cuando el pipeline publique los artefactos reales validados.

| Indicador (ventana El Niño dic 2026 – abr 2027) | Bajo | **Base** | Alto |
|---|---|---|---|
| Energía ahorrada (GWh) | ⏳ | ⏳ | ⏳ |
| Reducción estructural en punta (MW a las 20:00) | ⏳ | ⏳ | ⏳ |
| Potencia por evento de la central virtual (MW) | ⏳ | ⏳ | ⏳ |
| Clientes en riesgo con alza del 20 % (n y %) | ⏳ | ⏳ | ⏳ |

Los resultados por 100.000 hogares y para el universo EPM escalan linealmente la muestra de 22 hogares: son escenarios ilustrativos, no predicciones de toda la población.

## 3. Video

▶️ **[Ver el pitch de ICE Meta en YouTube (≤ 3 min)](https://youtu.be/qG-fAABJ9Bs)**

La demostración del dashboard en el video usa datos sintéticos (`artifacts/mock/`), con el mismo esquema que los datos de EPM.

## 4. Cómo reproducir

> Los datos de EPM **no se publican** en este repositorio (ver §7). Para reproducir, copia los archivos del reto en `data/`.

```bash
# 1. Entorno (Python 3.11 o 3.12)
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .

# 2. Datos: copia los 5 CSV del reto y portafolio.csv en data/

# 3. Pipeline completo → artifacts/real/ (validado con el contrato)
python -m icemeta.run_all

# 4. Dashboard
streamlit run dashboard/app.py

# 5. Entrega (Excel de resultados y FICHAS.md)
python -m entrega.build_entrega

# Pruebas y validaciones
pytest
python -m contract.validate validar artifacts/real --publicacion
python -m contract.validate auditar-repo
```

Sin los datos reales, el dashboard funciona con datos **sintéticos** (`artifacts/mock/`, generados con `python -m contract.mock --seed 42 --out artifacts/mock`) y muestra la franja «DATOS SINTÉTICOS».

## 5. Arquitectura

```mermaid
flowchart LR
  subgraph LOCAL["Solo local · nunca en Git"]
    RAW[("data/ · 5 CSV + portafolio.csv")]
  end
  subgraph PIPE["src/icemeta · pipeline"]
    ETL["etl + ciclos"] --> NILM["nilm"]
    ETL --> PERF["perfiles · k-means día-hogar"]
    ETL --> LB["linea_base"]
    ETL --> META["meta_creg"]
    ETL --> MORA["mora · logística L2"]
    NILM --> ICE["ice"]
    PERF --> ICE
    META --> ICE
    MORA --> ICE
    NILM --> REC["recomendador"]
    LB --> REC
    ICE --> REC
    REC --> KPI["kpis"]
    KPI --> EXP["export"]
  end
  subgraph CON["contract · contrato de datos v1.0.0"]
    SCH["schemas + parámetros"]
    REG["reglas"]
    VAL{"validate"}
  end
  RAW --> ETL
  REG --> ICE
  REG --> KPI
  SCH --> EXP
  EXP --> VAL
  VAL -->|"publicación OK"| AR[("artifacts/real")]
  AR --> DASH["dashboard · Streamlit + Plotly"]
  AR --> ENT["entrega · Excel + FICHAS.md"]
```

- **Contrato de datos** (`contract/`): esquemas Pydantic de los 6 archivos de `artifacts/<modo>/`, parámetros y **una sola implementación de cada regla** (semáforo, ΔF, riesgo, ICE total, MW por evento y KPIs), usada por el pipeline, el validador, el dashboard y la entrega.
- **Dashboard** (`dashboard/`): solo lee los 6 artefactos; nunca recalcula el pipeline ni toca `data/`.

## 6. Mapa de entregables

| Entregable oficial | Dónde está |
|---|---|
| 1 · Pitch en YouTube | §3 de este README |
| 2 · Tabla del ICE | `artifacts/real/ice_tabla.csv` · Vista 2 del dashboard · hoja `Tabla_ICE` del Excel |
| 3 · Ficha por cliente | `artifacts/real/hogares.json` · Vista 3 del dashboard · hoja `Fichas` · `entrega/FICHAS.md` |
| 4 · Aporte ante El Niño | `artifacts/real/kpis_nino.json` · Vista 1 del dashboard · hoja `KPIs_El_Nino` |
| 5 · Notebook reproducible | `notebooks/ICE_Meta_pipeline.ipynb` · `src/icemeta/` |
| 6 · Dashboard | `dashboard/` (`streamlit run dashboard/app.py`) |
| Resultados en Excel | `entrega/ICE_Meta_resultados.xlsx` |

## 7. Datos y confidencialidad

- Los datos del reto (`data/`: consumos, facturas, días de mora, fechas de pago, cuentas y `portafolio.csv`) **no se publican** y están excluidos en `.gitignore`.
- Solo se publican **resultados agregados por hogar** (ICE, perfil promedio de 24 h por uso y recomendaciones), sin series temporales ni facturas.
- `python -m contract.validate validar artifacts/real --publicacion` bloquea la publicación si aparecen ejes de fechas por hogar o archivos de más, y `python -m contract.validate auditar-repo` verifica que ningún dato crudo haya entrado al historial de Git.

## 8. Uso de IA y licencias

- **Claude Code** (Anthropic) se usó como asistente de programación. El equipo revisó, probó y puede defender técnicamente cada fórmula, peso y métrica.
- Librerías y componentes de terceros (licencias verificadas con `pip show`):

| Librería | Licencia |
|---|---|
| pandas · numpy · scipy · scikit-learn · python-dotenv | BSD-3-Clause |
| streamlit · pyarrow | Apache-2.0 |
| pydantic · plotly · openpyxl · holidays · pytest | MIT |
| matplotlib | Licencia Matplotlib (basada en PSF) |
| Íconos Lucide (incrustados como SVG en el dashboard) | ISC |

## 9. Fuentes

Solo fuentes primarias oficiales y artículos académicos (la lista completa está en `docs/02_IDEACION_Y_PITCH.md`, §9):

- CREG. Resolución 101 120 de 2026 (meta por hogar). https://gestornormativo.creg.gov.co/gestor/entorno/docs/originales/Resoluci%C3%B3n_CREG_101_120_2026/
- CREG. Circular 348 de 2026. https://gestornormativo.creg.gov.co/gestor/entorno/docs/circular_creg_0348_2026.htm
- CREG. Resolución 101 111 de 2026 (participación activa de la demanda). https://gestornormativo.creg.gov.co/gestor/entorno/docs/originales/Resoluci%C3%B3n_CREG_101_111_2026/
- UPME (2026). Análisis del SIN frente al fenómeno de El Niño – PAI PROURE. https://docs.upme.gov.co/DemandayEficiencia/Documents/PROURE/Analisis_SIN_Fenomeno_del_Nino_PAI_PROURE_v1F.pdf
- NOAA CPC. ENSO Alert System Status. https://www.coralreefwatch.noaa.gov/satellite/analyses_guidance/enso_current_conditions.php
- Costa, F. y Gerard, F. (2018). *Hysteresis and the Welfare Effect of Corrective Policies.* NBER WP 24608.
- Allcott, H. (2011). *Social norms and energy conservation.* Journal of Public Economics 95(9–10).
- Ito, K., Ida, T. y Tanaka, M. (2018). *Moral suasion and economic incentives.* AEJ: Economic Policy 10(1).
- Jack, K. y Smith, G. (2020). *Charging Ahead: Prepaid Metering, Electricity Use, and Utility Revenue.* AEJ: Applied Economics 12(2).
- Kwac, J., Flora, J. y Rajagopal, R. (2014). *Household Energy Consumption Segmentation Using Hourly Data.* IEEE Transactions on Smart Grid 5(1).

## 10. Equipo

| Integrante | Rol |
|---|---|
| Ignacio | Pipeline de datos y modelos (`src/icemeta/`, notebook) |
| Henry | Contrato de datos, dashboard y entrega (`contract/`, `dashboard/`, `entrega/`) |
