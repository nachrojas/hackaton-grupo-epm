# 02 · Ideación y Pitch — ICE Meta

> **Estado:** Parte 1 aprobada el 1 dic 2026 · **Enfoque:** híbrido "Del medidor a la meta" · **Parte 2** (demo en vivo, guion del pitch y Q&A del jurado): pendiente.

**Nombre de la solución (formulario, ≤ 120 caracteres):** ICE Meta: del medidor inteligente a un plan por hogar y una central virtual ante El Niño

**Gancho del pitch:** *"Cada hogar ya tiene una meta. El ICE le da el plan; a EPM, una central virtual."*

### Resumen
- **Qué hace:** convierte el consumo horario (AMI) y las facturas de cada hogar en cuatro salidas:
  - un Índice de Comportamiento Energético (ICE) de 0 a 100;
  - un semáforo frente a su meta CREG;
  - un plan de hasta 3 productos, cuantificado en kWh, COP y W a las 8 p. m.;
  - una central virtual de hogares que EPM puede ofertar en la bolsa como agregador de demanda residencial.
- **Cómo:** segmentación no supervisada de días-hogar, descomposición física de usos (NILM), consumo de referencia horario por hogar, réplica de la meta de la Res. CREG 101 120 y un modelo supervisado de mora.
- **Para qué:** GWh que protegen los embalses, MW evitados en la punta y clientes en riesgo por alza tarifaria, con rango y escalables a la base de EPM.

---

## 1. Problema

### 1.1 El Niño 2026–2027 ya llegó
- El IDEAM oficializó El Niño el 8 oct 2026, con 83 % de probabilidad de intensidad fuerte a muy fuerte hasta marzo de 2027 [R1]. Los meses más críticos serían diciembre y enero [R2]. NOAA mantiene la alerta, con más de 83 % de probabilidad de un evento fuerte a muy fuerte hasta enero–marzo de 2027 [R3].
- Colombia depende del agua: cerca del 70 % de la electricidad consumida es hidroeléctrica [R4].
- Los embalses bajaron de ~85 % a fines de 2025 a ~62 % en abril de 2026 [R5]. El 12 nov 2026 estaban en 79,07 %, bajo el 80 % que XM considera necesario [R6]. XM advierte que podrían caer bajo 30 % y que las térmicas tendrían que generar ~100 GWh/día [R7].
- La energía marginal es cara: la bolsa promedió \$946,6/kWh en agosto de 2026, frente a \$331,7/kWh de los contratos para hogares [R8].
- EPM advirtió un posible racionamiento, con marzo de 2027 como el mes más crítico [R9].
- Marco del reto (`docs/01`): menos lluvia → embalses bajos → energía más cara → presión sobre la tarifa y el recurso hídrico. Curva de referencia de un hogar típico: valle a las 4:00 a. m. (0,12 kWh) y pico a las 8:00 p. m. (0,30 kWh).

### 1.2 La regulación ya actuó, pero quedan tres vacíos
- **Res. CREG 101 120 de 2026 (modificada por la 101 126)** [R10, R11]:
  - Cada hogar regulado tiene una meta individual: la mediana del consumo diario de los ciclos completos de los 12 meses previos al 1 sep 2026, con piso de subsistencia para estratos 1–3.
  - Sobre el 110 % de la meta paga recargo por el exceso: tarifa de referencia × 1,30 en estratos 1–3 y × 1,50 en estratos 4–6.
  - Bajo el 90 % puede recibir saldo a favor, que no está garantizado porque se financia con los recargos.
- **Res. CREG 101 111 de 2026** [R12]: usuarios, solos o agrupados mediante un representante/agregador, pueden ofertar reducciones de consumo en la bolsa. El mecanismo opera desde el 5 nov 2026.
- **Primer efecto medido:** en octubre la demanda regulada bajó 3,78 % (6,33 GWh/día). Pero la comparación es contra agosto, y la demanda total crecía 4,7 % anual [R13].
- **Este diseño funciona en sequías:** en Brasil 2001, con cuotas por hogar, el consumo residencial bajó 23 %, y cerca de la mitad del efecto persistió al menos 12 años [R14].

**Vacíos que ataca ICE Meta**
1. **El hogar tiene una meta, no un plan.** La factura ya muestra la meta, el consumo y el percentil de su categoría [R15], pero no qué cambiar. La evidencia indica que la información sola rinde ~2 % y se desvanece [R16, R17].
2. **EPM no sabe a quién ofrecer qué.** No hay focalización por usos del hogar: el análisis oficial de UPME no cuantifica el consumo en espera, las duchas eléctricas ni los MW residenciales [R5].
3. **El ahorro se mide mal y el riesgo se ve tarde.**
   - Sin un consumo de referencia por hogar, el ahorro se infla. Apagar Paga 2016 comparaba días festivos contra promedios de febrero [R18], y en Corea el ahorro por hogar cayó 24 % mientras crecían las inscripciones [R19].
   - El recargo y el alza tarifaria caen también sobre hogares con riesgo de mora, y según la Circular CREG 348 el no pago no da lugar a suspensión (art. 20) [R11].

### 1.3 Enunciado
EPM ya tiene medición horaria, facturas y una meta regulatoria por hogar. Le falta una forma de convertirlas en acciones focalizadas, medibles y cuantificadas en kWh, MW y COP antes del pico de El Niño (dic 2026 – abr 2027).

---

## 2. Usuario

| Usuario | Necesidad | Qué recibe de ICE Meta | Decisión que habilita |
|---|---|---|---|
| **Hogar** (cliente residencial EPM) | Cumplir su meta CREG sin recargo y bajar su factura | Ficha con semáforo, meta, proyección y 3 acciones en kWh/mes, COP/mes y W a las 8 p. m. | Qué cambiar este mes |
| **Gerencia comercial EPM** | Saber a quién ofrecer cada producto | Lista priorizada hogar → producto, con la señal de datos que la justifica | Campañas focalizadas |
| **Gestión de demanda EPM** (agregador, Res. 101 111) | Ofertar MW confiables a las 8 p. m. | kW flexibles por hogar y MW por evento medidos contra el consumo de referencia | Qué hogares inscribir y cuánto ofertar |
| **Cartera y recaudo EPM** | Anticipar la mora causada por recargo o alza | Clientes en riesgo y COP de cartera expuesta | Ofrecer prepago o acuerdos antes de la mora |
| **Dirección y planeación EPM** | Saber cuánto aporta el programa ante El Niño | MW, GWh y clientes en riesgo con rango y escalamiento | Escalar el programa y reportarlo |

**Usuario principal del MVP:** analista comercial y de gestión de demanda de EPM (dashboard). **Beneficiario final:** el hogar (ficha por cliente).

---

## 3. Propuesta de valor

**En una frase:** ICE Meta convierte lo que EPM ya mide (consumo horario y facturas) en tres cosas: un plan por hogar para cumplir su meta CREG, una oferta de productos focalizada y una central virtual de hogares que EPM puede ofertar en la bolsa como agregador de demanda residencial.

**Insight central:** la meta CREG compara a cada hogar consigo mismo; el ICE lo compara con hogares parecidos. Juntos dicen quién puede ahorrar, cuánto y con qué.
- Ejemplo, si la regla se aplica como la describe la Circular: un hogar de estrato 1–3 que consume bajo el piso de subsistencia queda bajo el 90 % de su meta sin cambiar nada.
- En cambio, un hogar eficiente que está sobre el piso tiene poco margen para ahorrar.

### 3.1 Qué agrega frente a lo que ya existe

| Hoy existe | ICE Meta agrega |
|---|---|
| Meta, consumo y percentil en la factura | Plan específico por usos del hogar (NILM): acción → kWh, COP y W a las 8 p. m. |
| Campañas generales de ahorro | Focalización por segmento y por señal de uso: cada recomendación nace de un dato del hogar |
| Ahorro medido contra un mes anterior | Consumo de referencia horario por hogar (lo que habría consumido sin el programa) |
| MW residenciales sin cuantificar (UPME) | MW por evento, sobre la demanda conjunta de los hogares, para ofertar como agregador (Res. 101 111) |
| Mora detectada cuando ya ocurrió | Alerta temprana que combina recargo CREG, alza tarifaria y probabilidad de mora |

### 3.2 Portafolio: señal de datos → producto

| Producto | Señal en los datos | Impacto principal | Efecto supuesto (bajo / base / alto) |
|---|---|---|---|
| `EFICIENCIA` (diagnóstico) | Carga base o motores por encima de su segmento | GWh | 2 % / 3 % / 4,5 % del consumo total [R16, R20] |
| `EPM_A_TU_PUERTA` · **Recambio eficiente** (nuevo negocio) | Consumo permanente sobre la mediana del segmento (nevera ineficiente) | GWh y MW (la nevera consume las 24 h) | 40–50 % del consumo del equipo [R5], sin superar el exceso frente a pares |
| `EPM_A_TU_PUERTA` · mantenimiento | Reactiva alta o cobro positivo de "Energía reactiva en exceso" en factura | COP | 100 % de la penalización facturada que se evita |
| `SOLAR_COMUNITARIA` · **Central virtual** | Consumo de motores entre 18 y 21 h | MW (≈ 0 GWh) | 10 % / 15 % / 20 % del consumo de la ventana [R21], sin superar los kW flexibles |
| `SOLAR` | Consumo mensual alto que supera holgadamente el bloque subsidiado (pagando excedente a tarifa plena) + alto consumo diurno (sin tener ya `injec > 0`); o ausencia de subsidio al escalar a estratos 4–6 | GWh (≈ 0 MW a las 8 p. m.) | Producción por kWp: parámetro documentado con fuente oficial de radiación solar |
| `SOLAR_BATERIAS` | Consumo mensual alto sobre el bloque subsidiado + alto consumo nocturno/punta con buena salud de pago (`SP` alta); o pago de contribución al escalar a estratos 5–6 | GWh + MW | Igual que `SOLAR`, con descarga entre 18 y 21 h |
| `PREPAGO` | P(mora) alta o facturas volátiles | Cartera y GWh | −7 % / −10 % / −14 % del consumo [R22] |

Reglas del recomendador:
- Máximo 3 productos por hogar, priorizados primero por kWh ahorrados en la ventana de El Niño, luego por MW y luego por riesgo/COP evitados.
- Nota de datos reales: en la muestra de 22 hogares todos reciben algún porcentaje de subsidio (hasta ~15 %, perfil estrato 3, incluido el hogar prosumidor solar), por lo que la elegibilidad económica de `SOLAR` y `SOLAR_BATERIAS` evalúa el kWh consumido a tarifa plena por encima del piso subsidiado más la salud de pago (`SP`), manteniendo además la regla de estratos 4–6 al escalar a toda la base EPM.
- `PREPAGO` se ofrece como control del gasto, nunca como forma de evitar el programa CREG (los usuarios prepago estarían exentos según la prensa [R23]).

### 3.3 Nuevo negocio: Recambio eficiente
- EPM a tu puerta instala una nevera etiqueta A, financiada en la factura, y recicla la vieja (economía circular).
- Ya existen instrumentos de apoyo: IVA del 5 % para estratos 1–3 que entregan la nevera vieja [R24], y el programa del Gobierno "Caribe, Cambia tu Energía", que ofrece a usuarios de Afinia (Grupo EPM) incentivos de hasta 40 % [R25].
- Precedente: Caribe Eficiente reemplazó 29.434 neveras y ahorró cerca de 24.000 MWh [R26].

### 3.4 Central virtual de hogares (`SOLAR_COMUNITARIA`, VPP)
- EPM actúa como **agregador de demanda residencial** bajo el esquema de representación de la Res. CREG 101 111. Inscribe hogares con consumo desplazable y avisa eventos entre 18 y 21 h.
- Mide la reducción de cada hogar contra su **consumo de referencia horario**, oferta los MW en la bolsa y comparte el pago con el hogar.
- Valor por evento = MWh reducidos × precio de bolsa de la hora.
- Referentes: Hydro-Québec, ~2.600 MW de reducción por evento en el invierno 2025–26 [R27]; Ontario, 187 MW en 2024 con más de 200.000 hogares inscritos [R28].

---

## 4. Diseño conceptual del ICE

### 4.1 Definición
- Puntaje de **0 a 100 por hogar**. 100 = hogar mejor preparado para El Niño: eficiente, poco expuesto a la punta, dentro de su meta CREG y buen pagador.
- Cada hogar lleva además su **segmento energético**, sus **usos estimados** y su **semáforo**.
- `ICE = 0,30·CB + 0,25·PF + 0,20·MM + 0,25·SP`
- Si un hogar está exento del programa CREG ("N/A meta"), su ICE se calcula repartiendo el peso de MM proporcionalmente entre los otros tres subíndices.

### 4.2 Componentes analíticos
1. **Perfiles y segmentos (Pilar 1, no supervisado).**
   - La unidad de análisis es el día-hogar (~10.400 días con su curva de 24 h normalizada), no el hogar. Así, tener solo 22 hogares deja de ser un problema de muestra.
   - k-means sobre esos días → arquetipos de día. Cada hogar se describe por su arquetipo dominante, la proporción de días en cada arquetipo y su nivel de consumo (tercil). Con eso se asigna el segmento.
   - Validación: índice de silueta y estabilidad al remuestrear días. Método de referencia: Kwac, Flora y Rajagopal (2014) [R29].
   - Las curvas de cada segmento se comparan contra la curva oficial del reto.
2. **Usos del hogar (NILM físico, módulo opcional).** Cada hora se descompone en capas que suman exactamente el consumo medido:
   1. *Consumo permanente:* cuantil bajo del consumo entre 1 y 5 a. m. (nevera y aparatos en espera).
   2. *Alta potencia:* picos aislados sobre la base (ducha eléctrica, plancha).
   3. *Motores:* energía asociada a la reactiva inductiva por encima de su nivel base (lavadora, bombas).
   4. *Resto:* iluminación, TV y otros, principalmente de noche.
   5. *Autogeneración:* `injec > 0` (1 hogar).

   Validación: cierre exacto con el total, ningún valor negativo, horarios plausibles y conciliación entre kWh medidos y kWh facturados por ciclo. Se reportan como "señales, no certezas", por categoría y no por aparato.
3. **Consumo de referencia horario.** Estima lo que cada hogar habría consumido sin intervención: la mediana de la misma hora y tipo de día en los 10 días comparables previos. Se usa en tres lugares:
   - la proyección frente a la meta CREG;
   - los MW de la central virtual;
   - la medición del ahorro real en un piloto.

   En producción se alinearía con la metodología de línea base de la CREG (actualizada en la Res. 101 019 de 2022 [R12]).
4. **Meta CREG por hogar.** Replica la Res. 101 120 y la Circular 348:
   - Meta = mediana del consumo diario promedio de los ciclos completos de sep 2025 a ago 2026 (o de los ciclos disponibles previos al 1 sep 2026 si el hogar inició medición en oct 2025).
   - Piso de subsistencia para estratos 1–3: 130 kWh-mes sobre 1.000 msnm y 173 kWh-mes bajo esa altura. El porcentaje efectivo de subsidio/sobreconsumo se extrae de los conceptos `Subsidios` y `Energía activa`.
   - Bandas: 90 % y 110 % de la meta.
   - Recargo = kWh sobre el 110 % × tarifa de referencia × 1,30 (estratos 1–3) o × 1,50 (estratos 4–6).
   - Los hogares exentos (autogeneradores con créditos de energía, prepago) se marcan "N/A meta".
5. **Salud de pago (Pilar 2, supervisado).**
   - Unidad: la factura válida no cancelada (`318` facturas), no el hogar.
   - Etiqueta (pendiente del foro): pago posterior al vencimiento (`date_payment > date_expiration`), o factura vencida sin pagar al corte (`dias_mora.csv` / pendiente vencida).
   - Variables, todas con información anterior a la factura que se predice: mora previa, días de atraso de la factura anterior, intereses de mora cobrados, factura relativa a la mediana del hogar, proporción subsidiada sobre energía activa (sustituye estrato fijo porque los 22 hogares de la muestra tienen subsidio), uso de pago digital y tendencia de consumo.
   - Modelo: regresión logística regularizada con hasta 6 variables.
   - Validación: dejando hogares completos fuera (*Leave-One-Group-Out*), más un corte temporal; comparación contra la regla simple "pagó tarde la factura anterior"; AUC con intervalo bootstrap, puntaje de Brier y curva de calibración.
   - Salida: P(mora) de la siguiente factura.

### 4.3 Subíndices

| Subíndice | Pregunta | Métrica | Puntaje (0–100) | Peso | KPI del Pilar 5 |
|---|---|---|---|---:|---|
| **CB · Carga base** | ¿Cuánto consume aunque nadie use nada? | B = W de consumo permanente / mediana de su segmento | `100·(1 − B_n)` | 30 % | GWh |
| **PF · Punta y flexibilidad** | ¿Cuánto consume a las 8 p. m. y cuánto podría mover? | E = % del kWh diario en el bloque 18–21 h (horas 18, 19 y 20); F = % de esa punta que corresponde a motores (desplazable) | `100·[0,7·(1 − E_n) + 0,3·F_n]` | 25 % | MW |
| **MM · Margen frente a la meta CREG** | ¿Va a superar su meta en dic–ene? | R = consumo diario proyectado para dic–ene / meta diaria *(proyección = consumo dic 2025–ene 2026 ajustado por tendencia interanual en los 17 hogares con traslape abr–sep; fallback para los 5 hogares que inician en oct 2025: ajuste por tendencia de sus últimos 3 meses frente a su mediana anual)* | `100·(1,20 − R)/0,30`, acotado a [0, 100]. R ≤ 0,90 → 100; R = 1,10 → 33; R ≥ 1,20 → 0 | 20 % | GWh y clientes en riesgo |
| **SP · Salud de pago** | ¿Puede absorber un alza sin caer en mora? | P(mora) calibrada | `100·(1 − P)` | 25 % | Clientes en riesgo |

- **Pesos:** 50 % a energía (CB + MM), porque en El Niño lo escaso es el agua embalsada, es decir, energía (GWh); 25 % a potencia (MW); 25 % a pago (clientes en riesgo). Cada KPI obligatorio del Pilar 5 tiene su bloque.
- **Normalización (`_n`):** cada métrica se escala entre dos anclas fijas, no con el mínimo y el máximo de la muestra. Por ahora las anclas son los percentiles 10 y 90 de los 22 hogares; en producción serían valores fijos de la población EPM. Así el ICE no cambia al sumar hogares.
- **Flexibilidad (F):** cuenta solo motores. La alta potencia (ducha) no se considera desplazable, por criterio conservador.
- **Robustez:** el ranking se recalcula con 3 juegos de pesos alternativos (iguales, más peso a energía, más peso a pago). Se reporta la correlación de Spearman y cuántos hogares cambian de color o de tercil.

### 4.4 Semáforo (integrado en la Tabla del ICE y en la Ficha)
El ICE promedia, así que un buen resultado en un subíndice compensa uno malo en otro. El semáforo no compensa: muestra **el peor** de dos estados.

| Dimensión | 🟢 Verde | 🟡 Amarillo | 🔴 Rojo |
|---|---|---|---|
| **Meta CREG** (R proyectado) | R < 0,90 (gana saldo a favor) | 0,90 ≤ R ≤ 1,10 (banda neutral) | R > 1,10 (paga recargo) |
| **Pago y tarifa** (P(mora) y ΔF) | P < p_amarillo y ΔF < τ | p_amarillo ≤ P < p_rojo, o ΔF ≥ τ | P ≥ p_rojo, o (P ≥ p_amarillo y ΔF ≥ τ) |

- `ΔF = recargo CREG proyectado / factura de referencia + alza general`.
- **τ = 25 %** (editable) = alza de estrés de +20 % + 5 puntos de recargo propio. Con el umbral anterior de 10 %, el alza de +20 % bastaba sola para superarlo en los 22 hogares: ninguno podía quedar en verde y el semáforo no distinguía.
- **Umbrales de P recalibrados** sobre la distribución calibrada de los 22 hogares:
  - `p_amarillo = máx(0,20; percentil 33,3)`
  - `p_rojo = máx(0,50; percentil 66,7)`

  En producción se fijan con la población de EPM.
- **Escenario de estrés:** alza de +20 % sobre la tarifa, editable entre 0 % y 40 %. Es un supuesto de simulación, no una cifra oficial.
- **Hogares exentos del programa CREG:** el semáforo usa solo la dimensión de pago.

### 4.5 Salidas
- **Tabla del ICE (22 hogares):** `id_service`, segmento, ICE, CB, PF, MM, SP, semáforo, meta CREG (kWh/día), R proyectado, P(mora), usos estimados (% permanente, alta potencia, motores, resto y autogeneración), kW flexibles a las 8 p. m. y top 3 productos.
- **Ficha por cliente:**
  - Semáforo, ICE y segmento.
  - Meta frente a proyección.
  - Gráfico de usos por hora.
  - 3 recomendaciones, cada una con su señal, la acción, kWh/mes, COP/mes y W a las 8 p. m.
  - Recuadro de riesgo: P(mora), ΔF y recargo proyectado.
  - Potencial del hogar en la central virtual.

---

## 5. Métricas de impacto

### 5.1 KPIs obligatorios del Pilar 5

| KPI | Definición operativa | Unidad |
|---|---|---|
| **GWh ahorrados** | Suma, sobre hogares y acciones de su plan, de ΔkWh/mes incremental × 5 meses del verano energético (dic 2026 – abr 2027 [R30]) × adopción | GWh |
| **MW evitados en punta** | (a) **Estructural:** reducción promedio a las 8 p. m. sobre la demanda conjunta de los hogares (nunca la suma de picos individuales). (b) **Central virtual:** MW por evento = Σ mín(kW flexibles; % de respuesta × kW de la ventana) × participación | MW, reportando (a) y (b) por separado |
| **Clientes en riesgo por alza tarifaria** | Hogares con P(mora) ≥ p_amarillo y ΔF ≥ τ (25 %) con el alza de estrés de +20 %, más la curva de sensibilidad del alza entre 0 % y 40 % | N.º y % de hogares; COP de cartera expuesta |

**Reglas de coherencia física**
- 1 kWh consumido en una hora equivale a 1 kW promedio en esa hora: los MW salen directo de los kWh horarios.
- Solar sin baterías aporta GWh pero casi 0 MW a las 8 p. m.
- Mover consumo de hora reduce MW pero no ahorra GWh.
- Los ahorros de un hogar se aplican en orden de prioridad sobre el consumo restante, así que nada se cuenta dos veces.

**Escalamiento**
- **Indicador comparable principal: por cada 100.000 hogares.** Se reporta junto a la muestra de 22 hogares y al universo de EPM.
- **Universo EPM:** parámetro editable. Por defecto son 2,62 millones, el total de clientes y usuarios en Antioquia [R31]; la cifra total ronda 2,62–2,90 M. Se reemplaza por la cifra estrictamente residencial cuando el foro la confirme.
- **Adopción** bajo / base / alto: 5 % / 10 % / 20 % de los hogares objetivo de cada producto (supuesto).
- **GWh tangibles:** se traducen a horas de demanda nacional (≈ 262 GWh/día en junio de 2026 [R32]) o a días de generación térmica (≈ 100 GWh/día [R7]).

### 5.2 Valor para EPM

| Métrica | Definición |
|---|---|
| Ahorro de los hogares | COP/mes, con la tarifa efectiva de cada hogar |
| Recargo CREG evitado | COP de recargo proyectado que el plan evita |
| Cartera expuesta | Σ P(mora) × factura proyectada (COP) |
| Valor de la central virtual | MWh reducidos por evento × precio de bolsa de la hora (referencia: \$946,6/kWh, promedio de agosto de 2026 [R8]) |
| Hogares objetivo por producto | N.º de hogares con señal para cada producto |

### 5.3 Calidad técnica (Rigor)

| Métrica | Meta del MVP |
|---|---|
| AUC del modelo de mora, dejando hogares fuera | Superior a la regla "pagó tarde la anterior", con IC 95 % |
| Conciliación kWh medidos vs. facturados | Se reportan el desfase `L*`, el error mediano por ciclo y los ciclos fuera de ±5 %. Con los datos: `L*` = 13 días, mediana 8,1 % y 28 % de los ciclos bajo 5 %. Acumulado por hogar, el error mediano es ~1 %: el desvío por ciclo viene de que la ventana usa el intervalo entre emisiones (16 a 63 días) y la factura cubre ~30 días de lectura |
| Cierre del NILM | 100 % por construcción y 0 valores negativos |
| Estabilidad de segmentos | Silueta y concordancia al remuestrear días |
| Robustez del ICE | Spearman ≥ 0,8 entre juegos de pesos |
| Cobertura de datos | % de horas presentes por hogar (el dataset trae el 87 % de una serie completa) |

---

## 6. Datos disponibles y hallazgos estructurales verificados (ver `docs/01`)
- **Consumos horarios (`consumos.csv`):** 22 hogares (`H01`–`H22`), 249.450 lecturas horarias entre abril 2025 y septiembre 2026, con entre 8.168 y 13.014 horas por hogar.
  - **Series 100 % continuas:** dentro de la ventana activa de cada hogar hay **0,0 % de horas faltantes y 0 duplicados**. El 87 % de cobertura global frente a 18 meses se explica solo por medidores dados de alta después de abril de 2025.
  - **Regla:** prohibido interpolar. Cada hogar se analiza en su ventana real, y la ficha reporta `cobertura_18m_pct` y `huecos_internos_pct` (0,0).
  - Los 22 hogares tienen `dic 2025–ene 2026`. **17 hogares** tienen traslape interanual abr–sep y **5 hogares** inician en `oct 2025` (`2025-10` a `2026-09`).
- **Facturación y mora (`facturas.csv`, `dias_mora.csv`, `fecha_pago.csv`):**
  - 345 facturas: 27 `Cancelada` y **318 válidas**, de las cuales **158 presentan pago tardío o mora**, distribuidas en los 22 hogares.
  - 32 facturas siguen vencidas sin pagar al corte (`2026-09-14`), con entre 25 y 453 días de mora.
- **Deduplicación obligatoria de `concepts`:** en las 345 facturas, cada ítem de la lista (parseada con `ast.literal_eval`) viene **triplicado** por un fan-out de la exportación SQL (`len(concepts) / len(únicos) = 3,0`). Antes de sumar `quantity` o `total` se eliminan los duplicados, para no triplicar los kWh facturados ni la conciliación AMI vs. factura. La suma deduplicada cuadra con `payment_value` (± 1 COP) en 233 de 318 facturas válidas (73,3 %); el resto difiere por redondeo del cupón o arrastre de saldos previos.
- **Hallazgos en conceptos (`concepts` ya deduplicados):**
  - Los 22 hogares registran descuentos en `Subsidios` (hasta ~15 % sobre energía activa, perfil típico de estrato 3) y ninguno registra cobro positivo en `Contribución`.
  - **Piso de subsistencia confirmado: 130,0 kWh-mes.** Al despejar el tope del subsidio del 15 % en las 172 facturas con consumo > 200 kWh se obtiene exactamente 130,0 kWh-mes (> 1.000 msnm, Valle de Aburrá).
  - Hay cobros reales positivos por **`Energía reactiva en exceso`** (hasta ~\$109.149 COP por factura válida, ~\$109.093 en un solo cobro; cifras verificadas con `concepts` deduplicado). Respaldan el caso de negocio de `EPM_A_TU_PUERTA · Corrección Reactiva`.
  - 1 hogar presenta autogeneración solar activa (`injec > 0`).
- **Curva oficial de referencia:** valle a las 4:00 a. m. (0,12 kWh) y pico a las 8:00 p. m. (0,30 kWh).

---

## 7. Alcance del MVP (35–40 h totales)

| Construido con datos reales | Supuestos documentados (parámetros con rango) | Roadmap (solo en el pitch) |
|---|---|---|
| Segmentos, NILM, consumo de referencia, meta CREG, modelo de mora, ICE con semáforo integrado, recomendador con kWh, COP y W, KPIs del Pilar 5, fichas y dashboard | Efectos por producto, adopción, escenario de alza (+20 %), umbrales del semáforo, universo de escalamiento y precio de bolsa de referencia | Operación real de la central virtual (inscripción, avisos y liquidación), alineación con la línea base de la CREG, piloto con grupo de control y ponderación por estrato con datos SUI |

---

## 8. Decisiones (actualizado el 1 dic 2026; las marcadas con * pueden cambiar con el foro del 2 dic)

| Tema | Decisión vigente |
|---|---|
| Etiqueta de mora* | **Base** (activa): pago posterior al vencimiento, o factura vencida sin pagar al corte. **Severidad** (sensibilidad): atraso > 30 días, factura en `dias_mora.csv` o cobro de `Intereses mora` en la factura siguiente. Se reportan ambas. |
| Significado de `Cancelada` | Se excluye del modelo de mora, de la conciliación y de la meta. |
| Ventana de punta | Bloque 18–21 h para la exposición; hora 20 (8 p. m.) para los MW. |
| Umbral de choque τ | 25 %, editable: +20 % de alza de estrés + 5 puntos de recargo propio. |
| Umbrales de P(mora) | Recalibrados sobre la distribución calibrada: `máx(0,20; p33,3)` y `máx(0,50; p66,7)`. |
| Recargo CREG* | `kWh sobre el 110 % × tarifa de referencia × 1,30` (lectura literal). La Circular 348 no aclara si el 1,30 reemplaza el cobro ordinario de esos kWh o se suma; queda como parámetro editable. |
| Universo de escalamiento* | Por cada 100.000 hogares (indicador principal), más el universo EPM (2,62 M por defecto; cifra residencial por confirmar). |
| Altitud / piso de subsistencia | **Confirmado: 130,0 kWh-mes** (> 1.000 msnm), verificado en las facturas. |
| `concepts` | Se deduplica antes de cualquier suma (ítems triplicados). |
| Huecos horarios | 0 % internos: no se interpola. |
| Publicación | Solo se versionan artefactos agregados que pasan `contract.validate --publicacion`; nunca `data/` ni `artifacts/interim/`. |
| Procesamiento de datos con IA | Los CSV reales de `data/` nunca se publican en Git ni se pegan crudos en chats externos. Los scripts locales los procesan en máquina y solo imprimen agregados. El agente de código tiene bloqueada la lectura de `data/` (`.claude/settings.json`) y la regla está en `CLAUDE.md`. |
| Stack del dashboard | Streamlit + Plotly, compartiendo `contract/reglas.py` con el pipeline. |

---

## 9. Referencias
- [R1] IDEAM, vía Radio Nacional (oct 2026). El fenómeno de El Niño ya está declarado en Colombia. https://www.radionacional.co/medioambiente/fenomeno-el-ni%C3%B1o-colombia
- [R2] IDEAM, vía El País (12 nov 2026). Ideam advierte que El Niño seguirá fortaleciéndose. https://www.elpais.com.co/colombia/ideam-advierte-que-el-fenomeno-de-el-nino-seguira-fortaleciendose-con-menos-lluvias-y-temperaturas-mas-altas-1256.html
- [R3] NOAA CPC, vía NOAA Coral Reef Watch (8 oct 2026). ENSO Alert System Status. https://www.coralreefwatch.noaa.gov/satellite/analyses_guidance/enso_current_conditions.php
- [R4] XM, vía El Espectador. Sin las energías hidráulica y térmica, Colombia se hubiera apagado. https://www.elespectador.com/economia/sin-las-energias-hidraulica-y-termica-colombia-se-hubiera-apagado/
- [R5] UPME (ago 2026). Análisis del SIN frente al fenómeno de El Niño – PAI PROURE. https://docs.upme.gov.co/DemandayEficiencia/Documents/PROURE/Analisis_SIN_Fenomeno_del_Nino_PAI_PROURE_v1F.pdf
- [R6] XM, vía La República (12 nov 2026). https://www.larepublica.co/economia/cuatro-de-seis-regiones-aun-no-llegan-a-la-meta-de-llenado-de-los-embalses-4522820 · Nivel recomendado de 80 %, vía Valora Analitik: https://www.valoraanalitik.com/?p=623812
- [R7] XM, vía Portafolio. XM advierte que los embalses podrían caer por debajo del 30 %. https://www.portafolio.co/energia/xm-advierte-que-los-embalses-podrian-caer-por-debajo-del-30-y-pone-en-alerta-la-confiabilidad-electrica-del-pais-504513
- [R8] XM, vía Portafolio (sep 2026). Precio de bolsa de energía subió 278 % en un año. https://www.portafolio.co/energia/precio-de-bolsa-de-energia-subio-278-en-un-ano-y-comercializadores-aumentaron-sus-compras-en-agosto-503586
- [R9] EPM, vía Telemedellín. EPM advierte alta probabilidad de racionamiento de energía en 2027. https://telemedellin.tv/?p=188318
- [R10] CREG. Resolución 101 120 de 2026. https://gestornormativo.creg.gov.co/gestor/entorno/docs/originales/Resoluci%C3%B3n_CREG_101_120_2026/
- [R11] CREG. Circular 348 de 2026. https://gestornormativo.creg.gov.co/gestor/entorno/docs/circular_creg_0348_2026.htm
- [R12] CREG. Resolución 101 111 de 2026 (participación activa de la demanda en la bolsa). https://gestornormativo.creg.gov.co/gestor/entorno/docs/originales/Resoluci%C3%B3n_CREG_101_111_2026/ · Inicio de operación el 5 nov 2026, vía Valora Analitik: https://www.valoraanalitik.com/?p=623307
- [R13] XM, vía Portafolio (nov 2026). Reducción de 6,33 GWh diarios, pero la demanda sigue creciendo. https://www.portafolio.co/energia/a-funcionado-ahorrar-energia-reduccion-llega-a-6-33-gwh-diarios-pero-la-demanda-sigue-creciendo-505600
- [R14] Costa, F. y Gerard, F. (2018). Hysteresis and the Welfare Effect of Corrective Policies. NBER WP 24608. https://www.nber.org/papers/w24608.pdf
- [R15] CREG, vía Valora Analitik (sep 2026). Información del programa en la factura. https://www.valoraanalitik.com/?p=609463
- [R16] Allcott, H. (2011). Social norms and energy conservation. Journal of Public Economics 95(9–10). https://ideas.repec.org/a/eee/pubeco/v95y2011i9-10p1082-1095.html
- [R17] Ito, K., Ida, T. y Tanaka, M. (2018). Moral suasion and economic incentives. AEJ: Economic Policy 10(1): 240–267. https://www.rieti.go.jp/en/publications/summary/15020004.html
- [R18] Presidencia, vía Portafolio (mar 2016). Ahorro de Viernes Santo calculado contra promedios de febrero. https://www.portafolio.co/economia/gobierno/viernes-santo-ahorro-energia-24-493099
- [R19] KEPCO, vía Korea Herald (oct y nov 2026). https://biz.heraldcorp.com/article/10891954 · https://mbiz.heraldcorp.com/article/10930877
- [R20] Revisión sistemática de 12 estudios sobre retroalimentación desagregada (arXiv 1605.00962). https://arxiv.org/pdf/1605.00962
- [R21] Lee, E., Kim, J. y Jang, D. Load Profile Segmentation for Effective Residential Demand Response Program (piloto KEPCO). https://scholar.gist.ac.kr/bitstream/local/12287/2/36722.pdf
- [R22] Jack, K. y Smith, G. (2020). Charging Ahead: Prepaid Metering, Electricity Use, and Utility Revenue. AEJ: Applied Economics 12(2). https://www.aeaweb.org/doi/10.1257/app.20180155
- [R23] Bloomberg Línea (2026). Así funciona el plan de ahorro de la CREG. https://www.bloomberglinea.com/latinoamerica/colombia/recargo-en-la-factura-de-energia-en-colombia-desde-septiembre-asi-funciona-el-nuevo-plan-de-ahorro-de-la-creg/
- [R24] MinAmbiente. Entrégala y Ahorra (IVA del 5 %). https://www.minambiente.gov.co/entregala-y-ahorra-la-campana-de-minambiente-para-reducir-gases-efecto-invernadero/
- [R25] Portafolio. Recambio de electrodomésticos para usuarios de Air-e y Afinia. https://www.portafolio.co/energia/gobierno-anuncia-alivios-en-facturas-de-energia-con-recambio-de-electrodomesticos-para-usuarios-de-air-e-y-afinia-486944 · Afinia como empresa del Grupo EPM, vía Valora Analitik: https://www.valoraanalitik.com/entrevista-colombia-enfrenta-riesgos-de-racionamiento-a-causa-del-deficit-de-energia-gerente-de-afinia/
- [R26] FENOGE, vía Valora Analitik. Caribe Eficiente. https://www.valoraanalitik.com/caribe-eficiente-el-plan-de-transicion-energetica-al-norte-de-colombia/
- [R27] Hydro-Québec. Resultados de tarifas dinámicas, invierno 2025–2026. https://www.hydroquebec.com/business/customer-space/rates/dynamic-pricing-results.html
- [R28] IESO (ene 2025). Peak Perks Program Reaches Milestone Enrollment. https://ieso.ca/Sector-Participants/IESO-News/2025/01/Peak-Perks-Program-Reaches-Milestone-Enrollment
- [R29] Kwac, J., Flora, J. y Rajagopal, R. (2014). Household Energy Consumption Segmentation Using Hourly Data. IEEE Transactions on Smart Grid 5(1): 420–430.
- [R30] XM, vía Cambio. Verano energético de diciembre a abril de 2027. https://cambiocolombia.com/xm-alerta-embalses-24-dias-fenomeno-el-nino
- [R31] Alcaldía de Medellín. Cifras de EPM: clientes y usuarios en Antioquia. https://www.medellin.gov.co/es/secretaria-privada/conglomerado-publico/entidades-del-conglomerado/epm/
- [R32] XM, vía El Colombiano (2026). Demanda diaria promedio de 261,86 GWh en junio de 2026. https://www.elcolombiano.com/inicio/xm-riesgo-racionamiento-energia-colombia-2026-AO38507520
