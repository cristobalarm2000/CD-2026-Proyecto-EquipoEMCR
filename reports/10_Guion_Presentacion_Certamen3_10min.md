# Guion Cronometrado de Exposición (10 Minutos) — Certamen 3 · Inteligencia de Negocios

**Asignatura:** Inteligencia de Negocios (`EIN-009 A` — Unidad 4: *Gestión del Rendimiento Empresarial (EPM) y Modelos de Predicción*)  
**Plataforma en Vivo:** **LexPlazo** (`http://127.0.0.1:8000`) · Respaldo Técnico: [GitHub Equipo EMCR](https://github.com/cristobalarm2000/CD-2026-Proyecto-EquipoEMCR)  
**Alcance Integrado:** `996.758` audiencias reales del Poder Judicial de Chile (`Valparaíso 2015–2025` + `Región Metropolitana 2020–2025`, `30` Juzgados de Familia), Power BI operativo ([Dashboard_EMCR.pbix](file:///c:/Users/frero/CD-2026-Proyecto-EquipoEMCR/visualizacion%20BI/Dashboard_EMCR.pbix)), Balanced Scorecard EPM y Simulador Predictivo calibrado con TreeSHAP.

---

## Mapa de Tiempos (10:00 exactos)

| Bloque | Tiempo | Ruta en `LexPlazo` | Eje Temático de Unidad 4 (`unidad_4.md`) |
| :--- | :---: | :--- | :--- |
| **1. Apertura y Caso de Negocio** | `0:00 – 1:15` (`1m 15s`) | `/home` | Storytelling de datos (`RdA5`) + BI Operativa vs. EPM Estratégico + Ciclo EPM |
| **2. Diagnóstico BI Operativa** | `1:15 – 2:45` (`1m 30s`) | `/bi` *(o `PBIX`)* | BI descriptiva, quiebre de régimen, análisis de variación e ineficiencias de sala |
| **3. EPM, Balanced Scorecard y OKRs** | `2:45 – 5:15` (`2m 30s`) | `/bsc` | Balanced Scorecard (Kaplan & Norton), Mapa Estratégico, KPIs SMART (`Leading/Lagging`), OKRs y *Debiasing* |
| **4. Auditoría ML, Arquitectura y Ética** | `5:15 – 7:15` (`2m 00s`) | `/modelo-etica` | Validación *Out-of-Time*, Dummies, Métricas (`ROC-AUC/F1`), Lakehouse/Parquet y Ética en BI |
| **5. Demo en Vivo (Simulador + XAI)** | `7:15 – 9:30` (`2m 15s`) | `/prediccion` | BI Aumentada, *What-If*, *Prediction Machines* (Agrawal), *TreeSHAP* e interpretabilidad |
| **6. Cierre Ejecutivo** | `9:30 – 10:00` (`0m 30s`) | `/bsc` o `/home` | Síntesis de valor humano + cierre |

---

## Bloque 1 · Apertura, Caso Real y Paso de BI a EPM (`0:00 – 1:15`)

**Pantalla en vivo:** `http://127.0.0.1:8000/home`

### 📖 Concepto de Contenido Aplicado (`unidad_4.md` §4.1, §4.N1 y RdA5)
- **Diferencia entre BI Operativa y EPM Estratégico (Joyanes, 2019/2020):** La *Business Intelligence operativa* responde **"qué está pasando"** a partir de datos históricos (reportes, rankings, slicers). La *Gestión del Rendimiento Empresarial* (**EPM = BI + Estrategia**) agrega la capa directiva que evalúa **"si la organización avanza hacia sus metas estratégicas"** mediante un ciclo continuo (*Planificar → Ejecutar → Medir → Analizar → Mejorar*), análogo al principio bayesiano del cerebro predictivo (Friston, 2010): predecir, contrastar con la realidad observada y recalibrar.
- **Storytelling y Propuesta de Valor (RdA5):** Conectar el dato judicial crudo con un problema tangible de gestión en estudios jurídicos de Familia.

### 🎙️ Guion de Exposición
> *"Buenos días profesor y compañeros. Hoy presentamos **LexPlazo**, nuestro proyecto integrador de Gestión del Rendimiento Empresarial y analítica predictiva aplicado a los **Tribunales de Familia de Chile** sobre **996.758 audiencias reales** del Poder Judicial entre Valparaíso y la Región Metropolitana.*  
> *¿Cuál es el problema real? Cuando un cliente llega a un estudio jurídico de Familia, hoy el abogado fija tarifas planas y promete plazos 'a ojo'. Si el tribunal tarda más de 60 días hábiles —el doble del límite legal de 30 días de la Ley N° 19.968—, la tarifa plana pierde rentabilidad y el cliente queda meses sin alimentos provisorios ni medidas cautelares.*  
> *Para resolverlo, no nos quedamos en un tablero descriptivo. Aplicamos el marco **EPM (BI + Estrategia)**: pasamos de observar el pasado con BI operativa a gobernar metas reales con un **Balanced Scorecard**, **KPIs Leading y Lagging**, **OKRs**, y un **modelo predictivo calibrado con explicabilidad** conectado en vivo al simulador del abogado."*

---

## Bloque 2 · BI Operativa y Diagnóstico Empírico (`1:15 – 2:45`)

**Pantalla en vivo:** Hacer clic en **`BI Operativa`** (`http://127.0.0.1:8000/bi`), mostrar Valparaíso y cambiar una vez a **Región Metropolitana** *(nota: aquí pueden mencionar que replica e integra los hallazgos de [Dashboard_EMCR.pbix](file:///c:/Users/frero/CD-2026-Proyecto-EquipoEMCR/visualizacion%20BI/Dashboard_EMCR.pbix))*.

### 📖 Concepto de Contenido Aplicado (`unidad_4.md` §4.1, §4.4 y §4.5)
- **BI Operativa y *Self-Service*:** Uso de filtros dinámicos (año, macro-materia, tribunal) sobre cubos/agregaciones para identificar brechas territoriales y cuellos de botella operativos antes de modelar.
- **Consolidación Multi-Unidad y Quiebre de Régimen:** Integración homogénea de dos jurisdicciones con realidades operativas opuestas (`C.A. Valparaíso` `2015–2025` vs. `C.A. Santiago y San Miguel` `2020–2025`) y detección visual del cambio estructural post-pandemia que exige ajustar modelos mediante ventanas recientes (*Rolling Forecasts* / calibración temporal).

### 🎙️ Guion de Exposición
> *"Partimos desde la **BI operativa** en `/bi`. En la **Región de Valparaíso** (`466.178` audiencias, `280.795` causas), la mediana de espera es de **26 días hábiles** y el `57,9%` cumple el plazo legal de 30 días. Sin embargo, el gráfico de evolución anual revela un **quiebre de régimen estructural**: tras la pandemia las demoras se dispararon y recién en 2024–2025 comenzó una descompresión parcial.*  
> *Y en el **Benchmark Territorial** y la **Matriz de Saturación de Salas**, vemos dos hallazgos críticos para un estudio: primero, la espera varía drásticamente entre juzgados; segundo, el bloque horario **10:00 a 11:59** concentra el **`40,3%`** de todas las audiencias, generando alto riesgo de colisiones de agenda para los abogados.*  
> *(Clic en **Región Metropolitana**):* *Al consolidar la **Región Metropolitana** (`530.580` audiencias en 15 juzgados), el problema se agudiza: la mediana se duplica a **53 días hábiles** y el **`40,8%`** cae en congestión severa sobre 60 días. Aquí es donde la BI descriptiva queda corta y necesitamos **EPM**."*

---

## Bloque 3 · EPM, Balanced Scorecard, KPIs SMART y OKRs (`2:45 – 5:15`)

**Pantalla en vivo:** Hacer clic en **`Balanced Scorecard`** (`http://127.0.0.1:8000/bsc`). Recorrer las 4 tarjetas del ciclo EPM, las 4 perspectivas del BSC, el **Mapa Estratégico SVG** y los **OKRs** (cambiando brevemente entre **Valparaíso** y **Consolidado 30 Juzg.**).

### 📖 Concepto de Contenido Aplicado (`unidad_4.md` §4.2, §4.3 y §4.N2)
- **Ciclo EPM (`Planificar → Ejecutar → Medir → Analizar y Mejorar`):** Enmarca los indicadores en un ciclo cerrado de decisión mensual/trimestral.
- **KPIs SMART y Equilibrio `Leading` vs. `Lagging` (Joyanes, 2019):** Un KPI sin meta y semáforo es solo una métrica. Limitamos el tablero a **9 KPIs** (evitando la *ilusión de control* y *fatiga de 47 KPIs* descrita por Ariely, 2008) y equilibramos:
  - **`Lagging` (reactivos/resultado):** muestran lo que ya ocurrió (ej. *Mediana de espera*, *Cumplimiento SLA ≤ 30d*, *Tasa telemática*).
  - **`Leading` (proactivos/predictivos):** anticipan el problema antes de que ocurra para intervenir a tiempo (ej. *Recall @τ\* en Smart Pricing*, *Incidencia de congestión >60d*, *Calibración ECE*, *Capacidad predictiva ROC-AUC*).
  - Complementamos métricas cuantitativas y cualitativas de gestión para evitar el **Efecto Goodhart / Ley de Campbell** (corromper una métrica cuando se vuelve único objetivo) y la **Contabilidad Mental** de Thaler (1999).
- **Balanced Scorecard de Kaplan & Norton (1992) + Mapa Estratégico + OKRs:** Traduce la estrategia en **4 perspectivas conectadas causalmente**: *Aprendizaje y Datos* → *Procesos Internos* → *Clientes* → *Financiera*, complementado con **OKRs** (*Objective* inspirador + 3 *Key Results* cuantitativos, Grove/Doerr).
- **Control de Sesgo de Exceso de Confianza (*Reference Class Forecasting*, Kahneman & Ariely):** En vez de prometer fechas desde el optimismo, se proyecta desde la distribución empírica histórica (`P25–P75`).

### 🎙️ Guion de Exposición
> *"En `/bsc` implementamos la capa estratégica **EPM** mediante un **Balanced Scorecard completo de Kaplan y Norton**, respetando la regla de no saturar al directorio con tableros de vanidad: definimos **9 KPIs SMART con meta y semáforo**, equilibrando explícitamente indicadores **Lagging** (resultado) y **Leading** (alerta anticipada).*  
> *Recorriendo el **Mapa Estratégico Causa–Efecto** desde la base hacia arriba:*  
> 1. *En **Aprendizaje, Datos y Crecimiento** (la base): aseguramos **100% de integridad de datos** (`0` nulos tras el rescate oficial del lote 2023) y capacidad predictiva sin fuga (`ROC-AUC = 0,9055` en Valparaíso y `0,7995` en RM).*  
> 2. *Eso habilita **Procesos Internos**: medimos *Lagging* como la mediana real (`26d` en Valparaíso en meta verde, versus `53d` en RM en semáforo rojo) y el cuello horario de `10:00–11:59` (`40,3%`), junto con el KPI **Leading** de congestión severa `>60d`.*  
> 3. *Lo anterior impacta la **Perspectiva del Cliente**: monitoreamos el cumplimiento del SLA legal de 30 días (actualmente `57,9%` en meta en Valparaíso, pero crítico en `31,2%` al consolidar RM) y garantizamos pronósticos honestos con un error de calibración **ECE de apenas `0,82%`**.*  
> 4. *Y todo converge en la **Perspectiva Financiera**: el KPI **Leading** de **Smart Pricing** logra capturar el **`66,3%`** en Valparaíso (`73,4%` en RM) de los juicios severos antes de que empiecen, evitando pérdidas por tarifa plana y potenciando el ahorro de traslados mediante comparecencia telemática.*  
> *Abajo cerramos con nuestros **OKRs Q4 2026** y con **Reference Class Forecasting** (`P25–P75`) para neutralizar el sesgo de exceso de confianza descrito por Kahneman y Ariely."*

---

## Bloque 4 · Auditoría del Modelo Predictivo, Arquitectura y Ética en BI (`5:15 – 7:15`)

**Pantalla en vivo:** Hacer clic en **`Modelo y Ética`** (`http://127.0.0.1:8000/modelo-etica`). Señalar brevemente la tabla comparativa (destacando **Dummy Basal `0a` vs. Dummy Invertido `0b`**), los **4 Pilares SHAP**, la **Arquitectura Lakehouse/Parquet** y el listado de **Ética y Gobernanza**. (Si alcanza el tiempo, conmutar 2 segundos a **Región Metropolitana** para mostrar `ROC-AUC = 0,7995`).

### 📖 Concepto de Contenido Aplicado (`unidad_4.md` §4.4, §4.5, §4.N1 y §4.N3)
- **Evaluación Rigurosa en Datos No Vistos y *Navaja de Ockham*:** Entrenamiento en `Train 2021–2023` con validación temporal purgada (*Purged Expanding-Window CV*, brecha `≥ 60` días hábiles para cero *data leakage*) y prueba ciega única *Out-of-Time* en `Test 2024–2025` (`n = 83.410` Valpo / `n = 174.865` RM).
- **Métricas de Clasificación, Baselines y Calibración:** Uso conjunto de `ROC-AUC`, `PR-AUC`, `Precision`, `Recall`, `F1-Score` y `Matriz de Confusión (VP/VN/FP/FN)` comparando explícitamente **Dummy Mayoritario (`Todo=0`)** vs. **Dummy Invertido (`Todo=1`, clase minoritaria)** para desenmascarar la trampa del desbalance de clases.
- **Arquitectura Moderna (Lakehouse / Parquet + Portable) y Ética en BI (Harari, Crawford, Russell):** Prevención del *dataísmo* reconociendo sesgos de origen (supervivencia, Paradoja de Simpson en videoconferencia), **privacidad y minimización de datos**, **transparencia (*Explainability*)** y diseño **Human-in-the-Loop**.

### 🎙️ Guion de Exposición
> *"Antes de ver cómo opera este motor en manos de un abogado, respaldemos en **`/modelo-etica`** su solidez técnica, arquitectura y ética:*  
> - *Primero, **evaluación estricta sin fuga**: todos los modelos fueron evaluados sobre los mismos `83.410` casos futuros de `2024–2025` tras validación temporal purgada.*  
> - *Segundo, **comparación honesta contra Dummies y Baselines**: el `Dummy Basal` que predice siempre la clase mayoritaria (`0`) aparenta un `84,41%` de Accuracy pero tiene **`0%` de Recall y `F1 = 0`**. Siguiendo la retroalimentación docente, incluimos el **Dummy Invertido (`Todo=1`)**, que logra `100%` de Recall y `F1 = 0,2697` en Valparaíso (`0,5804` en RM), exponiendo el piso real. Nuestro **Modelo Final Calibrado (XGBoost+RF + Saerens Prior-Shift)** supera ampliamente a ambos Dummies y al baseline de 1 variable (`ROC-AUC = 0,7175 → 0,9055` en Valparaíso y `0,6293 → 0,7995` en RM; `PR-AUC = 0,6321` con `Lift 4,06×` y `F1 = 0,6105`).*  
> - *Tercero, en **TreeSHAP Global**, el `76,4%` del poder explicativo proviene del **estado actual de la cola realizada `< T`**, no de etiquetas estáticas.*  
> - *Finalmente, en **Arquitectura y Ética** (Harari, Crawford, Russell): operamos sobre una arquitectura tipo Lakehouse en Apache Parquet comprimido y un motor JSON/NPZ sin pickle; aplicamos **minimización y privacidad** eliminando `RUC`, `ID_CAUSA` y `FECHA_FIRMA`; y declaramos abiertamente nuestros límites frente a eventos externos no observados —como peritajes SML/DAM o notificaciones por receptor, tal como advierten Taleb y Gigerenzer— asegurando que el modelo sea siempre apoyo **Human-in-the-Loop** y nunca automatismo ciego."*

---

## Bloque 5 · Demostración en Vivo: Predictor SaaS y Explainability (`7:15 – 9:30`)

**Pantalla en vivo:** Hacer clic en **`Predicción`** (`http://127.0.0.1:8000/prediccion`).
1. Clic en **`Analizar tiempo de espera`** con el escenario cargado (*Juicio Contencioso · Viña del Mar, Dic*) → **`Demora Alta (45,8%)`**.
2. Cambiar manualmente en vivo el `Tribunal` o hacer clic en **`Preparatoria · Valparaíso (Mar)`** → clic en **`Analizar tiempo de espera`** → **`Demora Media (22,3%)`**.
3. Cambiar manualmente `Tipo de Audiencia` a **`Inmediata`** (o usar chip **`Inmediata Protección · Limache`**) → **`Demora Baja (0,7%)`**.

### 📖 Concepto de Contenido Aplicado (`unidad_4.md` §4.1, §4.4, §4.5, §4.N1 y §4.N3)
- **Análisis *What-If* y BI Aumentada:** Simulación interactiva de escenarios antes de tomar una decisión costosa, entregando explicaciones automáticas en lenguaje natural para usuarios de negocio (*Self-Service*).
- ***Prediction Machines* (Agrawal, Gans & Goldfarb, 2018):** El modelo de ML abarata y vuelve instantánea la **predicción** (`p`), aumentando así el valor del **juicio humano** del abogado (qué tarifa cobrar, qué medida cautelar interponer).
- **Interpretabilidad Local (*TreeSHAP*):** *"Un modelo que nadie entiende, nadie lo usa"*; cada predicción descompone qué variables empujaron al alza o a la baja la espera.

### 🎙️ Guion de Exposición
> *"Ahora sí: con la arquitectura validada y auditada, pasemos a la demostración en vivo en **`/prediccion`** para ver cómo un abogado ejecuta el ciclo EPM en la práctica, bajo el enfoque de **Prediction Machines de Agrawal**: la IA no reemplaza al abogado; abarata la predicción para potenciar su criterio jurídico.*  
> *Supongamos que un cliente llega hoy en diciembre por un **Juicio Contencioso en el Juzgado de Familia de Viña del Mar**. Al presionar **'Analizar tiempo de espera'**, el motor consulta el modelo real calibrado y arroja **Demora Alta (`45,8%` de riesgo > 60 días)**, superando el umbral de corte del `35%`, con una ventana empírica de `47 a 78 días` y un `84%` de exceder el SLA legal.*  
> *Inmediatamente debajo, el apartado **'Explicación de la etiqueta'** traduce **TreeSHAP** al lenguaje del abogado: el tiempo medio reciente de esa sala, la carga de juicios de los últimos 60 días y la estacionalidad de diciembre/feriado judicial empujan la espera al alza. Con esto, el estudio activa de inmediato alimentos provisorios y cobra por hitos.*  
> *(Modificar entradas en vivo — Análisis What-If):* *Si ahora simulamos una **Audiencia Preparatoria en Valparaíso en marzo**, el riesgo baja a **Demora Media (`22,3%`)**; y si cambiamos a una **Audiencia Inmediata de Protección en Limache**, cae a **Demora Baja (`0,7%`)**, recomendando tramitación ordinaria y tarifa estándar."*

---

## Bloque 6 · Cierre Ejecutivo (`9:30 – 10:00`)

**Pantalla en vivo:** Volver un instante a `/bsc` o `/home`.

### 🎙️ Guion de Exposición
> *"En síntesis, **LexPlazo** cierra el círculo completo de la Unidad 4: un pipeline de datos íntegro sobre casi **1 millón de audiencias**, **BI operativa** multijurisdiccional, **EPM con Balanced Scorecard, KPIs SMART Leading/Lagging y OKRs**, un **modelo predictivo calibrado (`ROC-AUC 0,906` / `0,800`) con TreeSHAP en vivo**, y resguardos explícitos de ética y gobernanza para que el estudio jurídico decida mejor, proteja a su cliente y no pierda rentabilidad. Muchas gracias, quedamos atentos a sus preguntas."*

---

## Banco Rápido de Preguntas (Defensa Certamen 3)

1. **¿Cuál es la diferencia concreta entre su módulo `/bi` y `/bsc` (BI vs. EPM)?**
   - `/bi` describe qué pasó históricamente en los juzgados (*mediana 26d en Valparaíso, 53d en RM, saturación del 40% entre 10 y 12h*); `/bsc` incorpora **estrategia**: fija metas SMART, distingue alertas proactivas (**Leading**) de resultados (**Lagging**), conecta 4 perspectivas en un Mapa Estratégico y mide avance de OKRs.
2. **¿Cómo evitan la "ilusión de control" y el "efecto Goodhart" en los KPIs?**
   - Acotando el BSC a **9 KPIs** (en lugar de decenas de métricas diarias que confunden ruido con señal, Ariely 2008), equilibrando *Leading* con *Lagging*, y combinando métricas cuantitativas con protocolos cualitativos (cautelares y estructura de honorarios) para no optimizar el número a costa del cliente.
3. **¿Por qué usan `P25–P75` junto a la probabilidad ML en `/prediccion`?**
   - Es la aplicación directa de ***Reference Class Forecasting*** (Kahneman & Ariely): ancla la conversación con el cliente en la distribución histórica real de casos equivalentes (`Tribunal × Procedimiento × Audiencia`) en vez de una fecha puntual optimista.
4. **¿Qué garantiza que no haya *Data Leakage* ni discriminación/sesgo opaco?**
   - Todo atributo se calcula estrictamente con información `< T = FECHA_PROGRAMACION` (16 columnas futuras prohibidas y validadas mediante `pytest 14/14`), se eliminaron identificadores sensibles (`RUC`, `ID_CAUSA`, `FECHA_FIRMA`), calibramos de forma independiente por Corte (`Valparaíso` y `RM`) y explicamos cada predicción con `TreeSHAP`.
