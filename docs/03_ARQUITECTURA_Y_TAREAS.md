# 03 · Arquitectura y Tareas — ICE Meta

> **Estado:** aprobado el 1 dic 2026 · **Contrato de datos:** v1.0.0 · **Decisiones:** 1A · 2A · 3B
> **Cierre:** jueves 3 dic, 10:00 COT (12:00 hora Chile). Todas las horas se escriben *Chile / COT* (COT = Chile − 2 h).
> Especificación ejecutable para el agente de código (`CLAUDE.md`). Traduce `docs/01` (reglas y rúbrica) y `docs/02` (ICE Meta) a archivos, fórmulas y tareas.

---

## 0. Cómo usar este documento
- **Precedencia:** `docs/01` manda en las reglas del reto. Este documento manda en la implementación (rutas, esquemas, fórmulas, nombres). `docs/02` es la narrativa y ya está sincronizado con el parche del 1 dic.
- **Alcance cerrado:** el agente no agrega dependencias, archivos, columnas ni funciones que no estén aquí. Si algo falta o se contradice, se detiene y pregunta.
- **Datos EPM:** prohibido leer, imprimir o pegar contenido de `data/` o `artifacts/interim/` (§4.5).
- **Orden:** el checklist (§11) es secuencial. Las primeras tareas levantan la demo de punta a punta con mocks, y cada tarea cita su sección.

---

## 1. Decisiones cerradas

| # | Tema | Decisión |
|---|---|---|
| D1 | Dashboard | Streamlit + Plotly. Importa `contract` (esquemas y reglas); nunca importa `icemeta` ni lee `data/` |
| D2 | Publicación | `artifacts/real/` se versiona solo si pasa `contract.validate --publicacion`. `data/` y `artifacts/interim/` nunca (`.gitignore` + `.claude/settings.json`) |
| D3 | Cliente en riesgo | `P(mora) ≥ p_amarillo` y `ΔF ≥ τ`, con `τ = 0,25` editable; `p_amarillo` y `p_rojo` recalibrados (§7.7) |
| D4 | Etiqueta de mora | `base` (docs/02) activa; `severidad` como sensibilidad hasta que el foro confirme |
| D5 | Piso de subsistencia | **130,0 kWh-mes**, verificado en las facturas (> 1.000 msnm) |
| D6 | `concepts` | Cada ítem viene triplicado (fan-out de la exportación SQL): deduplicar antes de sumar |
| D7 | Serie horaria | 0 % de huecos internos y 0 duplicados por hogar: prohibido interpolar |
| D8 | Productos | Código oficial de `portafolio.csv` en `codigo`; marca propia en `nombre_display` (§6.1) |
| D9 | Escala principal | `por_100k`, junto a `muestra_22` y `universo_epm` |
| D10 | Recargo CREG | `exceso_kWh × tarifa_ref × 1,30` (lectura literal de docs/02). La Circular 348 no define si el 1,30 reemplaza el cobro ordinario o se suma → parámetro `factor_recargo` + pregunta al foro |
| D11 | Sistema operativo | Windows, macOS y Linux: sin Makefile; todo con `python -m` |
| D12 | Git | Ignacio: `src/icemeta/`, `notebooks/`, `reports/`, `artifacts/real/`. Henry: `contract/`, `dashboard/`, `entrega/`, `artifacts/mock/`. PRs a `dev`; Conventional Commits en español, sin coautoría de IA |

---

## 2. Arquitectura

```mermaid
flowchart LR
  subgraph LOCAL["Solo en el equipo de Ignacio · nunca en Git"]
    RAW[("data/ · 5 CSV + portafolio.csv")]
    INT[("artifacts/interim · parquet")]
  end
  subgraph PIPE["src/icemeta · Ignacio"]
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
  subgraph CON["contract · Henry"]
    SCH["schemas + parametros"]
    REG["reglas"]
    MOCK["mock"]
    VAL{"validate"}
  end
  subgraph APP["dashboard · Henry"]
    DASH["Streamlit + Plotly"]
  end
  NB["notebooks · ICE_Meta_pipeline.ipynb"] -.-> ETL
  RAW --> ETL
  ETL -.-> INT
  REG --> ICE
  REG --> KPI
  REG --> MORA
  REG --> DASH
  SCH --> EXP
  EXP --> VAL
  VAL -->|"publicación OK"| AR[("artifacts/real")]
  MOCK --> AM[("artifacts/mock")]
  AM --> DASH
  AR --> DASH
  AR --> ENT["entrega · XLSX + FICHAS.md"]
```

- **Flujo real:** `data/` (local) → pipeline → `artifacts/real/` validado → dashboard y entrega.
- **Flujo de desarrollo:** `contract.mock` → `artifacts/mock/` → dashboard. Henry construye todo con mocks desde la Fase 0.
- **Regla de oro:** el dashboard solo lee los 6 archivos de `artifacts/<modo>/` (< 1 MB en total) y aplica `contract.reglas`. Nunca recalcula el pipeline ni toca `data/`.
- **Una sola implementación de cada regla:** semáforo, ΔF, riesgo, ICE total, MW por evento y KPIs viven en `contract/reglas.py`, y los usan el pipeline, los mocks, el validador y el dashboard.

---

## 3. Repositorio y propiedad

```text
hackaton-grupo-epm/
├── .claude/settings.json          [Ignacio · T0.1] deny de lectura (§4.4)
├── .streamlit/config.toml         [Henry] tema del dashboard (§8.7)
├── .env.example                   [Ignacio · T0.1] (§4.2)
├── .gitignore                     [Ignacio · T0.1] (§4.3)
├── CLAUDE.md                      [Ignacio · T0.1] + «Regla de datos EPM» (§4.5)
├── README.md                      [Henry] (§9.2)
├── pyproject.toml                 [Ignacio · T0.1] (§4.1)
├── requirements.txt               [Ignacio · T0.1] runtime completo (§4.1)
├── requirements-dev.txt           [Ignacio · T0.1]
├── requirements.lock.txt          [Ignacio · T3.5] pip freeze
├── docs/
│   ├── 01_HACKATON_EPM_CONTEXTO.md
│   ├── 02_IDEACION_Y_PITCH.md
│   ├── 03_ARQUITECTURA_Y_TAREAS.md
│   └── 04_DESCRIPCION_FORMULARIO.md   [Ignacio · T3.4]
├── data/                          .gitignore · crudo EPM, solo en el equipo de Ignacio
├── contract/                      [Henry · Fase 0] cambios solo por PR aprobado por ambos
│   ├── __init__.py
│   ├── parametros.py              valores por defecto (§6.2.1) y tabla nombre_display (§6.1)
│   ├── schemas.py                 modelos Pydantic v2 (§6.2–6.7)
│   ├── reglas.py                  funciones compartidas (§6.8)
│   ├── mock.py                    generador sintético (§6.10)
│   └── validate.py                validador y auditoría del repo (§6.9)
├── src/icemeta/                   [Ignacio]
│   ├── __init__.py
│   ├── config.py                  rutas, semilla y .env
│   ├── etl.py                     §7.1
│   ├── ciclos.py                  §7.2
│   ├── nilm.py                    §7.3
│   ├── perfiles.py                §7.4
│   ├── linea_base.py              §7.5
│   ├── meta_creg.py               §7.6
│   ├── mora.py                    §7.7
│   ├── ice.py                     §7.8
│   ├── recomendador.py            §7.9
│   ├── kpis.py                    §7.10
│   ├── export.py                  §7.11
│   └── run_all.py                 orquestador (§7.0)
├── notebooks/ICE_Meta_pipeline.ipynb   [Ignacio] §7.12
├── reports/figures/               [Ignacio] PNG del notebook
├── tests/
│   ├── test_reglas.py             [Henry]
│   ├── test_contract.py           [Henry]
│   ├── test_dashboard_smoke.py    [Henry]
│   └── test_pipeline.py           [Ignacio]
├── artifacts/
│   ├── mock/                      [Henry] versionado, solo lo escribe contract.mock
│   ├── real/                      [Ignacio] versionado, solo lo escribe icemeta.export
│   └── interim/                   .gitignore
├── dashboard/                     [Henry]
│   ├── __init__.py
│   ├── app.py                     entrada: streamlit run dashboard/app.py
│   ├── carga.py                   carga cacheada, modo y franjas (§8.1)
│   ├── estilo.py                  paleta y plantilla Plotly (§8.7)
│   └── vistas/
│       ├── __init__.py
│       ├── impacto.py             Vista 1 (§8.3)
│       ├── tabla_ice.py           Vista 2 (§8.4)
│       ├── ficha.py               Vista 3 (§8.5)
│       └── segmentos_rigor.py     Vista 4, recortable (§8.6)
└── entrega/                       [Henry]
    ├── __init__.py
    ├── build_entrega.py           python -m entrega.build_entrega (§9.1)
    ├── ICE_Meta_resultados.xlsx   generado
    └── FICHAS.md                  generado
```

| Archivo compartido | Dueño | Regla |
|---|---|---|
| `.gitignore`, `.env.example`, `.claude/settings.json`, `CLAUDE.md`, `pyproject.toml`, `requirements*.txt` | Ignacio (T0.1) | Cualquier cambio posterior: PR revisado por ambos |
| `docs/` | Ignacio | Excepciones: Henry agrega la Parte 2 de docs/02 (T3.1) y cada integrante marca solo sus propias casillas de §11 (regla 8 de `CLAUDE.md`) |
| `contract/` | Henry | PR aprobado por ambos; cambio aditivo → `contract_version` minor, cambio que rompe → major |
| `README.md`, `.streamlit/` | Henry | — |

---

## 4. Entorno y configuración

### 4.1 Dependencias, instalación y comandos
Python 3.11 o 3.12.

`requirements.txt` (runtime; Streamlit Community Cloud también lo usa):
```text
pandas>=2.2
numpy>=1.26
scipy>=1.13
scikit-learn>=1.5
pydantic>=2.7
pyarrow>=16.0
plotly>=5.22
streamlit>=1.39
matplotlib>=3.8
openpyxl>=3.1
python-dotenv>=1.0
holidays>=0.50
```

`requirements-dev.txt`:
```text
-r requirements.txt
jupyterlab>=4.2
ipykernel>=6.29
pytest>=8.2
```

`pyproject.toml` (completo):
```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "ice-meta"
version = "0.1.0"   # no se actualiza: los hitos se marcan con tags de Git
requires-python = ">=3.11"

[tool.setuptools]
package-dir = {"icemeta" = "src/icemeta", "contract" = "contract", "entrega" = "entrega"}
packages = ["icemeta", "contract", "entrega"]

[tool.pytest.ini_options]
pythonpath = [".", "src"]
testpaths = ["tests"]
```

Instalación (una vez por equipo):
```text
python -m venv .venv
.venv\Scripts\activate              # Windows · macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .
python -c "import icemeta, contract, entrega; print('ok')"
```

| Acción | Comando |
|---|---|
| Pipeline completo | `python -m icemeta.run_all` |
| Pipeline hasta una etapa | `python -m icemeta.run_all --hasta ciclos` |
| Export parcial | `python -m icemeta.run_all --parcial` |
| Generar mocks | `python -m contract.mock --seed 42 --out artifacts/mock` |
| Validar artefactos | `python -m contract.validate validar artifacts/real --publicacion` |
| Auditar el repositorio | `python -m contract.validate auditar-repo` |
| Dashboard | `streamlit run dashboard/app.py` |
| Entrega | `python -m entrega.build_entrega` |
| Tests | `pytest` |

### 4.2 `.env.example`
```dotenv
# Modo de datos del dashboard: auto | mock | real
ICE_DATA_MODE=auto
# Carpeta raíz de artefactos (contiene mock/, real/ e interim/)
ICE_ARTIFACTS_DIR=artifacts
# Carpeta de datos crudos EPM (solo pipeline, solo local)
ICE_DATA_DIR=data
# Semilla global: mocks, k-means y bootstrap
ICE_SEED=42
# Hogar precargado en la Ficha (vacío = regla de §8.1)
ICE_DEMO_HOGAR=
```
El archivo `.env` es opcional (los valores por defecto son los mismos) y nunca contiene secretos. Las rutas relativas (`ICE_ARTIFACTS_DIR`, `ICE_DATA_DIR`) y el propio `.env` se resuelven desde la raíz del repositorio mediante un helper `repo_root()` en `contract/parametros.py` (`Path(__file__).resolve().parents[1]`), nunca desde el directorio activo; así `icemeta`, `contract`, `dashboard` y `entrega` funcionan desde cualquier carpeta sin acoplarse a `icemeta`.

### 4.3 `.gitignore`
```gitignore
# Datos EPM y artefactos intermedios: prohibido publicarlos
data/
*.zip
*.parquet
*.csv
!artifacts/mock/ice_tabla.csv
!artifacts/real/ice_tabla.csv
artifacts/interim/

# Secretos, credenciales y configuraciones locales
.env
.env.*
!.env.example
*.pem
*.key
.claude/settings.local.json

# Entorno Python, SO e IDEs
.venv/
venv/
__pycache__/
*.py[cod]
*.egg-info/
.eggs/
build/
dist/
.ipynb_checkpoints/
.pytest_cache/
*.sqlite3
*.db
.DS_Store
Thumbs.db
~$*
.vscode/*
!.vscode/extensions.json
.idea/
```

### 4.4 `.claude/settings.json`
```json
{
  "permissions": {
    "deny": [
      "Read(/data/**)",
      "Read(/artifacts/interim/**)",
      "Read(/.env)",
      "Read(/.env.local)",
      "Read(/.env.*.local)",
      "Edit(/data/**)"
    ]
  }
}
```
- La `/` inicial ancla la regla en la raíz del proyecto. Bloquea las herramientas de archivo del agente y los comandos que reconoce (`cat`, `head`, `tail`).
- **No** bloquea a un script de Python que abre los CSV, y así debe ser, porque ese script es el pipeline. Por eso la regla de §4.5 es obligatoria.
- Se listan rutas explícitas ancladas en la raíz (`/.env`, `/.env.local`, `/.env.*.local`) en lugar de un comodín con negación: es más simple, no depende de la carpeta desde la que se abre Claude Code y deja `.env.example` libre para `T0.1` y `T3.3`.

### 4.5 Sección a agregar en `CLAUDE.md`
```markdown
## Regla de datos EPM (obligatoria)
1. Nunca leas, abras, muestres ni pegues contenido de `data/` ni de `artifacts/interim/`.
2. El esquema de los datos está en `docs/01` §6.D. Úsalo; no inspecciones filas para descubrirlo.
3. Un script que lee `data/` solo puede imprimir agregados: `shape`, `dtypes`, conteos de nulos, `describe()` numérico, métricas de validación y tablas por hogar ya agregadas (≤ 22 filas, sin fechas).
4. Prohibido imprimir `head()`, `tail()`, `sample()`, filas crudas, una factura o su lista `concepts`.
5. Si un error exige ver datos, descríbelo con agregados o pide al humano que lo revise en su equipo.
6. Nunca agregues a Git `data/`, `*.zip`, `*.parquet` ni CSV fuera de `artifacts/{mock,real}/ice_tabla.csv`.
7. Commits: Conventional Commits en español, sin trailers de coautoría de IA.
8. Marca solo tus casillas `[x]` de `docs/03_ARQUITECTURA_Y_TAREAS.md` §11, y únicamente después de ejecutar `git merge dev` justo antes de abrir tu PR hacia `dev`; nunca toques casillas del otro integrante. Si dos PR marcan casillas en líneas contiguas, Git igual marca conflicto: resuélvelo conservando ambas marcas.
```

---

## 5. Git y versionado

| Rama | Uso | Quién escribe |
|---|---|---|
| `main` | Solo hitos estables con tag; única excepción: en T0.3 se sincroniza `dev → main` sin tag para que el proyecto vea `docs/` | Ignacio (merge de release) |
| `dev` | Integración | PRs de ambos |
| `chore/andamiaje` | Solo T0.1 | Ignacio |
| `feat/pipeline-ice` | `src/icemeta/`, `notebooks/`, `reports/`, `artifacts/real/`, `tests/test_pipeline.py` | Ignacio |
| `feat/dashboard` | `contract/`, `dashboard/`, `entrega/`, `artifacts/mock/`, `.streamlit/`, `README.md`, sus tests | Henry |

- **Flujo:** rama propia → PR a `dev`. El otro integrante revisa en ≤ 30 min; si eso bloquea, el autor puede mergear.
- **Antes de cada PR:** `git merge dev` en la rama propia.
- **Release:** PR `dev → main` → `git tag -a vX.Y.Z -m "<resumen>"` → `git push --tags` (Ignacio).
- **Commits:** `tipo(alcance): descripción en español`.
  - Tipos: `feat`, `fix`, `test`, `docs`, `chore`, `refactor`.
  - Alcances: `contract`, `etl`, `ciclos`, `nilm`, `perfiles`, `linea-base`, `meta-creg`, `mora`, `ice`, `recomendador`, `kpis`, `export`, `notebook`, `dashboard`, `entrega`, `docs`.
  - Sin trailers de coautoría de IA.

| Tag | Contenido | Meta (Chile / COT) |
|---|---|---|
| `v0.2.0` | Contrato + mocks + dashboard navegable con mocks + ETL y ciclos validados | mar 1 dic 23:00 / 21:00 |
| `v0.3.0` | Pipeline completo, `artifacts/real` validado, dashboard en modo real | mié 2 dic 20:00 / 18:00 |
| `v1.0.0` | Notebook limpio, README, entrega, video, repositorio público | jue 3 dic 09:00 / 07:00 |
| `v1.0.x` | Solo arreglos posteriores (p. ej., link del deploy) | antes de jue 11:30 / 09:30 |

---

## 6. Contrato de datos v1.0.0

### 6.1 Convenciones
- `artifacts/<modo>/` contiene exactamente 6 archivos: `manifest.json`, `ice_tabla.csv`, `hogares.json`, `segmentos.json`, `kpis_nino.json` y `validacion.json`.
- **Formato:** UTF-8; JSON con indentación 2; CSV separado por `,` y con punto decimal.
- **Redondeo:** COP sin decimales; MW, MWh y GWh con 6; todo lo demás con 4. Se redondea antes de derivar: lo que `validate` recalcula con `contract.reglas` (umbrales recalibrados, semáforos, `en_riesgo_base`, `kpis.muestra_22` y sensibilidades) se calcula sobre los campos ya redondeados de `hogares.json` y `manifest`, y después se redondea. Así, un `p_mora` a menos de 5e-5 de un umbral no cambia de color entre el pipeline y `validate`. `por_100k` y `universo_epm` escalan `muestra_22` antes de su redondeo, para no perder precisión.
- **Unidad por sufijo:** `_kwh`, `_kwh_dia`, `_kwh_mes`, `_w`, `_kw`, `_mw`, `_mwh`, `_gwh`, `_cop`, `_cop_mes`, `_cop_kwh`, `_pct` (0–100), `_n` (conteo). Prefijo `p_` = probabilidad (0–1). `delta_f_*` = fracción de la factura.
- **Ids:** `id_service` `^H(0[1-9]|1[0-9]|2[0-2])$`; segmento `^S[1-9]$`; arquetipo `^A[1-9]$`.
- **Enumeraciones:**
  - `Color` = verde | amarillo | rojo · `ColorMeta` = Color | na
  - `Escala` = muestra_22 | por_100k | universo_epm · `Escenario` = bajo | base | alto
  - `Modo` = mock | parcial | real · `Fuente` = real | mock · `Etiqueta` = base | severidad
  - `Codigo` = EFICIENCIA | SOLAR | SOLAR_COMUNITARIA | SOLAR_BATERIAS | EPM_A_TU_PUERTA | PREPAGO
  - `Subproducto` = RECAMBIO_EFICIENTE | MANTENIMIENTO_REACTIVA | CENTRAL_VIRTUAL | null
  - `TipoImpacto` = estructural | evento

Combinaciones válidas. Es el único lugar donde se definen; se cargan en `contract/parametros.py`:

| `codigo` | `subproducto` | `nombre_display` | `tipo_impacto` |
|---|---|---|---|
| EFICIENCIA | null | EFICIENCIA · Diagnóstico Energético | estructural |
| EPM_A_TU_PUERTA | RECAMBIO_EFICIENTE | EPM_A_TU_PUERTA · Recambio Eficiente (Nevera A) | estructural |
| EPM_A_TU_PUERTA | MANTENIMIENTO_REACTIVA | EPM_A_TU_PUERTA · Corrección Reactiva | estructural |
| SOLAR_COMUNITARIA | CENTRAL_VIRTUAL | SOLAR_COMUNITARIA · Pico Cero EPM (Central Virtual) | evento |
| SOLAR | null | SOLAR · Paneles en Techo | estructural |
| SOLAR_BATERIAS | null | SOLAR_BATERIAS · Paneles + Baterías | estructural |
| PREPAGO | null | PREPAGO · Energía Prepago | estructural |

### 6.2 `manifest.json`

| Campo | Tipo | Regla |
|---|---|---|
| `contract_version` | str | `"1.0.0"` |
| `modo` | Modo | — |
| `generado_en` | datetime ISO 8601 con zona | — |
| `git_sha` | str \| null | `git rev-parse --short HEAD` si existe |
| `semilla` | int | `ICE_SEED` |
| `fecha_corte` | date | `2026-09-14` |
| `n_hogares` | int | 22 |
| `modulos` | dict[str, Fuente] | claves: etl, ciclos, nilm, perfiles, linea_base, meta_creg, mora, ice, recomendador, kpis |
| `parametros` | Parametros | §6.2.1 |
| `archivos` | list[{nombre, sha256, bytes, registros}] | los otros 5 archivos |
| `advertencias` | list[str] | se muestran en el panel «Supuestos» |

#### 6.2.1 Parámetros (valores por defecto en `contract/parametros.py`)

| Grupo | Clave | Valor | Nota |
|---|---|---|---|
| ice | `pesos` | cb 0,30 · pf 0,25 · mm 0,20 · sp 0,25 | docs/02 §4.1 |
| ice | `anclas` | `{b_ratio, e_punta_pct, f_flex_pct}`: [P10, P90] | Calculadas sobre los 22 hogares; **en producción se sustituyen por constantes poblacionales fijas de EPM** |
| ice | `pesos_robustez` | iguales 0,25 ×4 · energia 0,35/0,20/0,30/0,15 · pago 0,20/0,20/0,15/0,45 | orden cb/pf/mm/sp |
| umbrales | `r_verde` · `r_rojo` | 0,90 · 1,10 | — |
| umbrales | `p_amarillo_min` · `p_rojo_min` | 0,20 · 0,50 | pisos de docs/02 |
| umbrales | `p_amarillo` · `p_rojo` | recalibrados (§7.7) | mock: 0,30 · 0,55 |
| umbrales | `tau` | 0,25 | editable (D3) |
| escenarios | `alza_base` · grilla `alza_pct` | 0,20 · `k × 2,5` para k = 0…16 (0,0 a 40,0) | supuesto de simulación, no cifra oficial; la grilla se genera directo en `_pct` (un `arange` sobre fracciones deja valores como 7,500000000000001 que no coinciden con el slider) |
| escenarios | `adopcion` | bajo 0,05 · base 0,10 · alto 0,20 | también es la participación en la central virtual |
| escenarios | `respuesta_vpp` | bajo 0,10 · base 0,15 · alto 0,20 | — |
| efectos | `EFICIENCIA` | 0,02 · 0,03 · 0,045 del consumo total | — |
| efectos | `RECAMBIO_EFICIENTE` | 0,40 · 0,45 · 0,50 del consumo permanente | tope: exceso frente al segmento |
| efectos | `PREPAGO` | 0,07 · 0,10 · 0,14 del consumo total | — |
| efectos | `MANTENIMIENTO_REACTIVA` | 1,0 de la penalización facturada | — |
| solar | `kwh_por_kwp_dia` · `kwp_max` · `bateria_kwh_util` | 4,0 · 3,0 · 5,0 | `kwh_por_kwp_dia` es un supuesto a verificar (T2.9) |
| creg | `piso_subsistencia_kwh_mes` | 130,0 | verificado en los datos; piso diario = 130,0 / 30 |
| creg | `factor_recargo` | 1,30 | D10 |
| creg | `bandas` | 0,90 · 1,10 | — |
| creg | `periodo_meta` | 2025-09-01 → 2026-08-31 | — |
| creg | `min_dias_meta` | 180 | Circular 348 |
| mora | `etiqueta_activa` · `severidad_dias` | base · 30 | D4 |
| mora | `corte` · `corte_temporal` · `bootstrap_reps` | 2026-09-14 · 2026-04-01 · 1000 | — |
| nilm | `horas_base` · `cuantil_base` | 1, 2, 3, 4 · 0,20 | — |
| nilm | `fp_motor` | 0,80 (k = 1,3333) | — |
| nilm | `ap_z` · `ap_min_kwh` | 3,0 · 0,30 | — |
| ventanas | `punta` · `hora_mw` · `diurna` | 18, 19, 20 · 20 · 9–15 | — |
| ventanas | `temporada_ref` | 2025-12-01 → 2026-01-31 | dic–ene observado |
| ventanas | `nino` | 2026-12 → 2027-04 · 5 meses | — |
| perfiles | `k_rango` · `n_init` · `muestra_silueta` · `bootstrap` | 3–8 · 20 · 5000 · 20 × 80 % | — |
| linea_base | `dias_comparables` | 10 | — |
| recomendador | `umbral_b_ratio` · `umbral_motores_rel` | 1,10 · 1,10 | — |
| recomendador | `umbral_flex_kw` · `umbral_f_pct` | 0,05 · 10 | — |
| recomendador | `solar_kwh_mes_min` · `solar_diurna_pct_min` | 195 · 30 | 195 = 1,5 × 130 |
| recomendador | `baterias_e_pct_min` · `baterias_sp_min` | 20 · 60 | — |
| recomendador | `prepago_cv_min` · `reactiva_horas_pct_min` | 0,35 · 5 | — |
| vpp | `eventos_mes` · `duracion_h` · `fraccion_valor_hogar` | 8 · 3 · 0,50 | supuestos |
| mercado | `precio_bolsa_ref_cop_kwh` | 946,6 | ago 2026 [R8] |
| mercado | `demanda_nacional_gwh_dia` · `termica_gwh_dia` | 262 · 100 | [R32] · [R7] |
| escalas | `muestra_22` · `por_100k` · `universo_epm` | 22 · 100.000 · 2.620.000 | Universo: total de clientes en Antioquia (~2,62–2,90 M); se reemplaza por la cifra residencial si el foro la confirma |
| escalas | `principal` | por_100k | — |
| general | `dias_mes` | 30 | — |

`contract/parametros.py` expone `parametros_por_defecto() -> Parametros` con estos valores: es el `p` que reciben las etapas del pipeline (§7.0).

### 6.3 `ice_tabla.csv` (22 filas, ordenadas por `id_service`, columnas en este orden)

| # | Columna | Tipo | Regla |
|---|---|---|---|
| 1 | `id_service` | str | H01…H22 |
| 2 | `segmento_id` | str | S1… |
| 3 | `segmento_nombre` | str | — |
| 4 | `ice` | float | 0–100 |
| 5 | `ranking` | int | 1 = mayor ICE |
| 6 | `cb` | float | 0–100 |
| 7 | `pf` | float | 0–100 |
| 8 | `mm` | float | 0–100; vacío si `meta_aplica = false` |
| 9 | `sp` | float | 0–100 |
| 10 | `semaforo` | Color | escenario base |
| 11 | `semaforo_meta` | ColorMeta | — |
| 12 | `semaforo_pago` | Color | — |
| 13 | `meta_aplica` | bool | — |
| 14 | `meta_kwh_dia` | float | vacío si no aplica |
| 15 | `r_proyectado` | float | vacío si no aplica |
| 16 | `p_mora` | float | etiqueta activa |
| 17 | `delta_f_base` | float | `delta_f_recargo + alza_base` |
| 18–21 | `uso_permanente_pct`, `uso_alta_potencia_pct`, `uso_motores_pct`, `uso_resto_pct` | float | suman 100 ± 0,1 |
| 22 | `autogeneracion_pct` | float | Σ inyección / Σ consumo × 100 |
| 23 | `kw_flex_ventana` | float | `vpp.kw_flex` |
| 24–26 | `producto_1`, `producto_2`, `producto_3` | str | `nombre_display`; vacío si no hay |

### 6.4 `hogares.json`
Raíz: `{"contract_version": "1.0.0", "hogares": [Hogar × 22]}`, ordenada por `id_service`. Hogar = `id_service`, `segmento`, `ice`, `metricas`, `semaforo`, `meta_creg`, `pago`, `usos`, `vpp`, `recomendaciones` (1–3) y `calidad`.

| Modelo.campo | Tipo | Regla |
|---|---|---|
| Segmento.`id` · `nombre` · `arquetipo_dominante` | str | — |
| Segmento.`prop_arquetipos` | dict[A → float] | suma 1 ± 1e-3 |
| Segmento.`tercil_consumo` | bajo \| medio \| alto | — |
| Segmento.`referencia_cb` | segmento \| global | global si el segmento tiene < 3 hogares |
| Ice.`total` · `cb` · `pf` · `sp` | float 0–100 | — |
| Ice.`mm` | float \| null | null si la meta no aplica |
| Ice.`ranking` | int 1–22 | — |
| Ice.`pesos_aplicados` | {cb, pf, mm, sp} | suma 1; mm = 0 si no aplica |
| Metricas.`kwh_dia` · `kwh_mes` | float | `kwh_mes = kwh_dia × 30` |
| Metricas.`w_permanente` · `w_referencia_cb` · `b_ratio` | float | `b_ratio = w_permanente / w_referencia_cb` |
| Metricas.`motores_rel` | float | `motores_pct` / mediana del segmento |
| Metricas.`e_punta_pct` · `f_flex_pct` · `diurna_pct` · `prop_subsidio_pct` | float 0–100 | — |
| Metricas.`kw_20h` | float | kWh promedio de la hora 20 |
| Metricas.`cv_factura` · `reactiva_cop_12m` · `horas_reactiva_pct` | float | §7.9 |
| Semaforo.`final` · `pago` | Color | escenario base |
| Semaforo.`meta` | ColorMeta | — |
| Semaforo.`motivo` | meta \| pago \| ambos \| ninguno | dimensión que fija el color final |
| MetaCreg.`aplica` | bool | — |
| MetaCreg.`motivo_na` | autogenerador_con_creditos \| sin_180_dias \| null | — |
| MetaCreg.`metodo_meta` | 12_ciclos \| ciclos_desde_oct2025 \| null | — |
| MetaCreg.`n_ciclos` · `dias_validos` | int \| null | — |
| MetaCreg.`meta_kwh_dia` · `banda_90_kwh_dia` · `banda_110_kwh_dia` | float \| null | — |
| MetaCreg.`piso_aplicado` | bool | — |
| MetaCreg.`consumo_dic_ene_obs_kwh_dia` · `tendencia` · `proyeccion_dic_ene_kwh_dia` | float | se calculan aunque la meta no aplique |
| MetaCreg.`metodo_proyeccion` | interanual \| fallback_3m | — |
| MetaCreg.`r_proyectado` | float \| null | — |
| MetaCreg.`exceso_kwh_mes` · `tarifa_ref_cop_kwh` · `recargo_proyectado_cop_mes` | float | 0 si no aplica |
| Pago.`etiqueta_activa` | Etiqueta | — |
| Pago.`p_mora` · `p_mora_base` · `p_mora_severidad` | float 0–1 | `p_mora` = la de la etiqueta activa |
| Pago.`modelo` | logistica_l2 \| regla_base | — |
| Pago.`factura_ref_cop_mes` | float ≥ 0 | máx(0; mediana de `cargos_cop` de las 6 facturas válidas más recientes) (Σ `total` deduplicado: cargos del periodo, sin saldos arrastrados; el piso en 0 cubre al prosumidor con créditos netos) |
| Pago.`delta_f_recargo` | float | recargo / factura de referencia; 0 si la factura de referencia es 0 |
| Pago.`delta_f_base` · `factura_proyectada_cop_mes` · `cartera_expuesta_cop` | float | con `alza_base` |
| Pago.`en_riesgo_base` | bool | — |
| Usos.`pct` | {permanente, alta_potencia, motores, resto} | suma 100 ± 0,1 |
| Usos.`kwh_mes` | ídem | suma = `kwh_mes` ± 0,5 % |
| Usos.`autogeneracion_pct` · `inyeccion_kwh_mes` | float | 0 si no hay inyección |
| Usos.`perfil_24h_kwh` | {permanente, alta_potencia, motores, resto, total, inyeccion}: list[24] | las 4 capas suman el total por hora ± 1e-3 |
| Vpp.`elegible` | bool | — |
| Vpp.`kw_ventana` · `kw_flex` | float | — |
| Vpp.`w_evento` | {bajo, base, alto} | — |
| Recomendacion.`prioridad` | int 1–3 | consecutiva |
| Recomendacion.`codigo` · `subproducto` · `nombre_display` · `tipo_impacto` | enums | combinación de §6.1 |
| Recomendacion.`senal` | {metrica, valor, referencia, unidad, texto} | — |
| Recomendacion.`accion` | str | texto fijo por producto (§7.9) |
| Recomendacion.`impacto` | {kwh_mes, cop_mes, w_20h} × {bajo, base, alto} | ≥ 0; incremental (§7.9) |
| Calidad.`cobertura_18m_pct` | float | horas del hogar / horas de la ventana global × 100 |
| Calidad.`huecos_internos_pct` · `duplicados_n` | float · int | = 0,0 · = 0 |
| Calidad.`inicio_serie` · `fin_serie` | AAAA-MM | — |
| Calidad.`dias_completos_n` | int | — |
| Calidad.`conciliacion_error_mediano_pct` · `ciclos_fuera_tolerancia_n` | float · int | — |
| Calidad.`nilm_cierre_ok` | bool | — |

Ejemplo de un hogar (valores ilustrativos y coherentes entre sí; en `recomendaciones` se muestra solo la de prioridad 1, aunque las reglas de §7.9 pueden asignarle hasta 3):
```jsonc
{
  "id_service": "H07",
  "segmento": {"id": "S3", "nombre": "Pico nocturno", "arquetipo_dominante": "A3",
               "prop_arquetipos": {"A1": 0.12, "A2": 0.21, "A3": 0.67},
               "tercil_consumo": "alto", "referencia_cb": "segmento"},
  "ice": {"total": 42.3, "ranking": 17, "cb": 35.0, "pf": 48.2, "mm": 12.7, "sp": 69.0,
          "pesos_aplicados": {"cb": 0.30, "pf": 0.25, "mm": 0.20, "sp": 0.25}},
  "metricas": {"kwh_dia": 7.9, "kwh_mes": 237.0, "w_permanente": 130.0, "w_referencia_cb": 90.0,
               "b_ratio": 1.4444, "motores_rel": 1.05, "e_punta_pct": 19.5, "f_flex_pct": 18.0,
               "diurna_pct": 24.0, "kw_20h": 0.62, "cv_factura": 0.18, "prop_subsidio_pct": 9.8,
               "reactiva_cop_12m": 0, "horas_reactiva_pct": 1.2},
  "semaforo": {"final": "rojo", "meta": "rojo", "pago": "rojo", "motivo": "ambos"},
  "meta_creg": {"aplica": true, "motivo_na": null, "metodo_meta": "12_ciclos", "n_ciclos": 12,
                "dias_validos": 365, "meta_kwh_dia": 6.8, "piso_aplicado": false,
                "banda_90_kwh_dia": 6.12, "banda_110_kwh_dia": 7.48,
                "consumo_dic_ene_obs_kwh_dia": 7.6, "tendencia": 1.0395,
                "metodo_proyeccion": "interanual", "proyeccion_dic_ene_kwh_dia": 7.9,
                "r_proyectado": 1.1618, "exceso_kwh_mes": 12.6, "tarifa_ref_cop_kwh": 850,
                "recargo_proyectado_cop_mes": 13923},
  "pago": {"etiqueta_activa": "base", "p_mora": 0.31, "p_mora_base": 0.31, "p_mora_severidad": 0.12,
           "modelo": "logistica_l2", "factura_ref_cop_mes": 145000, "delta_f_recargo": 0.096,
           "delta_f_base": 0.296, "factura_proyectada_cop_mes": 187923,
           "cartera_expuesta_cop": 58256, "en_riesgo_base": true},
  "usos": {"pct": {"permanente": 39.5, "alta_potencia": 13.5, "motores": 10.0, "resto": 37.0},
           "kwh_mes": {"permanente": 93.6, "alta_potencia": 32.0, "motores": 23.7, "resto": 87.7},
           "autogeneracion_pct": 0.0, "inyeccion_kwh_mes": 0.0,
           "perfil_24h_kwh": {"permanente": ["…24 valores"], "alta_potencia": [], "motores": [],
                              "resto": [], "total": [], "inyeccion": []}},
  "vpp": {"elegible": true, "kw_ventana": 0.51, "kw_flex": 0.09,
          "w_evento": {"bajo": 51.0, "base": 76.5, "alto": 90.0}},
  "recomendaciones": [{
    "prioridad": 1, "codigo": "EPM_A_TU_PUERTA", "subproducto": "RECAMBIO_EFICIENTE",
    "nombre_display": "EPM_A_TU_PUERTA · Recambio Eficiente (Nevera A)", "tipo_impacto": "estructural",
    "senal": {"metrica": "b_ratio", "valor": 1.4444, "referencia": 1.10, "unidad": "× mediana del segmento",
              "texto": "Consumo permanente 44 % sobre la mediana de su segmento (130 W vs. 90 W)"},
    "accion": "Cambiar la nevera por una etiqueta A, financiada en la factura, y reciclar la vieja",
    "impacto": {"kwh_mes": {"bajo": 28.8, "base": 28.8, "alto": 28.8},
                "cop_mes": {"bajo": 24480, "base": 24480, "alto": 24480},
                "w_20h":   {"bajo": 40.0, "base": 40.0, "alto": 40.0}}
  }],
  "calidad": {"cobertura_18m_pct": 99.99, "huecos_internos_pct": 0.0, "duplicados_n": 0,
              "inicio_serie": "2025-04", "fin_serie": "2026-09", "dias_completos_n": 541,
              "conciliacion_error_mediano_pct": 3.1, "ciclos_fuera_tolerancia_n": 1,
              "nilm_cierre_ok": true}
}
```

### 6.5 `segmentos.json`

| Campo | Tipo | Regla |
|---|---|---|
| `metodo` | {unidad: "dia_hogar", n_curvas, k_evaluados: [{k, silueta}], k_elegido, silueta, estabilidad_ari_media} | — |
| `curva_referencia_reto` | {valle: {hora: 4, kwh: 0.12}, pico: {hora: 20, kwh: 0.30}} | fija |
| `arquetipos` | list[{id, nombre, n_dias, pct_dias, hora_pico, curva_norm_24h[24]}] | cada curva suma 1 ± 2e-3 |
| `segmentos` | list[{id, nombre, arquetipo, hogares[], n_hogares, curva_kwh_24h[24], kwh_dia_mediana, w_permanente_mediana}] | hogares disjuntos; unión = 22 |
| `patrones_portafolio` | {meses[18] (2025-04…2026-09), n_hogares_mes[18], kwh_dia_promedio_mes[18], heatmap_mes_hora_kwh[18][24], laboral_24h[24], no_laboral_24h[24]} | solo a nivel portafolio |
| `correlaciones` | {variables[8], spearman[8][8]} | variables: kwh_dia, w_permanente, e_punta_pct, f_flex_pct, r_proyectado, p_mora, prop_subsidio_pct, ice |

### 6.6 `kpis_nino.json`

| Campo | Tipo | Regla |
|---|---|---|
| `ventana_nino` | {inicio: "2026-12", fin: "2027-04", meses: 5} | — |
| `escala_principal` | "por_100k" | — |
| `kpis` | dict[Escala][Escenario] → KpiBloque | 9 bloques |
| KpiBloque.`gwh_ahorrados` · `mw_estructurales` · `mw_evento_vpp` · `mwh_evento_vpp` | float | §7.10 |
| KpiBloque.`valor_evento_vpp_cop` · `cartera_expuesta_cop` | float | — |
| KpiBloque.`clientes_en_riesgo_n` · `clientes_en_riesgo_pct` | int · float | con `alza_base`; iguales en los 3 escenarios |
| KpiBloque.`equivalencias` | {horas_demanda_nacional, dias_termica} | — |
| `sensibilidad_alza` | list[{alza_pct, clientes_en_riesgo_n, clientes_en_riesgo_pct, cartera_expuesta_cop}] | 17 puntos (0–40 cada 2,5), escala muestra |
| `sensibilidad_vpp` | list[{participacion_pct, respuesta, mw_evento_muestra, mw_evento_por_100k, valor_evento_cop_por_100k}] | 0–100 cada 5 × 3 respuestas = 63 filas |
| `aporte_por_producto` | list[{codigo, subproducto, nombre_display, tipo_impacto, hogares_objetivo_n, gwh_por_100k{bajo,base,alto}, mw_por_100k{bajo,base,alto}}] | — |

### 6.7 `validacion.json`

| Bloque | Campos |
|---|---|
| `etl` | facturas_n, facturas_validas_n, ratio_dup_concepts, facturas_ratio_no_3_n, pct_facturas_suma_ok, ratio_dup_platform_payments, horas_n, huecos_internos_pct, duplicados_n, join_dias_mora_ok_n |
| `ciclos` | desfase_L_dias, ciclos_n, error_mediano_pct, pct_ciclos_bajo_5, ciclos_fuera_n |
| `nilm` | max_error_cierre_kwh, valores_negativos_n, pct_energia_capa{4}, pct_ap_en_franjas, pct_motores_madrugada |
| `perfiles` | k_evaluados[{k, silueta}], k_elegido, silueta, ari_media, ari_min |
| `linea_base` | cvrmse_pct, sesgo_pct, dias_evaluados_n |
| `mora` | etiquetas{base: {n, positivos_n, tasa}, severidad: {n, positivos_n, tasa, por_condicion{atraso_30_n, dias_mora_n, intereses_siguiente_n}}}, censuradas_n, modelo_elegido, variables[6], coeficientes[{variable, coef, odds_ratio}], auc_logo{valor, ic95}, auc_regla_base{valor, ic95}, auc_temporal, brier, brier_regla_base, calibracion[{bin, p_media, obs, n}], auc_logo_severidad, umbrales{p_amarillo, p_rojo} |
| `ice` | robustez[{juego, spearman, cambian_tercil_n}], anclas |
| `recomendador` | por_producto_n{nombre_display: n}, hogares_con_3_n |
| `cobertura` | pct_global, horas_min, horas_max |

### 6.8 `contract/reglas.py`

| Función | Definición exacta |
|---|---|
| `delta_f(delta_f_recargo, alza)` | `delta_f_recargo + alza` |
| `factura_proyectada(factura_ref, alza, recargo)` | `factura_ref × (1 + alza) + recargo` |
| `semaforo_meta(r, u)` | `None` → na · `r < r_verde` → verde · `r ≤ r_rojo` → amarillo · si no, rojo |
| `semaforo_pago(p, df, u)` | rojo si `p ≥ p_rojo` o (`p ≥ p_amarillo` y `df ≥ tau`); amarillo si `p ≥ p_amarillo` o `df ≥ tau`; si no, verde |
| `semaforo_final(meta, pago)` | El peor (rojo > amarillo > verde); con meta `na`, solo cuenta el pago. Motivo: `ninguno` si queda verde; `ambos` si las dos dimensiones tienen el mismo color no verde; si no, la que fija el color |
| `en_riesgo(p, df, u)` | `p ≥ p_amarillo` y `df ≥ tau` |
| `ice_total(cb, pf, mm, sp, pesos)` | Σ peso × subíndice. Si `mm is None`, los pesos de cb, pf y sp se dividen por (1 − peso_mm). Devuelve (total, pesos_aplicados) |
| `umbrales_recalibrados(p_hogares, u)` | `p_amarillo = máx(p_amarillo_min, Q(1/3))`, `p_rojo = máx(p_rojo_min, Q(2/3))` (cuantil lineal de numpy). Si `p_rojo ≤ p_amarillo` → `p_rojo = p_amarillo + 0,10` |
| `nombre_display(codigo, subproducto)` | Tabla de §6.1; error si la combinación no existe |
| `mw_evento(hogares, participacion, respuesta)` | Σ, sobre hogares con Central Virtual en su plan, de `mín(kw_flex; respuesta × kw_ventana)`; luego × participacion / 1000 |
| `escalar(valor, universo, n=22, es_conteo=False)` | `round(valor × universo / n)` si `es_conteo`, si no `valor × universo / n`. Al escalar un `KpiBloque`, se escalan `gwh_ahorrados`, `mw_*`, `mwh_*`, `*_cop`, `equivalencias.*` y `clientes_en_riesgo_n` (`es_conteo=True`); **`clientes_en_riesgo_pct` es intensiva y permanece idéntica en las 3 escalas** |
| `kpis_bloque(hogares, escenario, alza, params)` | KpiBloque de la muestra según §7.10 |

### 6.9 `contract/validate.py`
CLI: `validar <dir> [--publicacion]` y `auditar-repo`. Imprime solo un resumen. Código de salida 0 si todo pasa y 1 si algo falla.

- **A · Esquema:**
  - Están los 6 archivos y cada uno parsea con su modelo.
  - `contract_version = 1.0.0`.
  - Ids H01–H22 únicos en `hogares.json` y en `ice_tabla.csv`.
- **B · Coherencia** (modos `mock`, `parcial` y `real`; toda regla se evalúa con `manifest.parametros`, nunca con constantes del código, porque `p_amarillo` y `p_rojo` cambian entre `mock` y `real`):
  1. `ice_tabla` y `hogares` coinciden en ICE, subíndices, semáforos, `p_mora`, usos y productos.
  2. `ice.total = reglas.ice_total(...)` ± 0,05.
  3. Los semáforos coinciden exactamente con `reglas` evaluadas con `alza_base` y con `p_amarillo`, `p_rojo`, `tau`, `r_verde` y `r_rojo` de `manifest.parametros` (en `mock`, 0,30 · 0,55; en `real`, los recalibrados de §7.7).
  4. Las 4 capas NILM suman el total por hora (± 1e-3; peor caso de redondeo: 2,5e-4), todas ≥ 0, y `usos.pct` suma 100 ± 0,1.
  5. Recomendaciones:
     - Entre 1 y 3, con prioridades consecutivas.
     - Combinación válida y `nombre_display` exacto.
     - Impactos ≥ 0 en cada recomendación. `bajo ≤ base ≤ alto` se exige en P1, en las recomendaciones de tipo `evento` y en la suma de las recomendaciones `estructural` del hogar (para `kwh_mes`, `cop_mes` y `w_20h`). En P2 y P3 estructurales no se exige: el tope sobre el remanente puede bajar el tramo `alto`.
  6. `kpis.muestra_22 = reglas.kpis_bloque(...)`; `por_100k` y `universo_epm` escalan solo magnitudes extensivas con `escalar(muestra)` (`clientes_en_riesgo_pct` permanece invariante). Los conteos coinciden exactamente; cada float `a` coincide con su recálculo `b` si `|a − b| ≤ (1 + f) · 0,5 · 10^(−d) + 1e-9`, con `d` = decimales de `a` según §6.1 (6 en MW, MWh y GWh; 0 en COP; 4 en el resto) y `f` = 0 en `muestra_22`, o escala / `n_hogares` en `por_100k` (100.000 / 22) y `universo_epm` (2.620.000 / 22 por defecto). Una tolerancia relativa fija falla: con MW de muestra ~1e-4, el redondeo a 6 decimales ya da un error relativo de hasta 5e-3.
  7. `sensibilidad_alza` en `alza_pct = alza_base × 100` = KPI muestra/base; `sensibilidad_vpp` con `participacion = participacion_pct / 100` = `reglas.mw_evento`. Ambas con la tolerancia de B.6 y `f` = 0.
  8. Segmentos disjuntos con unión de 22 hogares; curvas de 24 valores; cada `curva_norm_24h` suma 1 ± 2e-3 (peor caso de redondeo: 24 × 0,5e-4 = 1,2e-3) y `prop_arquetipos` suma 1 ± 1e-3.
  9. `calidad.huecos_internos_pct = 0` y `duplicados_n = 0`.
  10. Los sha256 y bytes de `manifest.archivos` coinciden.
- **C · Publicación** (`--publicacion`; también en modo `parcial`):
  1. La carpeta contiene solo los 6 archivos.
  2. No hay ejes de fechas por hogar: en `hogares.json`, salvo la lista raíz `hogares` (22 elementos), toda lista tiene 24 elementos (perfiles) o ≤ 3 (recomendaciones). Ninguna clave contiene `fecha`, `date` o `timestamp` fuera de esta lista blanca: `manifest.generado_en`, `manifest.fecha_corte`, `kpis_nino.ventana_nino`, `segmentos.patrones_portafolio.meses`, `calidad.inicio_serie` y `calidad.fin_serie`.
  3. Cada archivo pesa < 1 MB.
  4. `modo` es `real` o `parcial`; nunca `mock` dentro de `artifacts/real/`.
- **D · `auditar-repo`:** `git ls-files` y `git log --all --name-only --format=` no deben contener `data/`, `artifacts/interim/`, `*.zip`, `*.parquet` ni CSV distintos de `artifacts/{mock,real}/ice_tabla.csv`. Imprime OK o la lista de rutas (solo rutas).
- **Modo `parcial`:** valida A + B + C (al usar `regla_base` real sobre los 22 hogares).

### 6.10 `contract/mock.py`
`python -m contract.mock --seed 42 --out artifacts/mock` · `generar_mock(seed=42) -> Artefactos`.

- **Aislamiento:** no lee `data/` ni importa `icemeta`. Todo lo derivado se calcula con `contract.reglas`, así que el resultado pasa A y B.
- **Magnitudes:**
  - kWh/día entre 3,5 y 12; el hogar mediano tiene ~0,12 kWh a las 4 h y ~0,30 kWh a las 20 h.
  - P(mora) con media ~0,45.
  - Tarifa ~850 COP/kWh; facturas de 90.000 a 220.000 COP.
- **Casos fijos:**
  - **H17** prosumidor: inyección entre 9 y 15 h, meta N/A (`autogenerador_con_creditos`), `mm` null; no recibe SOLAR, SOLAR_BATERIAS ni PREPAGO (§7.9).
  - **H18–H22**: `inicio_serie` 2025-10, `fallback_3m` y `ciclos_desde_oct2025`.
  - **H05**: solo 2 recomendaciones.
  - **H03**: rojo con motivo `meta`. **H09**: rojo con motivo `pago`. **H01** y **H12**: verdes.
  - **H03** y **H11**: Corrección Reactiva.
  - Al menos 6 hogares con Central Virtual, 1 con Paneles + Baterías y 2 con Prepago.
  - 4 arquetipos y 4 segmentos de 7, 6, 5 y 4 hogares.
- `manifest.modo = mock` y `advertencias` incluye «DATOS SINTÉTICOS».

---

## 7. Pipeline `src/icemeta` · reglas exactas

### 7.0 Orquestación
- `python -m icemeta.run_all [--hasta ETAPA] [--parcial]`. Etapas en orden: `etl → ciclos → nilm → perfiles → linea_base → meta_creg → mora → ice → recomendador → kpis → export`.
- Cada etapa es una función pura. Sus tablas intermedias van a `artifacts/interim/<etapa>.parquet`.
- Todo lo aleatorio usa `ICE_SEED` (42). La consola solo muestra agregados (§4.5). Tiempo objetivo: < 5 min.

| Módulo | Firma |
|---|---|
| etl | `cargar(data_dir: Path) -> Datos` |
| ciclos | `construir(datos, p) -> Ciclos` · `conciliar(ciclos, datos, p) -> ReporteCiclos` |
| nilm | `descomponer(datos, p) -> Capas` |
| perfiles | `segmentar(datos, capas, p) -> Perfiles` |
| linea_base | `calcular(datos, capas, p) -> LineaBase` |
| meta_creg | `calcular(datos, ciclos, p) -> Metas` |
| mora | `modelar(datos, p) -> Mora` |
| ice | `calcular(capas, perfiles, metas, mora, p) -> Indices` |
| recomendador | `recomendar(datos, capas, perfiles, linea_base, metas, mora, indices, p) -> Planes` |
| kpis | `calcular(hogares: list[Hogar], p) -> KpisNino` (delega en `contract.reglas`) |
| export | `construir_hogares(datos, ciclos, capas, perfiles, linea_base, metas, mora, indices, planes, p) -> list[Hogar]` · `exportar(resultados: Resultados, out_dir: Path, modo: Modo) -> Path` |

`Datos`, `Capas`, `Perfiles`, etc. son dataclasses internas con DataFrames y no forman parte del contrato.
- **`p`:** `contract.parametros.parametros_por_defecto() -> Parametros` (§6.2.1). `run_all` lo obtiene en diferido si `--hasta` va más allá de `etl`, y solo es obligatorio si va más allá de `ciclos`: mientras T0.5 no exista, `ciclos` recibe `None` porque no usa `p`. Así `--help`, `--hasta etl` y `--hasta ciclos` no dependen de T0.5.
- **Etapa `kpis`:** `run_all` llama primero a `export.construir_hogares(...)`, que recibe `ciclos` para el bloque `calidad` de cada hogar (§7.2), y luego a `kpis.calcular(hogares, p)`; los KPIs salen de los mismos `Hogar` que el validador recalcula con `reglas.kpis_bloque` (§6.8, §6.9 B.6).
- **`Resultados`:** dataclass interna de `export.py` con los campos `datos`, `ciclos`, `reporte_ciclos`, `capas`, `perfiles`, `linea_base`, `metas`, `mora`, `indices`, `planes`, `hogares`, `kpis`, `p` y `semilla` (`ICE_SEED`, para `manifest.semilla`). `p` viaja para que `export` escriba `manifest.parametros` (§6.2).
- **Salida:** `run_all` llama a `exportar(resultados, <ICE_ARTIFACTS_DIR>/real, modo)` con `modo = "parcial"` si se pasa `--parcial` y `"real"` si no; `artifacts/real/` solo admite esos dos modos (§6.9 C.4).

### 7.1 ETL (`etl.py`)
1. **Lectura:** tipos explícitos según `docs/01` §6.D. `consumos.date` → datetime sin zona (hora local de Colombia).
2. **Parseo:** `concepts` y `platform_payments` con `ast.literal_eval`, nunca `json.loads`. Vacío → lista vacía.
3. **Deduplicación de `concepts`:**
   - Por factura, se cuentan los ítems idénticos por la clave `(concept, quantity, unit_value, total, asic_code)`; multiplicidad real = conteo / 3.
   - Si algún conteo no es múltiplo de 3, la ETL **se detiene con error**: el hallazgo está verificado y un incumplimiento significa datos distintos.
   - Salida: tabla `conceptos` con una fila por ítem real, y columna `cargos_cop` (= Σ `total` deduplicado de la factura) añadida en `facturas.parquet`.
4. **Control de sumas:** se calcula `pct_facturas_suma_ok` = % de facturas válidas con |`cargos_cop` − `payment_value`| ≤ 1 COP (en los datos reales es ~73,3 %, es decir 233/318, porque las 85 restantes incluyen redondeo de cupón o arrastre de saldos previos en `payment_value`). Se exige `facturas_ratio_no_3_n == 0` (100 % exacto) y `pct_facturas_suma_ok >= 70.0`.
5. **`platform_payments`:** se mide el mismo ratio; si es 3,0 se deduplica igual y, si no, se deja. Campos: `date`, `method`, `payment_Value` (V mayúscula). Se reporta el ratio.
6. **Id interno:** `id_factura` = número de fila en `facturas.csv`.
7. **Cruce de mora:**
   - `dias_mora ⋈ fecha_pago` por `id_bill` → `id_service`.
   - Luego `⋈ facturas` por `(id_service, due_date = date_expiration)` entre facturas no canceladas.
   - Se exige 32/32.
8. **Facturas válidas:** `state ∈ {Pagada, Pendiente}` (318). `Cancelada` queda fuera de mora, ciclos y meta.
9. **Continuidad:**
   - Por hogar: horas esperadas = (máx − mín) / 1 h + 1; huecos = esperadas − únicas; duplicados = filas − únicas.
   - Se exige 0 y 0. **Prohibido interpolar o remuestrear.**
10. **Columnas derivadas:** `fecha`, `hora` (0–23), `mes` (`AAAA-MM`) y `laboral` (lunes a viernes no festivo según `holidays.Colombia(years=[2025, 2026])`).
11. **Días completos:** un día completo tiene 24 horas; solo los extremos de cada serie pueden estar incompletos. Todo análisis por día usa solo días completos.
12. **Cobertura:**
    - `cobertura_18m_pct` = horas del hogar / horas de [mín global, máx global] × 100.
    - `huecos_internos_pct` = 100 × huecos / esperadas (= 0,0).
13. **Salidas en `artifacts/interim/`:** `consumos.parquet`, `facturas.parquet`, `conceptos.parquet` y `pagos.parquet`.
14. **Verificación (T1.2):** recalcular el máximo de `Energía reactiva en exceso` por factura con `concepts` deduplicado y corregir `docs/02` §6 si difiere de ~$109.093.

### 7.2 Ciclos y conciliación (`ciclos.py`)
- **Ciclos:** por hogar, facturas válidas ordenadas por `date` (emisión). El ciclo i (i ≥ 2) es la ventana (`date_{i−1} − L`, `date_i − L`], con `dias_ciclo = date_i − date_{i−1}`.
- **kWh facturados:** `kwh_fact_i` = Σ `quantity` de `Energía activa` (deduplicado). Los ajustes no se suman, porque corrigen ciclos anteriores.
- **kWh medidos:** `kwh_ami_i` = Σ `cons` en la ventana. Si la serie no cubre la ventana completa, el ciclo queda `fuera_de_cobertura` y no se concilia.
- **Error:** `error_i = 100 × (kwh_ami_i − kwh_fact_i) / kwh_fact_i`.
- **Desfase `L* ∈ {0…25}` días:** un único valor global, el que minimiza la mediana de |error|. Todos los L se evalúan sobre **el mismo conjunto de ciclos** (los conciliables con cualquier L del rango), para que el desfase no gane por dejar fuera ciclos difíciles.
- **Reporte:** L*, error mediano, % de ciclos con |error| < 5 % y n.º fuera de tolerancia (sin fechas ni filas).
- **Por hogar (`Calidad`):** `conciliacion_error_mediano_pct` (mediana de |error|) y `ciclos_fuera_tolerancia_n` (|error| ≥ 5 %) se calculan sobre los ciclos del hogar con `en_conjunto_comun`, de modo que la suma de `ciclos_fuera_tolerancia_n` de los 22 hogares coincide con `validacion.ciclos.ciclos_fuera_n`.
- **Por ciclo:**
  - `tarifa_cop_kwh` = `unit_value` de `Energía activa`.
  - `subsidio_cop`, `reactiva_exceso_cop`, `intereses_mora_cop` y `contribucion_cop` = Σ `total` del concepto respectivo.
  - `prop_subsidio` = |`subsidio_cop`| / `total` de `Energía activa`.

### 7.3 NILM físico (`nilm.py`)
Para el hogar i y la hora t (mes m, hora del día h), con `c` = `cons` (kWh ≡ kW promedio) y `q` = `reactive_in` (kVArh):
1. **Permanente:** `B(i,m)` = cuantil 0,20 de `c` en las horas 1–4 del mes m; `perm_t = mín(c_t, B(i,m))`. Si el mes tiene menos de 40 lecturas en esas horas, se usa el cuantil 0,20 de todo el hogar.
2. **Motores:** `Qb(i,m)` = cuantil 0,20 de `q` en las mismas horas; `k = fp / √(1 − fp²) = 1,3333`; `mot_t = mín(c_t − perm_t, k · máx(0, q_t − Qb(i,m)))`.
3. **Residuo:** `r_t = c_t − perm_t − mot_t`.
4. **Alta potencia:** con `med(i,h)` y `mad(i,h)` = mediana y desviación absoluta mediana de `r` en la hora del día h, `ap_t = r_t − med(i,h)` si esa diferencia es ≥ 0,30 kWh y ≥ 3,0 · 1,4826 · `mad(i,h)`; si no, `ap_t = 0`.
5. **Resto** (iluminación, TV y otros): `resto_t = r_t − ap_t`.
6. **Autogeneración:** `iny_t = injec_t`, como flujo aparte que no entra al cierre. El autoconsumo solar no es observable.

Por construcción, `perm + mot + ap + resto = c` y todas las capas son ≥ 0.

- **Agregados por hogar:**
  - `perfil_24h_kwh[capa][h]` = promedio sobre los días completos.
  - `kwh_mes[capa]` = promedio diario × 30; `pct` = 100 × `kwh_mes[capa]` / Σ.
  - `w_permanente` = 1.000 × mediana mensual de `B(i,m)`.
- **Validación:** error máximo de cierre; negativos (0); % de energía por capa; % de alta potencia en 5–9 h y 17–22 h; % de motores en 0–5 h.

### 7.4 Perfiles y segmentos (`perfiles.py`)
1. **Unidad:** día completo con Σ `c` > 0, como vector de forma `x_d[h] = c_{d,h} / Σ_h c_{d,h}`. El nivel (kWh/día) va aparte.
2. **Elección de k:** `KMeans(n_clusters=k, n_init=20, random_state=42)` para k = 3…8. Silueta sobre una muestra de hasta 5.000 días (semilla 42). k* = mayor silueta; en empate, el menor k.
3. **Estabilidad:** 20 muestras del 80 % de los días. Se ajusta k* en cada una, se predice sobre todos los días y se calcula el ARI contra la etiqueta completa (media y mínimo).
4. **Arquetipos `A1…Ak`,** ordenados por hora pico y nombrados por regla:

   | Condición | Nombre |
   |---|---|
   | máx/media < 1,35 | Plano |
   | pico en 5–9 h | Pico matutino |
   | pico en 10–16 h | Diurno |
   | pico en 17–23 h o 0 h | Pico nocturno |
   | pico en 1–4 h | Madrugada |

   Si dos arquetipos reciben el mismo nombre, se agregan los sufijos « A» y « B» por kWh medio ascendente.
5. **Por hogar:**
   - `prop_arquetipos` (proporción de días en cada arquetipo) y arquetipo dominante.
   - Tercil de consumo según el kWh/día mediano de los 22: bajo ≤ p33,3 < medio ≤ p66,7 < alto.
6. **Segmentos:**
   - Segmento = arquetipo dominante. `S1…` sigue el orden de los arquetipos que dominan al menos un hogar.
   - Nombre = nombre del arquetipo; el tercil se muestra aparte.
7. **Referencia de CB:** mediana de `w_permanente` del segmento si tiene ≥ 3 hogares; si no, la mediana de los 22 (`referencia_cb = global`).
8. **Curva del segmento:** `curva_kwh_24h` = promedio de los perfiles totales de sus hogares.
9. **Patrones del portafolio** (promedios entre los hogares presentes): kWh/día por mes (18 meses), mapa mes × hora y curvas laboral / no laboral.
10. **Correlaciones:** Spearman entre los 22 hogares, con eliminación por pares, para las 8 variables de §6.5.

### 7.5 Consumo de referencia y central virtual (`linea_base.py`)
- **Referencia:** `base(i,d,h)` = mediana de `c(i,d′,h)` en los 10 días completos más recientes anteriores a d y del mismo tipo (laboral / no laboral). Sin 10 días comparables, queda indefinida.
- **Backtest sobre los últimos 12 meses:** CV(RMSE) = 100 · RMSE / media(c); sesgo = 100 · (Σ base − Σ c) / Σ c.
- **Ventana de punta** (horas 18–20 de los días laborables del 2025-12-01 al 2026-01-31):
  - `kw_ventana` = promedio de `base`.
  - `kw_flex` = promedio de `mot`.
- **Elegibilidad:** `vpp.elegible` = `kw_flex ≥ 0,05` y `f_flex_pct ≥ 10`.
- **Potencia por evento:** `w_evento[e]` = 1.000 · mín(`kw_flex`; `respuesta_e · kw_ventana`).

### 7.6 Meta CREG (`meta_creg.py`) · Res. 101 120 y Circular 348
1. **Exentos:** un hogar con conceptos `Excedentes autogeneración Exc1/Exc2` queda con `aplica = false` y `motivo_na = autogenerador_con_creditos`. La Circular excluye a los autogeneradores a pequeña escala que aplican créditos de energía.
2. **Ciclos para la meta:** los ciclos de §7.2 con L* que cumplen tres condiciones:
   - el fin de la ventana cae entre 2025-09-01 y 2026-08-31;
   - `kwh_fact > 0`;
   - 20 ≤ `dias_ciclo` ≤ 40.

   Para cada uno, `consumo_diario = kwh_fact / dias_ciclo`.
3. **Guarda de 180 días:** si los ciclos válidos suman menos de 180 días → `aplica = false`, `motivo_na = sin_180_dias`. No ocurre en esta muestra.
4. **Meta con piso:**
   - `meta_mediana` = mediana de `consumo_diario`.
   - Piso diario = 130,0 / 30 = 4,3333 kWh/día. La Circular no define la conversión de mensual a diaria; se usa ÷ 30.
   - `meta_kwh_dia = máx(meta_mediana, piso_diario)`; `piso_aplicado = true` si se usó el piso.
5. **Método:** `metodo_meta` = `12_ciclos` si el primer ciclo válido termina en septiembre de 2025; si no, `ciclos_desde_oct2025`.
6. **Bandas:** 0,90 y 1,10 × meta.
7. **Observado:** `consumo_dic_ene_obs` = kWh/día promedio (AMI, días completos) del 2025-12-01 al 2026-01-31.
8. **Proyección dic 2026 – ene 2027** = observado × tendencia:
   - `interanual`: horas de calendario entre 04-04 12:00 y 09-28 18:00 presentes en 2025 y en 2026 para el hogar (al menos 60 días en común). Tendencia = Σ `c` 2026 / Σ `c` 2025 sobre esas horas.
   - `fallback_3m` (sin 60 días en común; se espera que sean los 5 hogares de oct 2025): tendencia = kWh/día promedio de jun–ago 2026 / mediana de los kWh/día mensuales de oct 2025 a ago 2026.
9. **Margen:** `R = proyeccion / meta`.
10. **Exceso:** `exceso_kwh_mes = máx(0; proyeccion − 1,10 · meta) × 30`.
11. **Tarifa:** `tarifa_ref_cop_kwh` = `unit_value` de `Energía activa` en la factura válida más reciente. Los kWh sobre el bloque de subsistencia no llevan subsidio.
12. **Recargo:** `recargo_proyectado_cop_mes = exceso_kwh_mes × tarifa_ref × factor_recargo` (1,30; ver D10).
13. **Hogares exentos:** meta, bandas y R quedan en `null` y el recargo en 0; observado y proyección se calculan igual.

### 7.7 Salud de pago (`mora.py`)
1. **Universo:** las 318 facturas válidas.
   - **Censuradas:** `Pendiente` con `date_expiration ≥ 2026-09-14`. No tienen etiqueta, así que quedan fuera del entrenamiento y la evaluación, pero sí se predicen.
2. **Etiqueta base:** 1 si `date_payment > date_expiration`, o si la factura es `Pendiente` con `date_expiration < 2026-09-14`. Estas últimas deben ser las 32 de `dias_mora.csv`.
3. **Etiqueta severidad:** 1 si se cumple alguna de estas condiciones (se reporta la tasa de cada una):
   - atraso > 30 días;
   - la factura está en `dias_mora.csv`;
   - la siguiente factura válida del hogar trae `Intereses mora` > 0.
4. **Variables** (solo información disponible a la fecha de emisión `date_t` de la factura t):
   1. `mora_previa` = (atrasos previos + 1) / (facturas previas + 2). Cuenta como atraso una factura anterior pagada tarde antes de `date_t`, o vencida e impaga a `date_t`.
   2. `atraso_previo_dias` de la factura inmediatamente anterior: si se pagó antes de `date_t`, máx(0, pago − vencimiento); si no, máx(0, `date_t` − vencimiento).
   3. `intereses_mora_cop` = Σ `Intereses mora` en la propia factura t.
   4. `factura_relativa` = `payment_value_t` / mediana de las facturas anteriores (1,0 si no hay anteriores o si esa mediana es ≤ 0).
   5. `prop_subsidio` de la factura t.
   6. `pago_digital_previo` = proporción de las facturas anteriores pagadas antes de `date_t` con `platform_payments` no vacío (0,5 si no hay).

   La tendencia de consumo queda fuera para respetar el máximo de 6 variables.
5. **Modelo:** `GridSearchCV(make_pipeline(StandardScaler(), LogisticRegression(penalty="l2", max_iter=1000)), {"logisticregression__C": [0.01, 0.1, 1, 10]}, cv=StratifiedGroupKFold(5, shuffle=True, random_state=42), scoring="neg_brier_score")`. Se usa `make_pipeline` (crea el paso `"logisticregression"` sin requerir tuplas) y `neg_brier_score` siempre, porque `neg_log_loss` falla en pliegues mono-clase.
6. **Regla base:** estimador mínimo (`fit` calcula con suavizado de Laplace la frecuencia de etiqueta 1 según `atraso_previo_dias > 0`; `predict_proba` la asigna), evaluado sobre los mismos pliegues fuera de muestra.
7. **Validación:**
   - **LOGO por hogar (22 pliegues, bucle explícito *out-of-fold*):** como existen hogares mono-clase y en `scikit-learn>=1.5` combinar `groups` + `params` en `cross_val_predict` falla según `enable_metadata_routing`, se recorre explícitamente `for tr, te in LeaveOneGroupOut().split(X, y, groups=id_service):` ejecutando `gs.fit(X[tr], y[tr], groups=id_service[tr])` y `regla.fit(X[tr], y[tr])` para poblar los vectores globales `p_oof[te]` y `p_oof_regla[te]`. Sobre esos vectores completos se calculan un único `roc_auc_score` y `brier_score_loss` global tanto para `logistica_l2` como para `regla_base`.
   - IC 95 % del AUC por bootstrap de conglomerados (hogares con reemplazo, 1.000 réplicas, percentiles; descartando réplicas degeneradas mono-clase si ocurrieran).
   - Corte temporal: `gs.fit` con las facturas de `date < 2026-04-01` y evaluación con el resto.
   - `X`, `y` e `id_service` son arrays de numpy (`.to_numpy()`) creados después de excluir las censuradas, para que `X[tr]` indexe por posición. Todo `gs.fit` (LOGO, corte temporal y modelo final del punto 9) recibe `groups=id_service[...]`: sin ese argumento `StratifiedGroupKFold` falla.
   - Calibración en 5 bins por cuantiles.
8. **Elección:** `logistica_l2` si su AUC LOGO supera al de la regla; si no, `regla_base`.
9. **Predicción por hogar:**
   - Se ajusta el modelo final con todas las facturas etiquetadas.
   - `p_mora` = predicción para la factura válida más reciente del hogar.
   - Se calcula con ambas etiquetas (`p_mora_base`, `p_mora_severidad`); `p_mora` usa `etiqueta_activa`.
10. **Umbrales recalibrados (3B):** `reglas.umbrales_recalibrados` sobre los 22 `p_mora` da `p_amarillo = máx(0,20; p33,3)` y `p_rojo = máx(0,50; p66,7)`. Se guardan en `manifest.parametros` y en `validacion.mora.umbrales`.
11. **Factura de referencia:** `factura_ref_cop_mes` = máx(0; mediana de `cargos_cop` (Σ `total` deduplicado) de las 6 facturas válidas más recientes). No se usa `payment_value`: en 85 de 318 facturas incluye redondeo o saldos arrastrados, y el alza de estrés se aplicaría sobre deuda vieja. El piso en 0 cubre al prosumidor, cuyos créditos de excedentes pueden dejar cargos netos negativos; con factura 0, `delta_f_recargo = 0`.

### 7.8 ICE (`ice.py`)
- **Métricas** (sobre los perfiles de 24 h de §7.3):
  - `b_ratio = w_permanente / w_referencia_cb`
  - `e_punta_pct = 100 · Σ_{h=18..20} total[h] / Σ_h total[h]`
  - `f_flex_pct = 100 · Σ_{h=18..20} motores[h] / Σ_{h=18..20} total[h]`
  - `kw_20h = total[20]`
- **Normalización con anclas fijas:** `n(x) = clip((x − a10) / (a90 − a10), 0, 1)`. a10 y a90 son los percentiles 10 y 90 (lineales) de los 22 hogares y se guardan en `manifest.parametros.ice.anclas`.
- **Subíndices:**
  - `CB = 100 · (1 − n(b_ratio))`
  - `PF = 100 · [0,7 · (1 − n(e_punta_pct)) + 0,3 · n(f_flex_pct)]`
  - `MM = clip(100 · (1,20 − R) / 0,30, 0, 100)`; null si la meta no aplica
  - `SP = 100 · (1 − p_mora)`
- **Total:** `reglas.ice_total`. Sin meta, los pesos quedan CB 0,375 · PF 0,3125 · SP 0,3125.
- **Ranking:** 1 = mayor ICE; los empates se resuelven por `id_service`.
- **Robustez:** se recalcula el ICE con los juegos `iguales`, `energia` y `pago`, y se reporta el Spearman contra el base (meta ≥ 0,8) y el n.º de hogares que cambian de tercil. El semáforo no depende de los pesos.
- **Semáforos:** `reglas` con `alza_base`.

### 7.9 Recomendador (`recomendador.py`)
Variables del hogar:

| Variable | Definición |
|---|---|
| `kwh_mes` | consumo mensual |
| `perm_mes` | `usos.kwh_mes.permanente` |
| `kw_20h` | kWh promedio de la hora 20 |
| `tarifa` | `tarifa_ref_cop_kwh` |
| `b_ratio`, `motores_rel`, `e_punta_pct`, `f_flex_pct` | §7.8 y `metricas` |
| `diurna_pct` | % del consumo diario en las horas 9–15 |
| `p_mora`, `sp` | §7.7 y §7.8 |
| `cv_factura` | desviación / media de `cargos_cop` en las facturas válidas de los últimos 12 meses |
| `reactiva_cop_12m` | Σ `Energía reactiva en exceso` en facturas válidas desde 2025-09-14 |
| `horas_reactiva_pct` | % de horas con `reactive_ex > 0` |
| `con_inyeccion` | `autogeneracion_pct > 0` |

| Producto | Disparador | Impacto independiente (escenario e) | Acción (texto fijo) |
|---|---|---|---|
| EFICIENCIA · Diagnóstico Energético | `b_ratio ≥ 1,10` o `motores_rel ≥ 1,10` | kWh = s_e · kwh_mes (s: 0,02/0,03/0,045) · W = 1.000 · s_e · kw_20h | Visita técnica para encontrar y corregir el consumo permanente y de motores |
| EPM_A_TU_PUERTA · Recambio Eficiente (Nevera A) | `b_ratio ≥ 1,10` | kWh = mín(f_e · perm_mes; perm_mes · (1 − 1/b_ratio)) (f: 0,40/0,45/0,50) · W = 1.000 · kWh / 720 | Cambiar la nevera por una etiqueta A, financiada en la factura, y reciclar la vieja |
| EPM_A_TU_PUERTA · Corrección Reactiva | `reactiva_cop_12m > 0` o `horas_reactiva_pct ≥ 5` | kWh = 0 · W = 0 · COP = reactiva_cop_12m / 12 | Revisar motores y corregir el factor de potencia para eliminar el cobro por reactiva |
| SOLAR_COMUNITARIA · Pico Cero EPM (Central Virtual) | `vpp.elegible` | por evento · kWh = 0 · W = w_evento_e · COP = W/1.000 · 3 h · 8 eventos · 946,6 · 0,50 | Inscribirse en la central virtual y mover lavadora o bombeo fuera de 6–9 p. m. en días de evento |
| SOLAR · Paneles en Techo | `kwh_mes ≥ 195`, `diurna_pct ≥ 30` y sin inyección | kWh = mín(kwh_mes − 130; kwh_mes · diurna_pct/100; 3,0 · 30 · 4,0), igual en los 3 escenarios · W = 0 | Instalar paneles para cubrir el consumo diurno que paga a tarifa plena |
| SOLAR_BATERIAS · Paneles + Baterías | `kwh_mes ≥ 195`, `e_punta_pct ≥ 20`, `sp ≥ 60` y sin inyección | kWh = como SOLAR · W = 1.000 · mín(kw_20h; 5,0 / 3) | Paneles con batería que descarga entre 6 y 9 p. m. |
| PREPAGO · Energía Prepago | (`p_mora ≥ p_rojo` o `cv_factura ≥ 0,35`) y sin inyección | kWh = s_e · kwh_mes (s: 0,07/0,10/0,14) · W = 1.000 · s_e · kw_20h | Pagar por adelantado para controlar el gasto mes a mes; es una herramienta de control, no una vía para salir del programa CREG |

Salvo en Corrección Reactiva y Central Virtual, COP = kWh × tarifa.

Reglas:
1. Si se disparan SOLAR y SOLAR_BATERIAS, queda solo SOLAR_BATERIAS.
2. **Prioridad:** orden descendente por (kWh base × 5 meses, W base, COP base). Se toman hasta 3, sin repetir `(codigo, subproducto)`.
3. **Sin disparadores:** EFICIENCIA, con la señal «Diagnóstico preventivo (sin señal dominante)».
4. **Impacto incremental**, por escenario y en orden de prioridad. Se parte de `kwh_rest = kwh_mes`, `perm_rest = perm_mes` y `kw20_rest = kw_20h`:
   - EFICIENCIA y PREPAGO: kWh = s · kwh_rest; W = 1.000 · s · kw20_rest.
   - Recambio: kWh = mín(f · perm_rest; máx(0; perm_rest − perm_mes / b_ratio)); W = 1.000 · kWh / 720; `perm_rest −= kWh`.
   - SOLAR y SOLAR_BATERIAS: kWh = mín(independiente; kwh_rest); W = mín(independiente; 1.000 · kw20_rest).
   - Corrección Reactiva y Central Virtual: igual que el independiente.
   - Después de cada acción estructural: `kwh_rest −= kWh` y `kw20_rest −= W / 1.000`. COP = kWh incremental × tarifa.
5. `senal.texto` según la métrica:

| Métrica | Plantilla |
|---|---|
| `b_ratio` | «Consumo permanente {(b−1)·100:.0f} % sobre la mediana de su segmento ({w:.0f} W vs. {ref:.0f} W)» |
| `motores_rel` | «Consumo de motores {(m−1)·100:.0f} % sobre la mediana de su segmento» |
| `reactiva_cop_12m` | «Cobro por energía reactiva de ${cop:,.0f} en los últimos 12 meses» (o «{x:.0f} % de las horas con reactiva en exceso») |
| `f_flex_pct` | «{F:.0f} % de su consumo de 6–9 p. m. son motores desplazables ({kw·1000:.0f} W)» |
| `kwh_mes` (Solar) | «{kwh:.0f} kWh/mes, {kwh−130:.0f} sobre el bloque subsidiado; {d:.0f} % de día» |
| `kwh_mes` (Baterías) | «{kwh:.0f} kWh/mes, {kwh−130:.0f} sobre el bloque subsidiado; {E:.0f} % entre 6 y 9 p. m.» |
| `p_mora` / `cv_factura` | «P(mora) de {p:.2f}» / «Facturas volátiles (CV {cv:.2f})» |

### 7.10 KPIs del Pilar 5 (`kpis.py` → `contract.reglas.kpis_bloque`)
Para cada escenario e (adopción a_e, respuesta r_e), sobre la muestra de 22:
- **GWh:** `gwh_ahorrados = Σ_i Σ_{k estructural} kwh_mes(i,k,e) · 5 · a_e / 10⁶`.
- **MW estructurales:** `mw_estructurales = Σ_i Σ_{k estructural} w_20h(i,k,e) · a_e / 10⁶`.
- **Central virtual:**
  - `mw_evento_vpp = reglas.mw_evento(hogares con Central Virtual en su plan, a_e, r_e)`
  - `mwh_evento_vpp = mw · 3`
  - `valor_evento_vpp_cop = mwh · 1.000 · 946,6`
- **Clientes en riesgo:** `clientes_en_riesgo_n` = hogares con `reglas.en_riesgo(p_mora, reglas.delta_f(delta_f_recargo, alza_base))`; `pct = 100 · n / 22`. Es igual en los 3 escenarios.
- **Cartera expuesta:** `cartera_expuesta_cop = Σ_i p_mora_i · reglas.factura_proyectada(factura_ref_i, alza_base, recargo_i)`.
- **Equivalencias:** `horas_demanda_nacional = gwh · 24 / 262`; `dias_termica = gwh / 100`.
- **Escalas:** `por_100k` y `universo_epm` escalan solo las magnitudes extensivas de `muestra_22` con `reglas.escalar(...)`, manteniendo invariante `clientes_en_riesgo_pct`.
- **Sensibilidades (respetando sufijo `_pct` en escala 0–100):**
  - `sensibilidad_alza`: `alza_pct` de `0.0` a `40.0` cada `2.5` (17 puntos), pasando `alza = alza_pct / 100.0` a `reglas.delta_f` y `reglas.factura_proyectada`.
  - `sensibilidad_vpp`: `participacion_pct` de `0` a `100` cada `5` × `respuesta` (`bajo`/`base`/`alto`, 63 filas), pasando `participacion = participacion_pct / 100.0` a `reglas.mw_evento`.
- **Aporte por producto:** por `(codigo, subproducto)`, los hogares que lo tienen en su plan y `gwh_por_100k` / `mw_por_100k` por escenario. Los MW son estructurales o por evento según `tipo_impacto`.

### 7.11 Export (`export.py`)
1. Construye los modelos de `contract.schemas` y escribe los 5 archivos de datos. Al final escribe `manifest.json` con los sha256. Redondeo según §6.1.
2. Con `modo = real`: escribe en una carpeta temporal, ejecuta `contract.validate` (A + B + C) y reemplaza `artifacts/real/` solo si todo pasa.
3. Con `--parcial` (opcional, sin mezclar con mocks sintéticos): si se ejecuta antes de cerrar `logistica_l2`, calcula los 22 hogares reales usando `regla_base` como respaldo en `mora.py`, marca `modo = parcial` en `manifest.json` y valida A + B + C (cero mezcla de clusters reales con `generar_mock`).

### 7.12 Notebook maestro (`notebooks/ICE_Meta_pipeline.ipynb`)
- Importa `icemeta` y `contract`; no reimplementa fórmulas.
- Solo muestra salidas agregadas (§4.5). Las figuras se hacen con matplotlib y se guardan en `reports/figures/*.png`.
- Antes de cada commit: «Restart & Run All» sin errores en menos de 5 min.

| # | Sección | Criterio |
|---|---|---|
| 0 | Portada y cómo reproducir | Presentación |
| 1 | Datos y calidad: deduplicación ×3, sumas vs. `payment_value`, 0 % huecos, cobertura | Rigor |
| 2 | Conciliación AMI vs. factura | Rigor |
| 3 | Perfiles y segmentos frente a la curva del reto | Correlaciones · Creatividad |
| 4 | NILM: cierre y curvas por capa | Rigor · Creatividad |
| 5 | Consumo de referencia: backtest | Rigor |
| 6 | Meta CREG: piso 130,0, proyección y R | Impacto |
| 7 | Salud de pago: etiquetas, AUC LOGO con IC vs. regla, Brier, calibración, corte temporal | Rigor |
| 8 | ICE: fórmula, anclas, tabla y Spearman | Rigor |
| 9 | Recomendador con un hogar de ejemplo | Impacto · Creatividad |
| 10 | Pilar 5: GWh, MW, clientes en riesgo, sensibilidades y escalamiento por 100.000 | Impacto · Escalabilidad |
| 11 | Export y validación del contrato | Escalabilidad |

---

## 8. Dashboard (`dashboard/`)

### 8.1 Carga, modos y estado
- **Arranque:** `streamlit run dashboard/app.py` desde la raíz. `app.py` agrega la raíz del repositorio a `sys.path` y carga `.env`. Nunca importa `icemeta`.
- **Carga:** `carga.cargar(modo) -> Artefactos`, con `@st.cache_data`. Lee los 6 archivos y los valida con `contract.schemas` (bloque A).
- **Modos (`ICE_DATA_MODE`):**
  - `real`: exige `artifacts/real/` y muestra un error visible si falla.
  - `mock`: usa `artifacts/mock/`.
  - `auto`: usa `real` si `artifacts/real/manifest.json` existe y valida; si no, `mock`.
- **Franjas:**
  - `mock` → franja amarilla fija «DATOS SINTÉTICOS — no usar para el video».
  - `parcial` → franja «Corte preliminar: salud de pago con `regla_base` (modelo logístico pendiente)».
- **Estado de sesión (`st.session_state`):** `alza_pct` (`20.0`, en escala 0–40; al invocar `contract.reglas` siempre se convierte con `alza = alza_pct / 100.0`), `escala` (`por_100k`), `escenario` (`base`) y `hogar`.
- **Hogar inicial de la Ficha:** `?hogar=` en la URL; si no hay, `ICE_DEMO_HOGAR`; si no, el hogar rojo cuyo plan suma más kWh base.

### 8.2 Diseño general
- `layout="wide"`.
- **Barra lateral:**
  - insignia de modo;
  - selector de escala, con `por_100k` marcado como «indicador principal»;
  - selector de escenario;
  - expander «Supuestos y parámetros»: `manifest.parametros` con las notas de anclas y universo, y `advertencias`;
  - fecha de generación y `git_sha`.
- **Navegación,** en este orden: 1 Impacto El Niño · 2 Tabla del ICE · 3 Ficha por cliente · 4 Segmentos y rigor.

### 8.3 Vista 1 · Impacto El Niño
a. **Cuatro tiles** (escala y escenario de la sesión):
   - GWh ahorrados, con subtítulo en horas de demanda nacional;
   - MW estructurales a las 8 p. m.;
   - MW por evento de la central virtual;
   - clientes en riesgo (n y %) con la cartera expuesta.

b. **Simulador «Pico Cero EPM (Central Virtual)»:**
   - `select_slider` de participación 0–100 % cada 5 (inicial = `int(round(adopcion[escenario] × 100))`) y radio de respuesta bajo/base/alto;
   - busca en `sensibilidad_vpp` y muestra MW, MWh (× 3 h) y COP por evento, por 100.000 hogares y en la muestra.

c. **Riesgo tarifario:**
   - `select_slider` de alza 0–40 % cada 2,5 (inicial 20 %), con el subtítulo exacto *«Escenario editable de estrés tarifario (supuesto de simulación, no cifra oficial)»*;
   - línea de `sensibilidad_alza` con marcador en el valor elegido;
   - tiles de n, % y cartera: n y cartera escalados con `reglas.escalar` (n con `es_conteo=True`); el % no se escala.

d. **Aporte por producto:** barras horizontales de `gwh_por_100k` y `mw_por_100k` del escenario, etiquetadas con `nombre_display`.

### 8.4 Vista 2 · Tabla del ICE
a. **Tabla de 22 filas**, ordenada por ICE descendente:
   - columnas: id, segmento, ICE (barra 0–100), CB, PF, MM, SP, semáforo (🟢🟡🔴 + motivo), R, P(mora), ΔF, usos % (4), kW flexibles y productos (`nombre_display`);
   - botón de descarga de `ice_tabla.csv` tal cual (es el entregable, en escenario base).

b. **Recálculo con el alza de la sesión:** ΔF y los semáforos de pago y final se recalculan con `reglas` pasando `alza = st.session_state["alza_pct"] / 100.0`. Si `alza_pct` no es `20.0`, aparece «semáforo recalculado para un alza de X %».

c. **Filtros** por segmento, color y producto. Al seleccionar una fila se abre la Ficha (`?hogar=`).

### 8.5 Vista 3 · Ficha por cliente
a. **Selector de hogar** sincronizado con `?hogar=`.

b. **Cabecera:** ICE y ranking, segmento y tercil, y semáforo final con su motivo.

c. **Curva de 24 h:**
   - áreas apiladas de las 4 capas y línea del total;
   - inyección, si existe;
   - puntos de la referencia del reto (4 h: 0,12; 20 h: 0,30);
   - franja sombreada entre 18 y 21 h.

d. **Meta frente a proyección:** gráfico de bala con bandas de 90 % y 110 %, marcas del observado dic–ene y de la proyección, y R. Si la meta no aplica: «N/A meta (autogenerador con créditos de energía)».

e. **Plan:** hasta 3 tarjetas con `nombre_display`, señal, acción, kWh/mes, COP/mes y W a las 8 p. m. (base, con el rango bajo–alto en letra pequeña). Insignia «por evento» si `tipo_impacto = evento`.

f. **Riesgo:** P(mora) de la etiqueta activa (la alternativa en gris), ΔF con el alza de la sesión, recargo proyectado y «en riesgo: sí/no».

g. **Central virtual:** kW en la ventana, kW flexibles y W por evento (base).

h. **Calidad:** `cobertura_18m_pct`, `huecos_internos_pct` (0,0 %), error de conciliación y cierre NILM ✓.

### 8.6 Vista 4 · Segmentos y rigor (recortable, §10)
- Curvas de 24 h por segmento frente a la referencia; arquetipos en múltiplos pequeños.
- Mapa de calor mes × hora y curvas laboral / no laboral del portafolio; matriz de Spearman.
- Tarjetas de `validacion.json`:
  - AUC LOGO con IC 95 % frente a la regla base, Brier y AUC temporal;
  - silueta y ARI;
  - CV(RMSE) de la línea base;
  - cierre NILM y conciliación;
  - Spearman de robustez.

### 8.7 Estilo
- `.streamlit/config.toml`: tema claro con color primario `#0F766E`.
- Paleta en `estilo.py`:

  | Elemento | Color |
  |---|---|
  | Permanente | `#4C78A8` |
  | Alta potencia | `#E45756` |
  | Motores | `#F58518` |
  | Resto | `#72B7B2` |
  | Inyección | `#54A24B` |
  | Semáforo verde / amarillo / rojo | `#2E7D32` / `#F9A825` / `#C62828` |
  | Referencia del reto | `#6B7280` |

- Una sola plantilla Plotly para todo.
- Sin logotipos de EPM ni de terceros.

### 8.8 Robustez y pruebas
- Cada vista expone `render(artefactos)` y va envuelta en un manejo de error que muestra `st.error` sin tumbar la app.
- Sin llamadas de red. Meta: menos de 1 s por interacción.
- `tests/test_dashboard_smoke.py`:
  - `AppTest.from_file("dashboard/app.py")` y `AppTest.from_function` para cada `render`, con mock (y con real si existe), sin excepciones;
  - prueba estática: ningún archivo de `dashboard/` contiene `icemeta` ni `data/`.

---

## 9. Entrega, README, foro y formulario

### 9.1 `python -m entrega.build_entrega`
- Lee solo `artifacts/real/` y falla si `modo ≠ real`. Con `--modo mock` escribe en una carpeta temporal que no se commitea.
- **`entrega/ICE_Meta_resultados.xlsx`** (≤ 4 MB), con hojas:
  - `Tabla_ICE`;
  - `Fichas`: una fila por recomendación con id, prioridad, `nombre_display`, código, subproducto, señal, acción, kWh/mes, COP/mes y W a las 8 p. m., en base y rango;
  - `KPIs_El_Nino`, `Sensibilidad`, `Supuestos` y `Validacion`.
- **`entrega/FICHAS.md`:** una sección por hogar con semáforo, ICE, meta frente a proyección y tabla del plan.

### 9.2 `README.md`
1. Qué es ICE Meta (gancho de docs/02).
2. Resultados clave desde `kpis_nino.json`, por 100.000 hogares.
3. Video (link público).
4. Cómo reproducir: copiar los 5 CSV y `portafolio.csv` a `data/`, instalar (§4.1), correr `run_all` y abrir el dashboard.
5. Arquitectura (diagrama de §2).
6. Mapa de entregables (§12.1).
7. Datos y confidencialidad: qué se publica y qué no.
8. Uso de IA y licencias:
   - Claude Code como asistente de programación;
   - tabla librería → licencia, verificada con `pip show`. Lo esperado: pandas, numpy, scipy, scikit-learn y python-dotenv BSD-3; streamlit y pyarrow Apache-2.0; pydantic, plotly, openpyxl y holidays MIT; matplotlib, licencia Matplotlib.
9. Fuentes: solo primarias oficiales (CREG, XM, IDEAM, NOAA, UPME) y artículos académicos.
10. Equipo.

### 9.3 Preguntas al foro (mié 10:00–19:00 / 08:00–17:00)
1. «Para el modelo de mora, ¿cuenta como mora cualquier pago posterior al vencimiento o solo atrasos materiales (p. ej., más de 30 días, facturas vencidas al corte o con intereses de mora)?»
2. «¿Podemos publicar en el repositorio resultados agregados por hogar (ICE, perfil promedio de 24 h por uso y recomendaciones), sin series temporales ni facturas?»
3. «En el programa de la CREG (Res. 101 120 / Circular 348), ¿los kWh sobre el 110 % de la meta se facturan a 1,30 × la tarifa en lugar de la tarifa normal, o se suma un cobro adicional de 1,30 × tarifa?»
4. «¿Cuántos clientes residenciales de energía tiene EPM, para escalar los resultados?»

### 9.4 Formulario y video
- **Nombre** (≤ 120 caracteres): el de docs/02, que tiene 88.
- **Descripción** (≤ 3.000 caracteres): `docs/04_DESCRIPCION_FORMULARIO.md`. Debe decir qué hace la solución, cómo se construyó el ICE y los resultados por 100.000 hogares. Verificar la longitud con `len()`.
- **Video:**
  - ≤ 3 min, con el guion de docs/02 Parte 2;
  - dashboard en modo real, sin franja y con el hogar demo precargado;
  - subido a YouTube como **Público** y verificado en ventana privada.
- **Repositorio:** link público.
- **Adjuntos** (≤ 5, ≤ 4 MB cada uno): `ICE_Meta_resultados.xlsx` + 2 PNG (Vista 1 y Vista 3).

---

## 10. Escalera de recortes

| Control (Chile / COT) | Si… | Se recorta | Dueño |
|---|---|---|---|
| mar 23:00 / 21:00 | ciclos (T1.3) sin terminar | v0.2.0 sale solo con ETL; la conciliación pasa al bloque 2 | Ignacio |
| mié 12:00 / 10:00 | NILM sin cierre validado | alta potencia = 0 (capas: permanente, motores y resto), con advertencia | Ignacio |
| mié 13:00 / 11:00 | vistas 1–3 básicas incompletas | se elimina la Vista 4 (T2.16) | Henry |
| mié 15:00 / 13:00 | mora sin terminar | sin corte temporal; bootstrap de 200 réplicas | Ignacio |
| mié 16:00 / 14:00 | mora aún sin terminar | SP = `regla_base` | Ignacio |
| mié 17:00 / 15:00 | recomendador sin terminar | SOLAR y SOLAR_BATERIAS pasan al roadmap | Ignacio |
| mié 18:00 / 16:00 | línea base sin backtest | `kw_ventana` = promedio observado 18–20 h en días laborables dic–ene; el backtest pasa al roadmap | Ignacio |
| mié 21:00 / 19:00 | v0.3.0 sin publicar | se congela el alcance: solo integración y errores | Ambos |
| jue 01:00 / mié 23:00 | video sin grabar | se graba con lo que esté en `dev` | Henry |
| jue 07:00 / 05:00 | FICHAS.md o deploy pendientes | se omiten (el XLSX y la Vista 3 cubren la ficha) | Henry |
| jue 09:00 / 07:00 | — | congelamiento de código y tag v1.0.0 | Ignacio |
| jue 10:30 / 08:30 | — | video público, repo público y auditoría | Ambos |
| jue 11:00 / 09:00 | — | formulario enviado (cierre real: 12:00 / 10:00) | Ignacio |

**Nunca se recorta:** los 6 entregables, `validar --publicacion`, `auditar-repo`, la franja DATOS SINTÉTICOS ni la regla de datos EPM.

---

## 11. Checklist secuencial

### Fase 0 · Arranque y contrato (mar 1 dic · meta 18:00 / 16:00)
- [x] **T0.1 [Ignacio]** Rama `chore/andamiaje` → PR a `dev`. Commit: `chore: andamiaje, regla de datos y docs de arquitectura`. Incluye:
  - `.gitignore` (§4.3), `.env.example` (§4.2), `.claude/settings.json` (§4.4) y la sección de `CLAUDE.md` (§4.5);
  - `pyproject.toml` y `requirements*.txt` (§4.1);
  - `__init__.py` vacíos en `contract/`, `src/icemeta/`, `dashboard/`, `dashboard/vistas/` y `entrega/`, y `contract/parametros.py` solo con `repo_root()` (§4.2), para que T1.1 lo use desde el inicio; Henry lo completa en T0.5;
  - `.gitkeep` en `artifacts/mock/` y `artifacts/real/`, y la carpeta `tests/`;
  - docs/02 con el parche y docs/03.
- [ ] **T0.2 [Henry]** Revisar y aprobar el PR de T0.1 (≤ 15 min).
- [x] **T0.3 [Ignacio]** Mergear T0.1 en `dev` y actualizar `main` (`dev → main`, cerrando también PR #1 para que Claude Project sincronice `docs/02` y `docs/03` desde hoy); crear `feat/pipeline-ice` desde `dev`; instalar el entorno (§4.1); confirmar con `git status` que `data/` no aparece.
- [ ] **T0.4 [Henry]** Crear `feat/dashboard` desde `dev`; instalar el entorno; verificar `python -c "import icemeta, contract, entrega"`.
- [ ] **T0.5 [Henry]** Completar `contract/parametros.py` sobre el archivo existente de T0.1, conservando `repo_root()`, con §6.2.1 y la tabla de §6.1; y crear `contract/schemas.py` (§6.2–6.7).
- [ ] **T0.6 [Henry]** `contract/reglas.py` (§6.8) + `tests/test_reglas.py`, con casos borde: τ exacto, `mm` nulo, empates en umbrales y combinaciones inválidas.
- [ ] **T0.7 [Henry]** `contract/mock.py` (§6.10); generar y commitear `artifacts/mock/`.
- [ ] **T0.8 [Henry]** `contract/validate.py` (§6.9) + `tests/test_contract.py`: el mock pasa A + B y un mock alterado falla B.2, B.4 y C.2.
- [ ] **T0.9 [Henry]** PR `feat/dashboard → dev`: `feat(contract): contrato v1.0.0, reglas y mocks`.
- [ ] **T0.10 [Ignacio]** Revisar y mergear T0.9; `git merge dev` en `feat/pipeline-ice`.

### Bloque 1 · v0.2.0 (mar 1 dic · meta 23:00 / 21:00)
- [x] **T1.1 [Ignacio]** `config.py` y `run_all.py` con `--hasta` y `--parcial` (§7.0). Puede empezar tras T0.3, en paralelo con la Fase 0.
- [x] **T1.2 [Ignacio]** `etl.py` (§7.1) + `tests/test_pipeline.py`: ratio exacto 3,0 en las 345 facturas (`facturas_ratio_no_3_n == 0`), `pct_facturas_suma_ok >= 70.0`, 0 huecos y 0 duplicados, 32/32 en `dias_mora`. Recalcular el máximo de reactiva por factura (§7.1, punto 14).
- [x] **T1.3 [Ignacio]** `ciclos.py` (§7.2): L* y conciliación.
- [ ] **T1.4 [Henry]** Esqueleto del dashboard (§8.1, §8.2, §8.7): `app.py`, `carga.py`, `estilo.py`, `.streamlit/config.toml`, las 4 vistas en la navegación, franjas y barra lateral.
- [ ] **T1.5 [Henry]** Vista 1 básica: tiles por escala y escenario (§8.3 a).
- [ ] **T1.6 [Henry]** Vista 2 básica: tabla, semáforo y descarga (§8.4 a).
- [ ] **T1.7 [Henry]** Vista 3 básica: selector, cabecera y curva de 24 h (§8.5 a–c).
- [ ] **T1.8 [Henry]** `tests/test_dashboard_smoke.py` (§8.8).
- [ ] **T1.9 [Henry]** PR `feat/dashboard → dev`.
- [ ] **T1.10 [Ignacio]** PR `feat/pipeline-ice → dev` (ETL y ciclos).
- [ ] **T1.11 [Ignacio]** Release **v0.2.0** (PR `dev → main` + tag). Criterio:
  - `pytest` en verde;
  - el dashboard corre con mocks y muestra las vistas 1–3;
  - `python -m icemeta.run_all --hasta ciclos` reporta la conciliación.

### Bloque 2 · v0.3.0 (mié 2 dic · meta 20:00 / 18:00)
- [ ] **T2.1 [Ignacio]** Publicar en el foro las 4 preguntas de §9.3 antes de las 11:00 / 09:00; registrar las respuestas en docs/02 §8 y avisar a Henry.
- [ ] **T2.2 [Ignacio]** `nilm.py` (§7.3) + pruebas de cierre.
- [ ] **T2.3 [Ignacio]** `perfiles.py` (§7.4).
- [ ] **T2.5 [Ignacio]** `linea_base.py` (§7.5).
- [ ] **T2.6 [Ignacio]** `meta_creg.py` (§7.6).
- [ ] **T2.7 [Ignacio]** `mora.py` (§7.7).
- [ ] **T2.8 [Ignacio]** `ice.py` (§7.8).
- [ ] **T2.9 [Ignacio]** `recomendador.py` (§7.9). Confirmar `kwh_por_kwp_dia` con el Atlas de radiación del IDEAM o dejarlo como supuesto en `advertencias`.
- [ ] **T2.10 [Ignacio]** `kpis.py` (§7.10).
- [ ] **T2.4 [Ignacio]** *(Opcional; requiere T2.5, T2.6, la regla base de T2.7 y T2.8–T2.10)* Export preliminar `--parcial` (§7.11, punto 3) con `regla_base` sobre los 22 hogares, para verificar rangos antes de cerrar el modelo logístico.
- [ ] **T2.11 [Ignacio]** Export real completo + `validar artifacts/real --publicacion` + PR: `feat(export): artefactos reales v1`.
- [ ] **T2.12 [Henry]** Vista 1 completa (§8.3).
- [ ] **T2.13 [Henry]** Vista 2 completa (§8.4).
- [ ] **T2.14 [Henry]** Vista 3 completa (§8.5).
- [ ] **T2.15 [Henry]** Pulido visual de ejes, etiquetas y casos borde en Vistas 1–3 sobre `artifacts/mock/` (y corte preliminar de T2.4 si existe).
- [ ] **T2.16 [Henry]** Vista 4 (§8.6), recortable según §10.
- [ ] **T2.17 [Henry]** `entrega/build_entrega.py` (§9.1), probado con mocks.
- [ ] **T2.18 [Henry]** Si el foro cambió un parámetro (T2.1), actualizar `contract/parametros.py` por PR.
- [ ] **T2.19 [Henry]** Integrar los artefactos reales de T2.11; smoke test en modo real.
- [ ] **T2.20 [Ignacio]** Release **v0.3.0**. Criterio:
  - `validar --publicacion` OK con `modo = real`;
  - dashboard en modo real sin franja;
  - `pytest` en verde.

### Bloque 3 · v1.0.0 y entrega (mié 20:00 → jue 11:00 / 09:00)
- [ ] **T3.1 [Henry]** Guion de 3 min (docs/02 Parte 2), en secciones nuevas al final de docs/02 y después del merge de T2.1.
- [ ] **T3.2 [Ignacio]** Notebook maestro (§7.12).
- [ ] **T3.3 [Ignacio]** Elegir el hogar de la demo (regla de §8.1 o el que mejor cuente la historia) y fijar `ICE_DEMO_HOGAR` en `.env.example`.
- [ ] **T3.4 [Ignacio]** `docs/04_DESCRIPCION_FORMULARIO.md` (§9.4).
- [ ] **T3.5 [Ignacio]** `requirements.lock.txt` con `pip freeze`.
- [ ] **T3.6 [Henry]** Generar la entrega real (§9.1).
- [ ] **T3.7 [Henry]** `README.md` (§9.2).
- [ ] **T3.8 [Henry]** Grabar y editar el video (§9.4); subirlo como **Público** y poner el link en el README.
- [ ] **T3.9 [Henry]** PR final a `dev`.
- [ ] **T3.10 [Ignacio]** `python -m contract.validate auditar-repo` OK.
- [ ] **T3.11 [Ignacio]** Release **v1.0.0** (meta jue 09:00 / 07:00).
- [ ] **T3.12 [Ignacio]** Pasar el repositorio a Público; verificar en ventana privada que el README y el notebook se ven y que `data/` no existe.
- [ ] **T3.13 [Henry]** *(Recortable)* Deploy en Streamlit Community Cloud desde `main` con `dashboard/app.py`; link en el README como v1.0.1.
- [ ] **T3.14 [Ignacio]** Enviar el formulario `/plataforma/entrega` (§9.4) antes del jue 11:00 / 09:00 y guardar captura de la confirmación.
- [ ] **T3.15 [Henry]** Verificación cruzada desde ventana privada: video, repo y adjuntos abren.

---

## 12. Trazabilidad

### 12.1 Entregables oficiales (docs/01 §4.A)
| Entregable | Archivos | Tareas | Responsable |
|---|---|---|---|
| 1 · Pitch YouTube | link en README y formulario | T3.1, T3.8, T3.14 | Henry · Ignacio |
| 2 · Tabla del ICE | `artifacts/real/ice_tabla.csv`, Vista 2, hoja `Tabla_ICE` | T2.8, T2.11, T2.13, T3.6 | Ignacio · Henry |
| 3 · Ficha por cliente | `hogares.json`, Vista 3, hoja `Fichas`, `FICHAS.md` | T2.9, T2.14, T3.6 | Ignacio · Henry |
| 4 · Aporte El Niño | `kpis_nino.json`, Vista 1, hoja `KPIs_El_Nino` | T2.10, T2.12, T3.6 | Ignacio · Henry |
| 5 · Notebook reproducible | `notebooks/ICE_Meta_pipeline.ipynb`, `src/icemeta/` | T1.1–T2.11, T3.2 | Ignacio |
| 6 · Dashboard | `dashboard/`, deploy | T1.4–T1.8, T2.12–T2.19, T3.13 | Henry |
| Formulario (4 campos) | `docs/04`, adjuntos | T3.4, T3.6, T3.14 | Ignacio |
| Confidencialidad | `.gitignore`, `.claude/settings.json`, `validate`, `auditar-repo` | T0.1, T0.8, T3.10 | Ignacio · Henry |

### 12.2 Rúbrica
| Criterio | Peso | Evidencia |
|---|---|---|
| Rigor técnico | 25 % | `validacion.json`, tests, `contract.validate`, notebook §1–8, Vista 4 |
| Impacto El Niño | 20 % | `kpis_nino.json` (GWh, MW estructurales y por evento, clientes en riesgo), Vista 1 |
| Creatividad | 15 % | NILM físico, Central Virtual, Recambio Eficiente, réplica de la meta CREG, semáforo no compensatorio |
| Correlaciones y visualizaciones | 15 % | `segmentos.json` (arquetipos, mapa mes × hora, correlaciones), curva de 24 h por uso, Vista 4 |
| Escalabilidad | 15 % | contrato estable, `por_100k`, anclas fijas en producción, `run_all` para N hogares, deploy |
| Presentación | 10 % | video, hogar demo, `?hogar=`, docs/02 Parte 2 |

### 12.3 Promesas de docs/02
| Promesa | Dónde |
|---|---|
| ICE = 0,30·CB + 0,25·PF + 0,20·MM + 0,25·SP | `reglas.ice_total`, §7.8 |
| Semáforo no compensatorio con τ = 25 % | `reglas.semaforo_*`, §6.8 |
| kWh, COP y W a las 8 p. m. por recomendación | `Recomendacion.impacto`, §7.9 |
| Consumo de referencia horario | `linea_base`, §7.5 |
| Meta CREG con piso 130,0 y fallback para 5 hogares | `meta_creg`, §7.6 |
| LOGO + corte temporal + Brier + AUC con bootstrap | `mora`, §7.7 |
| Spearman con 3 juegos de pesos | §7.8; `validacion.ice.robustez` |
| Recambio Eficiente y Central Virtual | §7.9; `nombre_display` |
| MW estructurales y por evento por separado | `kpis_nino`, §7.10 |
| Escalamiento por 100.000 hogares | `reglas.escalar`, `kpis_nino` |
| Conciliación reportada (`L*`, error mediano y ciclos fuera de ±5 %) y cierre NILM 100 % | §7.2, §7.3; `validate` B.4 |
| Datos sin publicar ni interpolar | §4.3–4.5, §7.1; `validate` C y D |
