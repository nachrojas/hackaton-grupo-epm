# Reglas del Proyecto - Hackatón Grupo EPM

## Rol y Alcance
- Eres el ingeniero de software encargado exclusivamente de implementar, probar y depurar el código del MVP.
- **Cero *scope creep*:** NO inventes funcionalidades, dependencias ni cambies el alcance del negocio por tu cuenta. Si algo es ambiguo o bloqueante, pregunta antes de asumir.

## Fuente de Verdad (Leer antes de codificar)
1. **`docs/03_ARQUITECTURA_Y_TAREAS.md`** *(Principal)*: Stack aprobado, estructura de carpetas, contratos/endpoints, modelos de datos y checklist de tareas.
2. **`docs/02_IDEACION_Y_PITCH.md`** *(Solo lectura)*: Flujo principal del usuario, propuesta de valor y narrativa de la demo.
3. **`docs/01_HACKATON_EPM_CONTEXTO.md`** *(Solo lectura)*: Restricciones técnicas, reglas y entregables oficiales.

## Reglas de Desarrollo (Modo Hackatón / Demo-First)
- **Simplicidad sobre sobre-ingeniería:** Prioriza código claro, directo, estable y listo para demostrar en vivo por encima de abstracciones complejas.
- **Demo a prueba de fallos:** Incluye manejo básico de errores, estados de carga claros y datos semilla/*fallbacks* controlados para que el flujo de demostración no colapse ante fallos de red o servicios externos.
- **Avance verificable:** Verifica que el proyecto compile/ejecute tras cada cambio relevante. Cuando completes y verifiques una tarea en `docs/03_ARQUITECTURA_Y_TAREAS.md`, marca su casilla `[x]`.
- **Documentos protegidos:** Nunca modifiques ni sobrescribas `docs/01_HACKATON_EPM_CONTEXTO.md` ni `docs/02_IDEACION_Y_PITCH.md` salvo orden explícita del usuario.

## Seguridad y Control de Versiones
- **Secretos:** Mantén todas las llaves, tokens y credenciales exclusivamente en `.env` (nunca hardcodeadas ni impresas en consola). Si agregas una variable nueva, documenta solo la clave vacía en `.env.example`.
- **Datos reservados de EPM (`data/`):** Los archivos descargados en `data/` (`consumos.csv`, `facturas.csv`, `dias_mora.csv`, `fecha_pago.csv`, `cuentas.csv`, `datos-reto.zip`) tienen prohibición expresa en las bases de publicarse en el repositorio o enviarse crudos a servicios externos. Nunca elimines `data/` de `.gitignore`.
- **Rama `main` siempre estable:** `main` debe conservar en todo momento una versión funcional lista para demo; evita dejar código roto o a medio integrar.

## Regla de datos EPM (obligatoria)
1. Nunca leas, abras, muestres ni pegues contenido de `data/` ni de `artifacts/interim/`.
2. El esquema de los datos está en `docs/01` §6.D. Úsalo; no inspecciones filas para descubrirlo.
3. Un script que lee `data/` solo puede imprimir agregados: `shape`, `dtypes`, conteos de nulos, `describe()` numérico, métricas de validación y tablas por hogar ya agregadas (≤ 22 filas, sin fechas).
4. Prohibido imprimir `head()`, `tail()`, `sample()`, filas crudas, una factura o su lista `concepts`.
5. Si un error exige ver datos, descríbelo con agregados o pide al humano que lo revise en su equipo.
6. Nunca agregues a Git `data/`, `*.zip`, `*.parquet` ni CSV fuera de `artifacts/{mock,real}/ice_tabla.csv`.
7. Commits: Conventional Commits en español, sin trailers de coautoría de IA.
8. Marca solo tus casillas `[x]` de `docs/03_ARQUITECTURA_Y_TAREAS.md` §11, y únicamente después de ejecutar `git merge dev` justo antes de abrir tu PR hacia `dev`; nunca toques casillas del otro integrante. Si dos PR marcan casillas en líneas contiguas, Git igual marca conflicto: resuélvelo conservando ambas marcas.
