# Base de Conocimiento Oficial — Hackatón Innóvate Grupo EPM 2026

> **Documento maestro de contexto (`docs/01_HACKATON_EPM_CONTEXTO.md`)**
> Extraído íntegramente del portal oficial (`https://hackatoninnovate-grupoepm.vercel.app/`), de las vistas autenticadas (`/plataforma/inicio`, `/plataforma/entrega`, `/plataforma/datos`, `/plataforma/foro`) y de los documentos oficiales (`terminos-y-condiciones-hackaton-2026.pdf`, `diccionario-datos.pdf` y `portafolio.csv`).

---

## 1. Resumen Ejecutivo y Objetivo de la Hackatón

- **Nombre oficial del evento:** Hackatón Innóvate · Grupo EPM 2026 (*Hackatón 2026: Analítica del Comportamiento Energético del Cliente — Inteligencia energética del hogar*).
- **Lema institucional:** *"Generando proyectos útiles para la sociedad"*.
- **Organizador:** Grupo EPM / Fundación EPM (Colombia).
- **Países participantes:** Panamá, Chile, Colombia, Guatemala y El Salvador.
- **Problemática general y contexto energético:**
  - En Colombia, cuando llega el **fenómeno de El Niño**, llueve menos y bajan los niveles de los embalses hidroeléctricos.
  - Esto hace que producir energía cueste más y aumente la presión sobre el valor de la tarifa eléctrica para los usuarios y sobre el recurso hídrico.
  - Según la curva horaria promedio de referencia del reto, un hogar típico presenta un **valle de consumo a las 4:00 a. m. (0,12 kWh)** y un **pico de consumo a las 8:00 p. m. (0,30 kWh)**.
- **Propósito central:** Utilizar datos reales anonimizados de medición inteligente (AMI), facturación y pagos de hogares para diseñar un **Índice de Comportamiento Energético (ICE)** que analice cómo y cuándo consume energía cada hogar, lea señales de usos finales, identifique oportunidades de mejora, evalúe salud de pago, recomiende ofertas de valor del portafolio EPM y cuantifique el ahorro energético que mitiga los impactos del fenómeno de El Niño.
- **Objetivos oficiales (según Sección 3 de Términos y Condiciones):**
  1. **Fomentar la innovación en el sector energético:** Desarrollar soluciones que mejoren el conocimiento del cliente y la oferta de valor de EPM.
  2. **Impulsar el uso de datos y analítica avanzada:** Emplear bases de datos anonimizadas para construir un índice de comportamiento energético con datos AMI, facturación y pago.
  3. **Desarrollar habilidades técnicas y de investigación:** Fortalecer competencias en análisis de series de tiempo, segmentación, construcción de indicadores, analítica de negocio y visualización.
  4. **Promover el trabajo interdisciplinario:** Incentivar la colaboración entre estudiantes de distintas áreas del conocimiento.
  5. **Generar soluciones aplicables:** Proponer metodologías y herramientas que puedan ser implementadas por EPM para perfilar a sus clientes y recomendarles ofertas de valor.

---

## 2. Retos / Desafíos / Tracks

La hackatón tiene **un único reto integral** compuesto por **5 pilares obligatorios** y **1 módulo opcional de profundización (NILM)**:

### Reto Único 2026 · EPM (Colombia): Inteligencia energética del hogar
> *"Diseña un Índice de Comportamiento Energético (ICE) que analice cómo y cuándo consume energía cada hogar, lea las señales que revelan en qué la utiliza, identifique oportunidades de mejora y recomiende las ofertas de valor más adecuadas para el cliente y EPM, estimando cuánta energía pueden ahorrar los clientes para ayudar a proteger el recurso hídrico, afectado por el fenómeno de El Niño. Trabajarás con datos reales de hogares: consumo horario de medidores inteligentes, facturas y pagos."*

#### Pilar 1 — Perfiles de consumo *(Modelo No Supervisado)*
- **Pregunta clave:** ¿Cómo y cuándo consume energía cada hogar, y qué señales revelan en qué la utiliza?
- **Alcance:** Encontrar patrones horarios/estacionales, estimar el **consumo permanente (carga base)** y detectar las señales de los **principales usos** del hogar mediante un **modelo no supervisado**, definiendo además segmentos energéticos de hogares.
- **Definición oficial de «usos»:** Categorías de consumo del hogar:
  1. Consumo permanente (nevera y aparatos en espera / *standby*).
  2. Iluminación y TV.
  3. Aparatos de alta potencia (ej. ducha eléctrica).
  4. Motores (ej. lavadora y otros equipos con energía reactiva).
  5. Autogeneración / paneles solares (inyección a la red).

#### Pilar 2 — Salud de pago *(Modelo Supervisado)*
- **Pregunta clave:** ¿Cuál es la probabilidad de que un hogar incurra en mora?
- **Alcance:** Construir un **modelo supervisado** que estime el riesgo o probabilidad de mora por hogar a partir de su historial de facturación, pagos, conceptos cobrados (ej. intereses de mora, subsidios/contribución) y días de mora.

#### Pilar 3 — Índice de Comportamiento Energético (ICE)
- **Alcance:** Construir un **puntaje de 0 a 100 por hogar**, compuesto por **subíndices interpretables** y **pesos justificados**, acompañado del segmento energético asignado a cada cliente (`H01` a `H22`).

#### Pilar 4 — Portafolio sugerido *(Sistema de Recomendación Justificado con Datos)*
- **Alcance:** Recomendar **hasta tres (3) productos priorizados por hogar** (ordenados por prioridad 1, 2 y 3) y justificar cada recomendación con datos concretos del hogar, destacando la señal de consumo o comportamiento de pago que origina cada oportunidad y cuantificando el impacto en **kWh** y **pesos colombianos (COP)**.
- **Catálogo oficial de productos de EPM (`portafolio.csv`):**

| Código (`codigo`) | Producto (`producto`) | Descripción oficial (`que_es`) |
|---|---|---|
| `EFICIENCIA` | Eficiencia energética (diagnóstico energético profundo) | Visita técnica que identifica dónde se pierde energía en el hogar y qué cambiar para consumir menos. |
| `SOLAR` | Solar | Paneles en el techo para que el hogar genere su propia energía. |
| `SOLAR_COMUNITARIA` | Solar comunitaria (VPP) | Participar en una planta solar virtual o en programas de respuesta de la demanda, sin instalar nada en casa. |
| `SOLAR_BATERIAS` | Solar + Baterías | Paneles con almacenamiento para usar la energía generada en otros momentos del día. |
| `EPM_A_TU_PUERTA` | EPM a tu puerta | Servicios técnicos para el hogar: instalación, reparación y mantenimiento de electro y gasodomésticos; reparación de redes internas de agua, gas y energía; y asistencias contra imprevistos 24/7 por suscripción. |
| `PREPAGO` | Energía prepago | Pagar la energía por adelantado y controlar el gasto. |

- **Apertura a nuevos negocios:** La plataforma indica explícitamente: *"¿Se te ocurre otro producto? También puedes proponer nuevos negocios que EPM podría ofrecer a los hogares, siempre que los justifiques con los datos."*

#### Pilar 5 — Estrategia ante el fenómeno de El Niño
- **Alcance:** Formular un plan de acción por hogar con cifras cuantificadas y estimar el aporte agregado de los clientes hacia EPM (y proyección escalable), reportando obligatoriamente:
  1. **MW evitados en punta** (reducción de demanda en horas pico).
  2. **GWh ahorrados** (energía total ahorrada para proteger embalses).
  3. **Clientes en riesgo por alza tarifaria** (hogares vulnerables ante incrementos de tarifa + riesgo de mora).

#### Módulo Opcional ("Para ir más allá") — NILM (Monitoreo No Intrusivo de Cargas)
- **Qué es según la guía oficial:** Analizar la lectura del medidor general de la vivienda para inferir qué tipo de uso está detrás del consumo, sin instalar sensores dentro del hogar.
- **Huellas en los datos sugeridas oficialmente por EPM:**
  - **Nevera y aparatos en espera:** Consumo pequeño y constante, día y noche (la carga base).
  - **Ducha eléctrica y aparatos potentes:** Picos muy altos y cortos.
  - **Lavadora y otros motores:** Energía reactiva alta.
  - **Iluminación y TV:** Aumento moderado en la noche.
  - **Paneles solares:** Energía que sale de la casa hacia la red (`injec > 0`) en horas de sol.
- **Reglas oficiales sobre NILM:**
  - **Es opcional:** Suma puntos en *Rigor técnico* (25 %) y en *Creatividad e innovación* (15 %), y **no resta** a quien no lo use.
  - **Son señales, no certezas:** Los datos horarios permiten inferir categorías de uso, pero no identificar aparatos específicos ni marcas.
  - **No hay datos etiquetados por aparato:** Se valora la **coherencia física/matemática** (que las señales estimadas sean consistentes con el consumo total horario/mensual) y cuánto mejora las recomendaciones del portafolio.

---

## 3. Cronograma e Hitos Clave

> **Zona horaria oficial:** Hora de Colombia (**COT / UTC-5**), confirmada explícitamente en `/plataforma/inicio`.
> **Nota sobre versión vigente:** El PDF preliminar de Términos y Condiciones menciona en algunos párrafos del 1 al 3 de diciembre (27 horas / 57 horas calendario), pero su Sección 8 establece que *el cronograma operativo vigente es el comunicado en los canales oficiales*. El calendario operativo activo en la plataforma oficial abarca del **martes 1 al viernes 4 de diciembre de 2026**:

| Día y Fecha | Horario (Hora Colombia, UTC-5) | Hito / Actividad | Modalidad / Canal |
|---|---|---|---|
| **Viernes 27 nov 2026** | Cierre del día | Cierre del registro de inscripción | Formulario oficial |
| **Martes 1 dic 2026** | 8:00 a. m. | Habilitación de descarga de datos (`datos-reto.zip`) | `/plataforma/datos` |
| **Martes 1 dic 2026** | 8:00 – 8:10 a. m. | Bienvenida y saludo inicial (Inauguración) | Híbrido (Edificio EPM / Microsoft Teams) |
| **Martes 1 dic 2026** | 8:10 – 8:25 a. m. | Presentación de los jurados | Microsoft Teams |
| **Martes 1 dic 2026** | 8:25 – 8:45 a. m. | Reglas y condiciones de participación | Microsoft Teams |
| **Martes 1 dic 2026** | 8:45 – 9:45 a. m. | Presentación y explicación del reto | Microsoft Teams |
| **Martes 1 dic 2026** | 9:45 – 9:55 a. m. | Preguntas y respuestas | Microsoft Teams |
| **Martes 1 dic 2026** | 9:55 – 10:00 a. m. | Cierre y lanzamiento oficial | Microsoft Teams |
| **Miércoles 2 dic 2026** | 8:00 a. m. – 5:00 p. m. | **Preguntas y respuestas con los jurados** (visible para todos los equipos) | Virtual en `/plataforma/foro` |
| **Miércoles 2 dic 2026** | Todo el día | Trabajo autónomo de los equipos (sin exigencia de conexión permanente) | Virtual |
| **Jueves 3 dic 2026** | **10:00 a. m. (LÍMITE ESTRICTO)** | **Cierre de la Primera Entrega** (formulario + link YouTube 3 min + repo + adjuntos opcionales) | `/plataforma/entrega` |
| **Jueves 3 dic 2026** | **4:00 p. m.** | **Anuncio de los 10 equipos finalistas** | Plataforma / Correo oficial |
| **Viernes 4 dic 2026** | **2:00 – 3:00 p. m.** | **Gran Final:** Presentación en vivo de los 10 finalistas (3 min por equipo + preguntas) | Presencial (Edificio Inteligente EPM, Medellín) y virtual por Microsoft Teams |
| **Viernes 4 dic 2026** | 3:00 – 3:10 p. m. | Deliberación del jurado | Comité evaluador |
| **Viernes 4 dic 2026** | **3:20 p. m.** | **Anuncio del equipo ganador** | Edificio Inteligente EPM / Microsoft Teams |

---

## 4. Entregables Obligatorios

### A. Los 6 artefactos exigidos por el reto
1. **Pitch en YouTube (3 minutos máx.):**
   - Entrega del enlace el **jueves 3 de diciembre antes de las 10:00 a. m. (hora Colombia)**.
   - **Regla crítica de visibilidad:** *"El video debe ser público para que los jurados puedan verlo: si está privado, se tomará como no entregado."*
2. **Tabla del ICE:**
   - Puntaje ICE (`0` a `100`), subíndices, usos finales estimados y segmento energético por cada uno de los 22 hogares (`H01` … `H22`).
3. **Ficha por cliente:**
   - Oportunidades de mejora según las señales de uso del hogar y portafolio sugerido (hasta 3 productos priorizados), **cuantificados en kWh y pesos (COP)**.
4. **Aporte ante el fenómeno de El Niño:**
   - Cuantificación explícita de: **MW evitados en punta**, **GWh ahorrados** y **clientes en riesgo por alza tarifaria**.
5. **Notebook / Script reproducible:**
   - Pipeline completo y reproducible de ETL, ingeniería de variables (*features*), modelos (no supervisado de perfiles/usos + supervisado de mora) y *scoring* del ICE.
6. **Dashboard o reporte:**
   - Interfaz visual o reporte interactivo con los resultados consolidados, listo para mostrar en el pitch y en la presentación final.

### B. Especificación exacta del canal oficial de envío (`/plataforma/entrega`)
- **Ventana de edición:** Abierta hasta el **jueves 3 de diciembre a las 10:00 a. m. (COT)**. Se puede guardar y editar todas las veces necesarias antes de la hora de cierre.
- **Campos obligatorios del formulario (`4/4`):**
  1. **Nombre de tu solución** (`name="nombre"`, obligatorio, máx. **120 caracteres**).
  2. **Descripción de tu solución** (`name="descripcion"`, obligatorio, máx. **3.000 caracteres**) — *Qué hace, cómo construiste el ICE y qué resultados obtuviste*.
  3. **Link de YouTube** (`name="youtube"`, tipo URL, obligatorio, máx. **300 caracteres**, ej. `https://youtu.be/...`) — *Video público de 3 minutos*.
  4. **Link del repositorio** (`name="repositorio"`, tipo URL, obligatorio, máx. **300 caracteres**, ej. `https://github.com/...`) — *GitHub, GitLab u otro; **debe ser accesible para los jurados** al momento de cerrar la entrega (cambiar de Private a Public antes de las 10:00 a. m. del jueves 3 dic, verificando que NO contenga los archivos CSV de datos crudos)*.
- **Documentos adicionales (opcional):**
  - Hasta **5 archivos** de máximo **4 MB cada uno**.
  - Formatos aceptados: `.pdf`, `.pptx`, `.docx`, `.xlsx`, `.zip`, `.png`, `.jpg`, `.jpeg` (ideal para adjuntar presentación ejecutiva, tabla del ICE en Excel/CSV derivado o reporte resumen).

---

## 5. Criterios y Rúbrica de Evaluación

### A. Mecánica de selección y calificación
1. **Fase 1 (Filtro a Finalistas):** Todos los equipos entregan su pitch de 3 minutos en YouTube + repositorio + formulario antes del jueves 3 dic a las 10:00 a. m. El jurado evalúa y selecciona a los **10 equipos finalistas** (anuncio: jueves 3 dic, 4:00 p. m.).
2. **Fase 2 (Gran Final):** Los 10 finalistas exponen en vivo (3 minutos de presentación mostrando metodología, resultados y visualizaciones + preguntas del jurado).
3. **Escala cuantitativa oficial:** Cada criterio se califica de **1,0 a 5,0 en pasos de 0,5**, ponderado según los pesos oficiales publicados en `/plataforma/inicio`.

### B. Tabla de ponderaciones oficiales (100 %)

| Criterio | Peso | Descripción oficial exacta (`/plataforma/inicio`) |
|---|---:|---|
| **1. Rigor técnico** | **25 %** | Qué tan sólido es el trabajo con los datos: su limpieza y preparación, la elección y validación del modelo, y si el ICE y las predicciones son coherentes y reproducibles. Si estima señales de los usos del hogar, que sean coherentes con el consumo total. |
| **2. Impacto ante el fenómeno de El Niño** | **20 %** | Cuánto ayuda la solución a enfrentar el fenómeno de El Niño: si cuantifica el ahorro (kWh, MW en punta, GWh) y si sus recomendaciones son útiles para los hogares y para EPM. *(Nota: en la pág. 9 del PDF de T&C figura por errata de plantilla "gestión de pérdidas de gas"; rige el criterio oficial del portal sobre El Niño).* |
| **3. Creatividad e innovación** | **15 %** | Qué tan original es la propuesta frente a soluciones conocidas y si su enfoque, sus variables o su forma de segmentar los hogares aportan una mirada nueva al reto (por ejemplo, leer señales de los usos del hogar). |
| **4. Correlaciones y visualizaciones** | **15 %** | Si encuentra relaciones relevantes en los datos (por ejemplo, consumo por hora, temporada o tipo de hogar) y las muestra en gráficos claros que se entienden sin explicación extra. |
| **5. Escalabilidad y aplicabilidad** | **15 %** | Qué tan viable es llevar la solución a la realidad: si podría aplicarse a muchos más hogares con los datos y recursos disponibles, y qué se necesitaría para implementarla. |
| **6. Presentación** | **10 %** | Si el pitch explica de forma clara y ordenada el problema, la solución y los resultados, aprovecha bien el tiempo y responde con seguridad las preguntas del jurado. |

### C. Perfil del Jurado Evaluador (para alinear enfoque técnico y de negocio)
1. **Carlos Enrique Vélez Restrepo (EPM):** Ingeniero mecánico (Universidad EAFIT) y MBA con énfasis en Finanzas (Southern New Hampshire University). Ejecutivo sénior con más de 32 años de experiencia, más de 23 en el sector de servicios públicos. *(Foco esperado: viabilidad financiera, impacto tarifario/recaudo, visión ejecutiva de servicios públicos).*
2. **Karly Mariana Velásquez Acosta (EPM):** Ingeniera informática en formación, experta en ciencia de datos y desarrollo de soluciones tecnológicas. Ganadora de Innóvate EPM 2025 y Colombia 4.0 Google. *(Foco esperado: calidad del código/MVP, ingeniería de features, validación de modelos, UX del dashboard).*
3. **Juan Pablo Restrepo Velásquez (EPM):** Ingeniero mecánico con maestrías en Inteligencia de Negocios y en Energía y Medio Ambiente, y MBA en Finanzas. Más de 20 años en Grupo EPM; experto en innovación, nuevos negocios, transición energética y economía circular. *(Foco esperado: encaje del portafolio sugerido, nuevos modelos de negocio como VPP/solar, BI).*
4. **Pedro Alejandro Eusse Bernal (EPM):** Ingeniero electricista, especialista en Gerencia y magíster en Administración de la Energía y sus Fuentes Renovables. 17 años en centrales de generación de EPM (exjefe de Guadalupe y La Sierra) y 16 años liderando energías renovables y transición energética. *(Foco esperado: coherencia eléctrica real —potencia activa vs. reactiva, fases, factor de potencia, MW en punta, embalses/GWh—).*
5. **Sebastián Salazar Galeano (EPM):** Economista, profesional de innovación y experto en ciencia de datos enfocado en soluciones basadas en datos. *(Foco esperado: elasticidad/riesgo tarifario, diseño econométrico/estadístico de los pesos del ICE, correlaciones e interpretabilidad).*

### D. Premios e Incentivos Oficiales
- **Bono de tecnología en Electrónicas I+D:** **\$4.000.000 COP**.
- **Oportunidad laboral/formativa:** Posibilidad de realizar la **práctica empresarial en EPM en el semestre 2027-2**, sujeto a que las condiciones de los participantes ganadores y los requerimientos de EPM lo permitan.

---

## 6. Requisitos y Restricciones Técnicas

### A. Stack tecnológico, entorno y reproducibilidad
- **Stack permitido:** Abierto (`[Sin restricción de lenguaje o framework en las bases]`). Se recomienda Python para ETL/modelado/notebooks (`Notebook / script reproducible` es entregable obligatorio) y cualquier tecnología web o de BI para el `Dashboard o reporte`.
- **Equipos propios:** Cada equipo utiliza sus propios computadores y conexión a internet.

### B. Reglas de uso de IA, librerías de terceros y confidencialidad de datos (Sección 13 T&C y `/plataforma/datos`)
1. **Uso de IA permitido con transparencia y dominio técnico:**
   - *"Se permitirá el uso de herramientas de inteligencia artificial, librerías y componentes de terceros, siempre que su uso sea identificado y se cumplan las licencias aplicables. Los participantes deberán poder explicar y defender técnicamente su solución."*
   - **Implicación práctica:** Documentar en el `README.md` las herramientas de IA y librerías utilizadas con sus licencias, y asegurar que ambos integrantes dominen cada fórmula, peso del ICE y métrica del modelo.
2. **Prohibición estricta sobre los datos suministrados por EPM:**
   - En `/plataforma/datos`: *"Datos reales de medición inteligente de hogares, anonimizados. Úsalos solo para la hackatón: **no los compartas ni los publiques en tu repositorio**."*
   - En Sección 13 de T&C: *"No se autoriza ingresar datos reservados suministrados por EPM en servicios externos sin aprobación expresa."*
   - **Implicación en el repositorio:** La carpeta `data/` y archivos `.zip` deben permanecer estrictamente en `.gitignore`. Antes de volver público el repositorio para la entrega del jueves, verificar con `git status` y el historial de commits que ningún archivo de `datos-reto.zip` haya sido subido.

### C. Propiedad Intelectual y Derechos de Uso (Secciones 8 y 15 T&C)
- **Derechos morales:** Pertenecen a los autores / equipos participantes conforme a la legislación colombiana.
- **Derechos patrimoniales:** Al participar, los inscritos **ceden de manera total, gratuita, irrevocable y por tiempo indefinido a EPM** todos los derechos patrimoniales sobre las ideas, desarrollos, modelos, prototipos, soluciones tecnológicas, documentos, software, diseños o materiales generados durante el evento.
- **Derechos de reproducción y difusión:** EPM queda facultada para reproducir, comunicar públicamente y transformar o adaptar los contenidos generados durante el programa.
- **Prohibición de plagio:** Está prohibido el uso de material plagiado o ajeno sin citación (causal directa de descalificación).

### D. Diccionario Técnico Completo de las Bases de Datos (`data/`)

- **Panorama general:**
  - **22 hogares** identificados como `H01` … `H22` (cuentas `C01` … `C22`, todas `account_category = "Natural"`).
  - **Periodo histórico:** Abril de 2025 a septiembre de 2026 (~18 meses). En `consumos.csv` las lecturas van exactamente desde `2025-04-04 12:00:00` hasta `2026-09-28 18:00:00`.
  - **Fecha de corte oficial (facturación y mora):** **`2026-09-14` (14 de septiembre de 2026)**.
  - *(Nota: aunque la Sección 9 del PDF de T&C menciona genéricamente "notificaciones enviadas desde la app", el kit oficial publicado en `/plataforma/datos` y documentado en `diccionario-datos.pdf` consta exactamente de los **5 archivos CSV** de `datos-reto.zip` más `portafolio.csv`).*

#### Mapa relacional y llaves de unión (Verificado por auditoría técnica)
- `consumos.csv`, `facturas.csv`, `cuentas.csv` y `fecha_pago.csv` se unen directamente por **`id_service`** (`H01` … `H22`).
- `facturas.csv` y `cuentas.csv` también comparten **`id_account`** (`C01` … `C22`, relación 1 a 1 con `id_service`).
- **Cómo unir `dias_mora.csv` con `facturas.csv` (¡Crítico para el ETL!):**
  1. `facturas.csv` **no contiene** la columna `id_bill`.
  2. Primero se une `dias_mora.csv` con `fecha_pago.csv` mediante **`id_bill`** (`32/32` coincidencias exactas) para obtener el `id_service` del hogar.
  3. Luego se cruza con `facturas.csv` usando la llave compuesta **`(id_service, dias_mora.due_date == facturas.date_expiration)`** (`32/32` coincidencias exactas).
  4. **Advertencia oficial del PDF:** A pesar de su nombre, `fecha_pago.csv` **NO contiene fechas de pago**; solo es la tabla puente `id_bill ↔ id_service`. La fecha real de pago está en `facturas.csv` (`date_payment`).

#### Detalle de los 5 archivos de `datos-reto.zip`

##### 1. `consumos.csv` — Lecturas horarias del medidor inteligente (AMI)
- **Volumen:** `249.450` filas, `0` valores vacíos/nulos en todas las columnas. Una fila por hora y hogar (minuto siempre `:00:00`).
- **Observación exploratoria:** `1` de los 22 hogares presenta inyección solar activa (`injec > 0`).

| Columna | Significado | Unidad / Formato | Notas técnicas |
|---|---|---|---|
| `id_service` | Código del hogar | Texto (`H01` … `H22`) | Llave primaria de hogar |
| `date` | Fecha y hora de lectura | `AAAA-MM-DD HH:00:00` | Rango: `2025-04-04 12:00:00` a `2026-09-28 18:00:00` |
| `cons` | Energía activa consumida en esa hora | `kWh` (float) | Consumo horario demandado de la red |
| `injec` | Energía inyectada a la red en esa hora | `kWh` (float) | `> 0` en hogares con autogeneración (paneles solares) |
| `reactive_in` | Energía reactiva inductiva | `kVArh` (float) | Señal clave para motores/compresores (lavadoras, neveras, bombas) |
| `reactive_in_ex` | Reactiva inductiva que excede el límite | `kVArh` (float) | Exceso penalizable sobre el factor de potencia regulado |
| `reactive_cap` | Energía reactiva capacitiva | `kVArh` (float) | Asociada a fuentes electrónicas / iluminación LED / inversores |
| `reactive_ex` | Energía reactiva en exceso total de la hora | `kVArh` (float) | Exceso reactivo total horario |
| `ia`, `ib`, `ic` | Corriente por fase (A, B y C) | Amperios `A` (float) | Permite ver si el hogar es monofásico, bifásico o trifásico y desbalance de fases |
| `va`, `vb`, `vc` | Voltaje por fase (A, B y C) | Voltios `V` (float) | Calidad de tensión / caídas de voltaje en picos de potencia |

##### 2. `facturas.csv` — Historial mensual de facturación y pagos
- **Volumen:** `345` filas. Rango de emisión (`date`): `2025-05-13` a `2026-09-11`; vencimiento (`date_expiration`): `2025-05-21` a `2026-09-18`.
- **Distribución de `state`:** `Pagada` (`268`), `Pendiente` (`50`), `Cancelada` (`27`).
- **Valores vacíos:** `date_payment` vacío en `68` filas (facturas no pagadas/canceladas); `platform_payments` vacío en `123` filas (`222` filas con pagos digitales).
- **Regla crítica de parseo en Python:** Las columnas `concepts` y `platform_payments` vienen serializadas como **literales de lista de Python con comillas simples** (NO son JSON válido; `json.loads` falla). Usar **`ast.literal_eval()`**.

| Columna | Significado | Formato | Notas técnicas |
|---|---|---|---|
| `id_service` | Código del hogar | `H01` … `H22` | Llave con el resto de tablas |
| `id_account` | Código de la cuenta | `C01` … `C22` | Se une con `cuentas.csv` |
| `date` | Fecha de emisión de la factura | `AAAA-MM-DD` | — |
| `date_expiration` | Fecha límite de pago (vencimiento) | `AAAA-MM-DD` | Cruza con `dias_mora.due_date` |
| `date_payment` | Fecha real en que se pagó | `AAAA-MM-DD` | Vacía si no se ha pagado (`date_payment > date_expiration` indica pago tardío histórico) |
| `state` | Estado de la factura | Texto | `Pagada`, `Pendiente` o `Cancelada` |
| `payment_value` | Valor total a pagar de la factura | Pesos (`COP`, numérico) | — |
| `concepts` | Lista detallada de conceptos facturados | Lista Python (`str`) |Cada ítem tiene: `concept`, `quantity`, `unit_value`, `total`, `asic_code` |
| `platform_payments` | Pagos realizados en plataforma digital | Lista Python (`str`) | Cada ítem tiene: `date`, `method` (ej. `pse`) y `payment_Value` *(ojo a la `V` mayúscula)*. Vacía si se pagó por otro medio |

- **Significado de los conceptos dentro de `facturas.concepts`:**
  - `Energía activa`: Energía consumida en el mes (`quantity` = kWh facturados, `unit_value` = tarifa COP/kWh).
  - `Subsidios`: Descuento en COP (negativo) que reciben los **estratos socioeconómicos 1, 2 y 3** *(permite inferir estrato bajo/medio-bajo del hogar)*.
  - `Contribución`: Sobrecargo solidario que pagan los **estratos 5 y 6** *(permite inferir estrato alto del hogar; ausencia de subsidio y contribución sugiere estrato 4)*.
  - `Alumbrado público`: Cobro municipal de alumbrado.
  - `Impuesto seguridad`: Impuesto municipal.
  - `Intereses mora`: Intereses cobrados por pagar tarde facturas previas *(feature clave para el modelo supervisado de mora)*.
  - `Energía reactiva en exceso`: Penalización económica por exceder el límite de energía reactiva.
  - `Excedentes autogeneración Exc1` / `Excedentes autogeneración Exc2`: Energía vendida a la red por hogares con paneles solares.
  - `Comercialización excedentes autogeneración`: Cobro asociado a la venta de excedentes solares.
  - `Ajuste energía activa`, `Ajuste subsidios`, `Ajuste energía reactiva en exceso`, `Ajuste alumbrado público`, `Ajuste de contribución`, `Ajuste interes por mora`: Correcciones sobre facturas anteriores.
  - `Saldo a favor`: Dinero a favor del cliente.

##### 3. `dias_mora.csv` — Facturas vencidas y sin pagar al corte (`2026-09-14`)
- **Volumen:** `32` filas, `0` nulos. Rango de `due_date`: `2025-06-18` a `2026-08-20`. Rango de `days`: **`25` a `453` días de mora**.
- **Columnas:** `id_bill` (`F0001` …), `due_date` (`AAAA-MM-DD`), `days` (entero: días entre `due_date` y el corte `2026-09-14`).

##### 4. `fecha_pago.csv` — Tabla puente Factura ↔ Hogar
- **Volumen:** `324` filas, `0` nulos (`324` `id_bill` únicos repartidos en los `22` `id_service`).
- **Columnas:** `id_bill` (`F0001` …), `id_service` (`H01` … `H22`).

##### 5. `cuentas.csv` — Maestro de cuentas por hogar
- **Volumen:** `22` filas, `0` nulos (`1` cuenta por cada hogar `H01` … `H22`).
- **Columnas:** `id_account` (`C01` … `C22`), `account_category` (`Natural` en los 22 registros), `id_service` (`H01` … `H22`).

---

## 7. Reglas de Participación y Logística

- **Público elegible:** Estudiantes universitarios de Guatemala, El Salvador, Panamá, Colombia y Chile en programas de ingeniería, programación, matemáticas, estadística, ciencia de datos, sistemas y afines (cupo máximo de la convocatoria: hasta 60 estudiantes seleccionados por orden de inscripción priorizando equipos multidisciplinarios).
- **Tamaño de los equipos:** Individual o en equipos de **hasta 2 personas**.
- **Relación directa:** El vínculo del programa Innóvate Grupo EPM es directo con los participantes inscritos (no con sus universidades o empresas).
- **Asistencia y trabajo autónomo:** Las actividades marcadas como obligatorias deben atenderse en el horario anunciado (verificable por conexión, interacciones y entregas); fuera de ellas, el trabajo autónomo no exige conexión permanente.
- **Canales oficiales exclusivos de comunicación:**
  - **Foro oficial del portal:** `https://hackatoninnovate-grupoepm.vercel.app/plataforma/foro` (activo el miércoles 2 de diciembre de 8:00 a. m. a 5:00 p. m. COT; todas las preguntas y respuestas de los jurados son públicas para todos los equipos).
  - **Correo oficial de soporte:** `innovate@fundacionepm.org.co`.
  - **Sesiones síncronas:** Microsoft Teams (y presencial en Edificio Inteligente EPM Medellín para quienes asistan físicamente en Medellín).
  - **Discord / Slack / WhatsApp:** `[No especificado en la plataforma — Los T&C exigen usar exclusivamente los canales oficiales anteriores]`.
- **Condiciones de exclusión o descalificación inmediata:**
  1. No registrar/enviar la entrega antes del plazo límite (jueves 3 dic, 10:00 a. m. COT) o dejar el video de YouTube como privado.
  2. Uso de material plagiado o ajeno sin citación.
  3. Fraude, sospecha de fraude o incumplimiento de los criterios de participación.
  4. Compartir, publicar en repositorios públicos o ingresar en servicios externos no autorizados los datos reservados suministrados por EPM.
  5. Las decisiones del comité evaluador de EPM son definitivas e inapelables, sin obligación de notificar motivos en casos de exclusión por incumplimiento.

---

## 8. Recursos Adicionales y Enlaces

### A. Rutas del Portal Oficial
- **Landing principal (Reto, NILM, Entregables, Jurados, Agenda):** https://hackatoninnovate-grupoepm.vercel.app/
- **Acceso / Login:** https://hackatoninnovate-grupoepm.vercel.app/ingresar
- **Inicio de plataforma autenticada (Resumen y Rúbrica con pesos):** https://hackatoninnovate-grupoepm.vercel.app/plataforma/inicio
- **Formulario oficial de entrega:** https://hackatoninnovate-grupoepm.vercel.app/plataforma/entrega
- **Centro de descarga de datos y portafolio:** https://hackatoninnovate-grupoepm.vercel.app/plataforma/datos
- **Foro oficial con jurados:** https://hackatoninnovate-grupoepm.vercel.app/plataforma/foro

### B. Documentos y Datasets Oficiales (Descargados localmente en `data/`, ignorada en Git)
- **Términos y condiciones (PDF):** https://hackatoninnovate-grupoepm.vercel.app/docs/terminos-y-condiciones-hackaton-2026.pdf → copia local en `data/terminos-y-condiciones-hackaton-2026.pdf`
- **Diccionario de datos (PDF):** https://hackatoninnovate-grupoepm.vercel.app/plataforma/datos/diccionario-datos.pdf → copia local en `data/diccionario-datos.pdf`
- **Kit de datos del reto (ZIP con 5 CSVs):** https://hackatoninnovate-grupoepm.vercel.app/plataforma/datos/datos-reto.zip → descomprimido localmente en `data/` (`consumos.csv`, `facturas.csv`, `dias_mora.csv`, `fecha_pago.csv`, `cuentas.csv`)
- **Portafolio de productos EPM (CSV):** https://hackatoninnovate-grupoepm.vercel.app/plataforma/datos/portafolio.csv → copia local en `data/portafolio.csv`

### C. Reuniones Oficiales y Formularios Externos
- **Inauguración en Microsoft Teams (Martes 1 dic, 8:00 a. m. COT):**
  https://teams.microsoft.com/l/meetup-join/19%3ameeting_ZTJmZjFiOGEtZjY4Zi00MTZlLWFkMTUtOTQ3MGJlYTY4NjFm%40thread.v2/0?context=%7b%22Tid%22%3a%2289e7a480-b8d4-458f-8302-fbda01161ff2%22%2c%22Oid%22%3a%222b852cc4-cbe5-4e90-88f0-8f198a3fe786%22%7d
- **Gran Final en Microsoft Teams (Viernes 4 dic, 2:00 p. m. COT):**
  https://teams.microsoft.com/l/meetup-join/19%3ameeting_ODQ2MzNhYmMtNDY3Ny00OThlLTk0MTEtMTdmMTdlZWFkODkx%40thread.v2/0?context=%7b%22Tid%22%3a%2289e7a480-b8d4-458f-8302-fbda01161ff2%22%2c%22Oid%22%3a%222b852cc4-cbe5-4e90-88f0-8f198a3fe786%22%7d
- **Autorización de tratamiento de datos personales (Microsoft Forms):**
  https://forms.cloud.microsoft.mcas.ms/pages/responsepage.aspx?id=gKTnidS4j0WDAvvaARYf8qcgJHZpVnFJqiq8x6CFVVtURDc0NUxEMDlUQVNWWUJGQ1E1U0dUUVAzSy4u&origin=QRCode&qrcodeorigin=presentation&route=shorturl
- **Contacto y soporte oficial:** `innovate@fundacionepm.org.co`
