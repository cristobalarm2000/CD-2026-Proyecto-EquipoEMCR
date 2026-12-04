# Inteligencia Judicial y Eficiencia Procesal (PJUD Chile)
### Plataforma de Business Intelligence y Analytics para Estudios de Abogados

---

## Contexto Estratégico del Proyecto

Este proyecto desarrolla una **plataforma integral de inteligencia de negocios (BI) y analítica judicial** basada en los microdatos públicos del **Poder Judicial de Chile (PJUD)**, focalizada en las **Audiencias Realizadas** de la jurisdicción de la **Corte de Apelaciones de Valparaíso (Código 30)** durante un decenio completo (**2015–2025**).

- **Cliente Objetivo y Segmentación de Mercado:**
  - **Estudios de Familia (Pequeños y Medianos):** Reducción de incertidumbre para clientes y optimización de tarifas planas mediante tarificación ajustada al riesgo de continuaciones.
  - **Departamentos Legales Corporativos y Aseguradoras:** Provisionamiento de contingencias y benchmarking de duración procesal (crucial al expandir a Laboral y Civil).
  - **Clínicas Jurídicas, CAJ, Defensoría de la Niñez y Mejor Niñez:** Planificación y distribución balanceada de carteras de causas masivas por bloque horario y tribunal.
  - **Legaltechs Establecidas (ej. Lemontech CaseTracking, Lexgo):** Integración del motor predictivo y cubo analítico vía API o licenciamiento de datos.
- **Propuesta de Valor Cuantificable:**
  - **Predictibilidad de Plazos y SLAs:** Predecir tiempos de espera de agendamiento y madurez procesal por juzgado, sustituyendo la intuición subjetiva por evidencia cuantitativa empírica.
  - **Estrategia de Pricing y Costeo:** Medir la tasa de litigiosidad y riesgo de continuaciones de juicio para tarificar honorarios (tarifa plana vs recargo por audiencia).
  - **Capacidad de Sala y Time-Tracking:** Analizar la duración real en sala y la saturación semanal y horaria para evitar colisiones de comparecencia.
  - **Productividad Telemática:** Cuantificar el ahorro en traslados y viáticos mediante la comparecencia remota (Ley 21.226 / 21.394).
- **Estado Actual (MVP Certificado en Familia):** Producto Mínimo Viable (MVP) 100% completado en la competencia de **Familia**, sentando la arquitectura y metodología para su escalamiento a materias Laboral, Penal y Civil, así como a nivel nacional (cobertura ~7× mayor).

---

## Arquitectura de la Plataforma Web (Streamlit)

La plataforma cuenta con una interfaz web interactiva multi-página desacoplada y orientada a roles ejecutivos y técnicos:

```text
src/App/
├── Inicio.py                     # Portada institucional, navegación y alcance del MVP
└── pages/
    ├── 1.- Ingesta de Datos.py    # Monitoreo de extracción REST desde la API judicial
    ├── 2.- Notebook ETL.py       # Réplica técnica ejecutable del cuaderno de 7 fases (código y lints)
    ├── 3.- Informe ETL.py        # Informe interactivo ejecutivo de hallazgos forenses y decisiones procesales
    ├── 4.- Dashboard BI.py       # Tablero analítico ejecutivo interactivo con 5 vistas de negocio (Plotly)
    ├── 5.- EDA y Hallazgos.py    # Análisis exploratorio interactivo de la espera (P1) y hallazgos procesales
    └── 6.- Modelado y XAI.py     # Avance 3: Modelado Supervisado, SHAP (XAI) y Simulador LegalTech en Vivo
```

### Módulos Principales de la Aplicación:
1. **`Inicio`**: Visión general, contexto institucional del Poder Judicial y hoja de ruta de escalamiento multi-materia.
2. **`1.- Ingesta de Datos`**: Monitoreo y ejecución de llamadas hacia la API estadística del PJUD, descarga de lotes anuales y consolidación inicial.
3. **`2.- Notebook ETL`**: Publicación interactiva fiel del cuaderno [`01 ETL_audienciasparquet.ipynb`](notebooks/01%20ETL_audienciasparquet.ipynb), detallando cada una de las 7 fases del pipeline de datos con sus bloques de código, visualizaciones de nulos y verificación de tipos.
4. **`3.- Informe ETL`**: Resumen ejecutivo interactivo estructurado en torno a los **hallazgos forenses y decisiones de negocio** (rescate del lote 2023, causa única `ID_CAUSA_RIT`, eliminación legal de `FECHA_FIRMA`, imputación de audiencias inmediatas y tratamiento de outliers).
5. **`4.- Dashboard BI`**: Tablero directivo para estudios de abogados con filtros globales dinámicos (años, macro-materias, juzgados y modalidad telemática) y 5 pestañas analíticas:
   * **Tablero 1: SLAs y Predictibilidad de Plazos:** Benchmark de los 15 juzgados por días hábiles de espera y segmentación de cuellos de botella.
   * **Tablero 2: Litigiosidad y Riesgo de Costos:** Tasa de continuaciones, distribución de audiencias por causa y diseño de estructuras tarifarias.
   * **Tablero 3: Capacidad de Sala y Time-Tracking:** Matriz de calor de saturación (Día $\times$ Franja horaria) y medianas de duración en sala.
   * **Tablero 4: Transformación Digital y Virtualidad:** Evolución de la comparecencia remota por Zoom y ranking de adopción por tribunal.
   * **Tablero 5: Explorador de Microdatos:** Consulta filtrada y exportación en CSV.
6. **`5.- EDA y Hallazgos`**: Análisis exploratorio interactivo sobre la **espera para una audiencia** (pregunta P1): distribución estadística, análisis de variables numéricas y categóricas, matriz de correlación libre de fugas de información, brecha de eficiencia entre tribunales (2,5x a 3x), sesgo de composición y paradoja de Simpson en audiencias remotas, evolución temporal (2015–2025) y hallazgos accionables para la gestión del estudio jurídico.
7. **`6.- Modelado y XAI (Avance 3 + Afinamiento Final + Escalabilidad Regional)`**: Módulo integral de Machine Learning causal (`< T`), Calibración *Prior-Shift*, Explicabilidad (`SHAP`), Comparación Territorial y **selector de jurisdicción** (**Valparaíso MVP por defecto** + **Región Metropolitana**) con descarga directa de entregables (`.pptx`, `.ipynb`, `.md`), enlace al repositorio GitHub y **7 vistas interactivas**:
   * **Sección 0 (Presentación Final):** Vista ejecutiva de rúbrica (§4.A y §4.B) en una sola pantalla: Tabla comparativa contra baselines (`Dummy` y `Logística 1-Var`), simulador en vivo con **3 escenarios rápidos (1 clic)** + TreeSHAP, recuadro de condiciones/limitaciones y enlace a GitHub.
   * **Sección 1:** Problema jurídico, ingeniería de 37 predictores causales sin fuga de futuro (`test_future_perturbation_invariance`), hallazgos del EDA y quiebre estructural post-2020.
   * **Sección 2:** Validación temporal expansiva con purga (*Purged Expanding-Window CV*, brecha $\ge 60$ días hábiles L–S) y Tabla Maestra en `Test 2024–2025` incluyendo baselines univariados (`Logística 1-Var`), `Regresión Logística`, `Random Forest`, `LightGBM`, `CatBoost` y el `Modelo Final Calibrado` (`Valparaíso: ROC-AUC = 0,9055, PR-AUC = 0,6321` · `RM: ROC-AUC = 0,7995, PR-AUC = 0,7176`).
   * **Sección 3:** Curvas ROC y Precision-Recall, Semáforo Jurídico de 3 zonas ($\tau^* = 0,35$ Valparaíso / $\tau^* = 0,44$ RM), **curva de calibración ante *Prior Shift* (`2024` vs `2025`, `Brier = 0,0829`, `ECE = 0,0082`)** e intervalos Bootstrap 95% agrupados por causa `ID_CAUSA_RIT` ($B = 1.000$).
   * **Sección 4:** Explicabilidad Global agrupada en **4 pilares jurídico-operativos** + `shap.plots.beeswarm` ($n = 5.000$) y Local (`shap.plots.waterfall` en 3 casos reales de Test: VP, VN y análisis forense de FN + Árbol interpretable `max_depth=3`).
   * **Sección 5:** **Simulador LegalTech en Vivo** con desglose en **3 tramos legales SLA (`≤15d`, `16–30d`, `>30d`)**, rango empírico `P25–P75` frente a la mediana regional, Semáforo Jurídico e inferencia multi-modelo con **TreeSHAP** en tiempo real (100% portable vía JSON/NPZ).
   * **Sección 6:** **Comparador Territorial Georreferenciado** con mapa interactivo de los **15 tribunales de Valparaíso** o los **15 tribunales de la Región Metropolitana (C.A. Santiago y San Miguel)**, ranking de eficiencia con barras de error IC 95% Bootstrap y criterios de uso responsable.

---

## Resumen del Pipeline de Datos (ETL y Feature Engineering)

El pipeline procesa **466.178 registros de audiencias** a lo largo de 7 fases rigurosamente auditadas y sincronizadas entre el Jupyter Notebook, los reportes técnicos y la aplicación web:

| Fase del Pipeline | Hito Metodológico | Decisión y Transformación Clave |
| :--- | :--- | :--- |
| **1. Carga de Datos** | Ingesta de Parquet crudo | Consolidación de 11 períodos anuales de la API PJUD (466.178 filas $\times$ 20 columnas). |
| **2. Auditoría Inicial** | Perfil de calidad exploratorio | Diagnóstico de 1,3 millones de celdas vacías y detección de inconsistencias categóricas. |
| **3. Limpieza y Estandarización** | Saneamiento y canonización | **Rescate del Lote 2023:** Cruce relacional oficial con `audiencias_realizadas_2023.csv` por `ID_AUDIENCIA` (43.380 registros rescatados). Normalización de 15 juzgados canónicos y 12 materias. Creación de **`ID_CAUSA_RIT`** (280.795 causas únicas). |
| **4. Datos Faltantes** | Depuración y 100% completitud | **Anonimización y Depuración:** Eliminación de `RUC`, `ID_CAUSA`, `ID_AUDIENCIA` y **`FECHA_FIRMA`** (justificada por el principio de oralidad en Ley N° 19.968). **Imputación procesal:** 9.228 audiencias inmediatas imputadas con mismo día y espera `0` días. **Resultado: 100,00% completitud (0 nulos)**. |
| **5. Valores Imposibles y Outliers** | Coherencia temporal | Corrección de 22 desfases administrativos en fechas (`FECHA_AUDIENCIA < FECHA_PROGRAMACION` $\rightarrow$ alineadas). **Decisión de Negocio:** No truncar plazos extremos (hasta 339 días hábiles) por reflejar cuellos de botella procesales reales (peritajes DAM/SML y suspensiones). |
| **6. Feature Engineering** | Enriquecimiento para BI | Generación de **16 características analíticas derivadas** (calendario, lead times, time-tracking de sala, secuencia de causa y macro-materias). |
| **7. Persistencia Definitiva** | Exportación del modelo | Generación de [`audiencias_preparadas_modelo.parquet`](data/processed/audiencias_preparadas_modelo.parquet) (**466.178 filas $\times$ 36 columnas**, 10,77 MB, 0 nulos). Carga en memoria en **0,13 segundos**. |

---

## Matriz Comparativa: El Antes vs El Después del Dataset

| Dimensión Evaluada | Estado Original (API PJUD) | Modelo Preparado Final (EMCR) |
| :--- | :--- | :--- |
| **Estructura Tabular** | 20 columnas operativas crudas | **36 columnas analíticas especializadas** |
| **Completitud de Celdas** | Solo 12 variables completas (60%) | **36 de 36 variables 100,00% completas (0 nulos)** |
| **Volumen de Nulos** | > 1.300.000 celdas vacías (RUC 81% nulo) | **0 valores nulos en todo el universo** |
| **Lote Crítico 2023** | Columnas corridas a la izquierda | **100% auténtico mediante cruce oficial PJUD** |
| **Identificación de Causas** | RIT relativo con 41.439 errores `--` | **Clave única `ID_CAUSA_RIT` (280.795 causas)** |
| **Consistencia Cronológica** | 22 inversiones de fecha | **100,00% coherencia temporal universal** |
| **Tamaño y Rendimiento** | > 700 MB en JSON crudo | **10,77 MB en Parquet Snappy (carga en 0,13 s)** |

---

## Hallazgos Analíticos y Modelado Predictivo (Baselines y Machine Learning)

A partir de los experimentos analíticos rigurosos (split temporal: entrenamiento 2015–2023 con 377.357 filas y evaluación en 2024–2025 con 88.821 filas) documentados en los reportes técnicos, se establecieron los siguientes hallazgos de modelado:

### 1. Comparación contra Líneas Base Heurísticas
La variable objetivo se formuló en 3 clases operativas de negocio: **Rápido** ($\le 15$ días), **Estándar** ($16$ a $30$ días) y **Demora** ($> 30$ días):

| Enfoque / Regla | Accuracy | F1 Macro | Log-Loss | ROC-AUC Severa (> 60 d) |
| :--- | :---: | :---: | :---: | :---: |
| **Regla Mayoritaria (Siempre Demora)** | 48,0% | 0,216 | - | - |
| **Moda por Tribunal** | 50,8% | 0,401 | - | - |
| **Moda por Tribunal $\times$ Tipo de Audiencia** | **55,6%** | **0,423** | - | - |
| **HistGradientBoosting (Variables A: Tribunal, Proc., Tipo, Materia)** | **61,9%** | **0,533** | **0,864** | **0,80** (PR-AUC 0,465) |

*Hallazgo clave:* El modelo de Machine Learning aporta una mejora neta y honesta de **+6,3 puntos porcentuales de accuracy** y **+0,11 de F1 macro** sobre la mejor regla heurística, concentrando prácticamente todo su poder predictivo en solo 4 variables conocidas al agendar (sin incurrir en fuga de información).

### 2. Detección de Esperas Severas (> 60 días)
Para casos de congestión crítica (> 60 días de espera), el clasificador alcanza un **ROC-AUC $\approx$ 0,80** y **PR-AUC $\approx$ 0,42–0,47** (frente a 0,18 de prevalencia aleatoria en test), multiplicando por **2,5× la capacidad de alerta temprana** para que los estudios gestionen holguras procesales.

### 3. El Sistema Cambió de Régimen: Necesidad Crítica de Calibración
La proporción de audiencias con demora extrema cambió radicalmente a lo largo del decenio:
- **Espera > 60 días:** Pasó de 1,5% (2015) a un pico de **29,2% (2022)**, estabilizándose en 20,3% (2024) y 15,9% (2025).
- **Consecuencia de Calibración:** Un modelo entrenado con datos históricos desactualizados subestima la probabilidad de demora en períodos recientes. Resulta imperativo aplicar calibración continua (`CalibratedClassifierCV`) con ventanas temporales recientes (24–36 meses) para no entregar estimaciones optimistas erróneas al litigante.

### 4. Robustez del Estimador de Rango Empírico
Un estimador por rango intercuartil P25–P75 segmentado por tribunal y tipo de audiencia, calculado sobre el régimen reciente (2021–2023), **cubre el 52,2% de las audiencias reales observadas en 2024–2025**. Esto valida que el producto central puede combinar un rango empírico transparente con alertas probabilísticas de riesgo.

---

## Avance 3 y Afinamiento Final ML: Modelado Causal (`< T`), Calibración *Prior-Shift* y Explicabilidad (SHAP / XAI)

En esta etapa ([`reports/08_Resultados_Afinamiento_Final_ML.md`](reports/08_Resultados_Afinamiento_Final_ML.md), [`reports/06_Avance_3_Modelado_y_XAI_Justificacion.md`](reports/06_Avance_3_Modelado_y_XAI_Justificacion.md) y [`notebooks/04_Modelado_y_XAI_Avance3.ipynb`](notebooks/04_Modelado_y_XAI_Avance3.ipynb)) se implementó y auditó el ciclo completo de modelado supervisado, validación temporal purgada, calibración probabilística y explicabilidad, certificado al 100% por `pytest -v tests/test_ml_pipeline.py` (`14/14` pruebas en verde):

### 1. Formulación del Problema y Prevención de *Data Leakage*
- **Pregunta Predictiva ($T = \text{FECHA\_PROGRAMACION}$):** Predecir al instante de agendar si la audiencia sufrirá **Congestión Severa** ($y = 1 \iff \text{PLAZO\_AGENDAMIENTO} > 60\text{ días hábiles L–S}$, $>2\times$ el SLA legal de 30 días de la Ley N° 19.968).
- **37 Predictores Causales Observables en $T$ (`src/ml_core.py`):** Atributos estructurales (`TRIBUNAL_CORTO`, `TIPO_AUDIENCIA`, `TIPO_PROCEDIMIENTO`, `MACRO_MATERIA`, `PREFIJO_RIT`, `VIDEOCONFERENCIA_INT`), antigüedad e historial longitudinal `< T` por `ID_CAUSA_RIT`, dinámica de flujo (`Ley de Little`) y memoria jerárquica de audiencias **ya celebradas** antes de $T$ (`Tribunal`, `Tribunal × Audiencia` y celda de 3 vías `Tribunal × Audiencia × Procedimiento` en `30d/60d/180d`). Se excluyen estrictamente las 16 columnas prohibidas post-agendamiento y se verifica invarianza bit-a-bit ante perturbaciones futuras.
- **Validación Temporal Expansiva con Purga (*Purged Expanding-Window CV*):** Entrenamiento sobre el régimen vigente (`2021–2023`, $130.057$ audiencias, $23,43\%$ clase positiva) con 3 cortes expansivos y purga $\ge 60$ días hábiles L–S, búsqueda Bayesiana `Optuna` (250 *trials*) y evaluación ciega única *Out-of-Time* sobre `2024–2025` ($83.410$ audiencias, $52.442$ causas únicas, $15,59\%$ clase positiva: $18,37\%$ en 2024 y $12,44\%$ en 2025).

### 2. Tabla Maestra Auditada en `Test 2024–2025` (Valparaíso MVP) e Intervalos Bootstrap 95% Agrupados por Causa ($B = 1.000$)

| Modelo | Purged CV PR-AUC | Test Brier ↓ | Test Log-Loss ↓ | Test Precision ($\tau^*=0,35$) | Test Recall ($\tau^*=0,35$) | Test F1 ($\tau^*=0,35$) | Test ROC-AUC [IC 95%] | Test PR-AUC / AP [IC 95%] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0a. Dummy Basal (Clase Mayoritaria · `Todo=0`)** | $0,2223 \pm 0,0242$ | $0,1377$ | $0,4515$ | $0,0000$ | $0,0000$ | $0,0000$ | $0,5000$ | $0,1559$ (`1,00x`) |
| **0b. Dummy Invertido (Clase Minoritaria `Y=1` · `Todo=1`)** | $0,2223 \pm 0,0242$ | $0,8441$ | $13,6060$ | $0,1559$ | $1,0000$ | $0,2697$ | $0,5000$ | $0,1559$ (`1,00x`) |
| **1a. Logística 1-Var (`TRIBUNAL_CORTO`)** | $0,4647 \pm 0,0292$ | $0,1218$ | $0,3998$ | $0,6321$ | $0,2542$ | $0,3625$ | $0,7175$ | $0,3356$ `[0,3429, 0,3617]` |
| **1b. Logística 1-Var (`TIPO_AUDIENCIA`)** | $0,3651 \pm 0,0133$ | $0,1340$ | $0,4324$ | $0,3276$ | $0,3118$ | $0,3195$ | $0,6090$ | $0,2251$ (`1,44x`) |
| **2. XGBoost Base Avance 3 (`8 vars`)** | $0,5939$ | $0,1065$ | $0,3269$ | $0,4052$ | $0,6752$ | $0,5065$ | $0,8605$ | $0,4843$ (`3,11x`) |
| **3. Regresión Logística (Splines + Interacción)** | $0,6577 \pm 0,0250$ | $0,0859$ | $0,2778$ | $0,5422$ | $0,6915$ | $0,6078$ | $0,8982$ | $0,6220$ `[0,6126, 0,6314]` |
| **4. Random Forest Afinado** | $0,6813 \pm 0,0309$ | $0,0846$ | $0,2745$ | $0,5384$ | $0,6965$ | $0,6073$ | $0,9015$ | $0,6262$ `[0,6168, 0,6362]` |
| **5. LightGBM Afinado** | $0,6668 \pm 0,0500$ | $0,0836$ | $0,2683$ | $0,5511$ | $0,6954$ | $0,6149$ | $0,9043$ | **$0,6347$** (`4,07x`) |
| **6. CatBoost Afinado** | $0,6770 \pm 0,0378$ | $0,0833$ | $0,2671$ | $0,5595$ | **$0,7063$** | **$0,6244$** | **$0,9064$** | $0,6324$ (`4,06x`) |
| **7. Modelo Final Calibrado (`Prior-Shift`) 🏆** | **$0,6883 \pm 0,0327$** | **$0,0829$** | **$0,2648$** | **$0,5657$** | **$0,6630$** | **$0,6105$** | **$0,9055$ `[0,9028, 0,9080]`** | **$0,6321$ `[0,6230, 0,6422]`** |

- **Contraste frente a los Dummies (`0a` y `0b`) y Bootstrap (`ID_CAUSA_RIT`, $B = 1.000$):** El Dummy mayoritario (`Todo=0`) obtiene `Accuracy = 84,41%` pero **`Recall = 0%` y `F1 = 0,0000`**; al invertirlo hacia la clase minoritaria (`Todo=1`), el Dummy invertido sube a **`F1 = 0,2697`** (`Recall = 100%`, `Acc = 15,59%`). El modelo final supera ampliamente a ambos (`Acc = 86,81%`, `F1 = 0,6105`), vence al `XGBoost Base Avance 3 (8 vars)` en **`+0,1478` de `PR-AUC`** (`IC 95%: [+0,1404, +0,1558]`) y al baseline 1-Var de rúbrica en **`+0,2964` de `PR-AUC`**, reduciendo el `ECE` a **`0,0082`** sin degradación interanual (`ROC-AUC 2025 = 0,9094`).
- **Semáforo Jurídico Operativo ($\tau^* = 0,35$, fijado en `2023 OOF`):** Clasifica cada solicitud en **Zona Verde (`< 0,20`)**, **Zona Amarilla (`[0,20, 0,35)`)** y **Zona Roja (`≥ 0,35`)**, alcanzando **`F1 = 0,6105`** y **`Recall = 66,30%`** en Test ciego.

### 3. Explicabilidad Global (4 Pilares de Negocio, $n = 5.000$) y Casos Forenses (`SHAP`)
- **Participación Relativa Global (`TreeSHAP` en `log-odds`):** *3. Estado Actual de Cola `< T`* concentra el **`76,38%`** del impacto explicativo total, seguido por *4. Antigüedad e Historial de la Causa `< T`* (**`10,71%`**), *2. Ritual Procesal y Materia* (**`8,21%`**) y *1. Capacidad Instalada del Tribunal* (**`4,70%`**).
- **Explicabilidad Local (`shap.plots.waterfall`) en 3 Casos Reales de Test:**
  1. **Caso 1 — Verdadero Positivo (`idx=7066`, `RIT 1262-P-201-2024`, `J.F. La Ligua`):** Espera real de **88 días hábiles** ($y=1$), predicho con **$\hat{p}=95,2\%$** ($f(x)=+3,108$ log-odds).
  2. **Caso 2 — Verdadero Negativo (`idx=24733`, `RIT 1265-P-294-2025`, `J.F. Quillota`, Audiencia Inmediata):** Espera real de **0 días hábiles** ($y=0$), predicho con **$\hat{p}=0,02\%$** ($f(x)=-8,789$ log-odds).
  3. **Caso 3 — Falso Negativo Forense (`idx=16460`, `RIT 1264-P-449-2024`, `J.F. Los Andes`, Protección):** Espera real de **82 días hábiles** ($y=1$) pese a cola reciente rápida ($\hat{p}=0,1\%$), revelando el efecto de **variables exógenas latentes no registradas en la API** (peritajes externos SML/DAM o falta de notificación personal).

### 4. Escalabilidad Regional Validada: Región Metropolitana (`2020–2025`, 15 Tribunales · `src/rm_pipeline.py`)
Replicando exactamente el ETL forense (rescate `100%` de `2023`: `96.791 / 96.791` filas) e ingeniería causal `< T` sobre **`530.580` audiencias** (`372.988` causas RIT en C.A. de Santiago y San Miguel; `Train 2021–2023` $n=286.440$; `Test 2024–2025` $n=174.865$ sobre $120.258$ causas, prevalencia positiva `40,89%`):

| Modelo Comparado (Test RM `2024–2025`) | Test Brier ↓ | Test Log-Loss ↓ | Precision ($\tau^*=0,44$) | Recall ($\tau^*=0,44$) | F1 ($\tau^*=0,44$) | ROC-AUC [IC 95%] | PR-AUC / AP [IC 95%] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0a. Dummy Basal (Clase Mayoritaria · `Todo=0`)** | $0,2420$ | $0,6771$ | $0,0000$ | $0,0000$ | $0,0000$ | $0,5000$ | $0,4089$ (`1,00x`) |
| **0b. Dummy Invertido (Clase Minoritaria `Y=1` · `Todo=1`)** | $0,5911$ | $9,5278$ | $0,4089$ | $1,0000$ | $0,5804$ | $0,5000$ | $0,4089$ (`1,00x`) |
| **1a. Logística 1-Var (`TRIBUNAL_CORTO`)** | $0,2342$ | $0,6658$ | $0,5177$ | $0,6474$ | $0,5754$ | $0,6293$ | $0,5242$ (`1,28x`) |
| **1b. Logística 1-Var (`TIPO_AUDIENCIA`)** | $0,2341$ | $0,6539$ | $0,4935$ | $0,3653$ | $0,4198$ | $0,5969$ | $0,4681$ (`1,14x`) |
| **3. Regresión Logística (Splines + Interacción)** | $0,1930$ | $0,5610$ | $0,5867$ | $0,7612$ | $0,6626$ | $0,7785$ | $0,6841$ |
| **7. Modelo Final Calibrado RM (`Prior-Shift`) 🏆** | **$0,1793$** | **$0,5266$** | **$0,6299$** | $0,7344$ | **$0,6782$** | **$0,7995$ `[0,7972, 0,8017]`** | **$0,7176$ `[0,7142, 0,7210]`** |

Disponible en vivo en Streamlit mediante el selector superior **Jurisdicción / Región Auditada** (con Valparaíso MVP como vista por defecto).

---

## Evaluación del Valor para la Industria Legal

El análisis de mercado y pertinencia sectorial ([`reports/03_evaluacion_proyecto_valor_industria.md`](reports/03_evaluacion_proyecto_valor_industria.md)) sitúa al proyecto con una base técnica sobresaliente y define sus ventajas y límites:

### 1. Ventajas Competitivas Defendibles
- **Inteligencia Forense del PJUD:** Tratamiento de las fallas de origen del sistema judicial (lote 2023 desfasado, 41.439 RIT inválidos, inversiones temporales y duplicidades de nombres).
- **Fundamentación Procesal de Decisiones:** Justificación de reglas de imputación y depuración bajo la Ley N° 19.968 (oralidad), Ley N° 21.226 y Ley N° 21.394 (tramitación telemática).
- **Escalamiento Probado:** Factibilidad demostrada de ingesta y procesamiento sobre el consolidado nacional de Familia (volumen ~7× superior).

### 2. Límites y Sesgos Declarados
- **Sesgo de Supervivencia:** El dataset registra exclusivamente audiencias **realizadas** (con solo 0,2% frustradas explícitas); la tasa real de suspensiones no está capturada en la fuente estadística pública.
- **Sin Datos de Resultado del Juicio:** No incluye sentencias, acuerdos ni montos, por lo que el alcance se concentra estrictamente en eficiencia temporal y gestión de sala, no en probabilidad de éxito del litigio.
- **Alcance Geográfico del MVP:** Centrado en la C.A. de Valparaíso (15 tribunales canónicos); su valor corporativo pleno se desplegará al extender la cobertura a nivel nacional y a las materias Civil y Laboral.

---

## Hoja de Ruta Integrada (Caso Académico vs. Caso Producto)

Para dar cumplimiento tanto a los requerimientos docentes universitarios como a la visión de producto comercial ([`reports/04_plan_avance_proyecto_feedback_profe.md`](reports/04_plan_avance_proyecto_feedback_profe.md)), se estructura la siguiente hoja de ruta con puertas de decisión:

```mermaid
flowchart TD
    D0["Etapa 0: Alineación y Decisiones"] --> D1["Etapa 1: Entregable Universitario (Completado)"]
    D1 --> D2["Etapa 2: Validación con Abogados"]
    D2 --> D3["Etapa 3: Producto v1 (Cubo DuckDB)"]
    D3 --> D4["Etapa 4: Cobertura Nacional Familia"]
    D4 --> D5["Etapa 5: Expansión Laboral y Civil"]
```

| Etapa | Objetivo y Entregables Clave | Criterio / Puerta de Salida |
| :--- | :--- | :--- |
| **1. Entregable Universitario (Avance 3 ✅)** | Evaluación de 5 modelos supervisados (`Dummy`, `Regresión Logística`, `Random Forest`, `XGBoost`, `CatBoost`) con split temporal por régimen (`2021–2023` / `2024–2025`), sensibilidad histórica (`2015–2023`), IC Bootstrap 95%, explicabilidad global/local con **SHAP (`TreeExplainer`)** y despliegue del **Simulador LegalTech en Vivo** ([`6.- Modelado y XAI.py`](src/App/pages/6.-%20Modelado%20y%20XAI.py)). | **100% Completado** (cumplimiento íntegro de la rúbrica de 100 puntos de `Avance 3.pdf`). |
| **2. Validación con Usuarios** | Entrevistas y pruebas de concepto con 5 a 10 abogados litigantes de Familia sobre el simulador y la matriz de saturación horaria. | Al menos 3 de cada 10 abogados declaran disposición a pagar o integrar la herramienta. |
| **3. Producto v1** | Construcción de cubo OLAP analítico con **DuckDB** sobre Parquet, motor de rango empírico reciente P25–P75 con regla de respaldo para celdas con $N < 30$, y script mensual automatizado de actualización vía API PJUD. | Cobertura empírica del rango estable entre 40% y 60% durante dos trimestres consecutivos. |
| **4. Expansión Geográfica (RM Validada ✅)** | Escalamiento multijurisdiccional iniciado con **Región Metropolitana (`2020–2025`, 530.580 audiencias en C.A. Santiago y San Miguel, `ROC-AUC = 0,7995`, `PR-AUC = 0,7176`)** integrada en selector regional de Streamlit (`6.- Modelado y XAI.py`). | Calibración validada y diferenciada por Corte de Apelaciones regional. |
| **5. Escalamiento Multi-Materia** | Extensión a las materias **Laboral** y **Civil**, integrando o licenciando el motor analítico hacia legaltechs consolidadas. | Caso de negocio y modelos de datos específicos validados para cada materia. |

---

## Estructura del Repositorio

```text
CD-2026-Proyecto-EquipoEMCR/
├── data/
│   ├── raw/                           # Datos brutos extraídos de la API y fuentes oficiales PJUD
│   │   ├── 05_muestras/               # JSONs crudos por año (2015–2025, jurisdicción Valparaíso)
│   │   ├── excel_pjud/                # Reportes consolidados oficiales (2023, 2025)
│   │   └── parquet/                   # Parquet consolidado crudo original
│   └── processed/                     # Datasets procesados y listos para consumo
│       └── audiencias_preparadas_modelo.parquet   # Artefacto final enriquecido (36 columnas, 0 nulos)
├── notebooks/
│   ├── 01 ETL_audienciasparquet.ipynb         # Cuaderno interactivo de 7 fases ejecutado con NotebookClient
│   ├── 02 EDA_audienciasparquet.ipynb         # Cuaderno de análisis exploratorio inicial
│   ├── 03_EDA_audienciasparquet_temp.ipynb    # Cuaderno de EDA integral sobre dataset preparado con hallazgos
│   └── 04_Modelado_y_XAI_Avance3.ipynb        # Cuaderno reproducible ejecutado de Modelado Supervisado y SHAP (Avance 3)
├── reports/
│   ├── 01_Ingesta_acotada.md                      # Informe técnico de la extracción REST vía API PJUD
│   ├── 02_Auditoria_Calidad_Datos.md              # Auditoría forense exhaustiva y fundamentos jurídicos (Secciones 1 a 10)
│   ├── 03_evaluacion_proyecto_valor_industria.md  # Evaluación del valor para la industria legal y mercado
│   ├── 04_plan_avance_proyecto_feedback_profe.md  # Plan de decisión y avance: caso universitario vs. caso producto
│   ├── 05_reporte_viabilidad_jurimetria_pjud.md   # Evaluación de viabilidad futura con Jurimetría PJUD
│   ├── 06_Avance_3_Modelado_y_XAI_Justificacion.md # Informe técnico del Avance 3, cumplimiento de rúbrica y guion 7 min
│   ├── Presentacion_Avance_3_EquipoEMCR.pptx      # Presentación ejecutiva oficial del Avance 3 (10 láminas + 2 anexos)
│   └── figures_avance3/                           # Figuras en alta resolución (300 DPI) y artefactos portables JSON/NPZ
├── src/
│   ├── Api_Caller/                    # Conector modular hacia la API estadística del Poder Judicial
│   ├── ml_core.py                     # Core compartido: normalización territorial (Valparaíso + RM), cola < T y calibración Prior-Shift
│   ├── avance3_pipeline.py            # Pipeline completo de entrenamiento, validación, Bootstrap y SHAP (Valparaíso MVP)
│   ├── rm_pipeline.py                 # Pipeline ETL, CV temporal, calibración y exportación portable (Región Metropolitana)
│   ├── build_avance3_deliverables.py  # Generador automatizado de la presentación .pptx y notebook .ipynb
│   ├── export_portable_avance3.py     # Exportador de artefactos portables (TreeSHAP, calibración, tramos y mapa)
│   ├── saas_app.py                    # Backend FastAPI de LexPlazo SaaS (/home, /bi, /bsc, /prediccion, /modelo-etica)
│   ├── build_static_saas.py           # Compilador de paquete estático autónomo `dist/` (Netlify / Cloudflare Pages)
│   ├── saas_web/                      # Vistas HTML/CSS/JS estilo Genesis + motor estático client-side (`assets/lexplazo_static.js`)
│   └── App/                           # Plataforma interactiva Streamlit
│       ├── Inicio.py                  # Portada y router de navegación multi-página
│       └── pages/
│           ├── 1.- Ingesta de Datos.py
│           ├── 2.- Notebook ETL.py
│           ├── 3.- Informe ETL.py
│           ├── 4.- Dashboard BI.py
│           ├── 5.- EDA y Hallazgos.py
│           └── 6.- Modelado y XAI.py  # Módulo interactivo del Avance 3 + Simulador SHAP + Mapa Territorial
├── visualizacion BI/
│   └── infografia_audiencias_familia.html     # Infografía ejecutiva con casos de uso de negocio
├── requirements.txt                   # Dependencias del proyecto (incluye duckdb, scikit-learn, xgboost, catboost, shap)
└── README.md                          # Este archivo
```

---

## Instalación y Despliegue Local

### 1. Clonar el Repositorio y Configurar Entorno
```bash
git clone https://github.com/cristobalarm2000/CD-2026-Proyecto-EquipoEMCR.git
cd CD-2026-Proyecto-EquipoEMCR

# Crear y activar entorno virtual (opcional pero recomendado)
python -m venv .venv
# En Windows:
.venv\Scripts\activate
# En Linux/macOS:
source .venv/bin/activate
```

### 2. Instalar Dependencias
```bash
pip install -r requirements.txt
```

### 3. Ejecutar la Aplicación Web (Streamlit)
```bash
streamlit run src/App/Inicio.py
```
La aplicación se desplegará automáticamente en tu navegador en `http://localhost:8501`.

### 4. Ejecutar o Empaquetar LexPlazo SaaS para Producción (Netlify / Cloudflare Pages)
- **Modo desarrollo local (FastAPI):**
```bash
python -m uvicorn src.saas_app:app --host 127.0.0.1 --port 8000
```
- **Compilar paquete estático autocontenido (`dist/`, 100% serverless):**
```bash
python -m src.build_static_saas
```
El directorio `dist/` exporta las 5 vistas (`index.html`, `home.html`, `bi.html`, `bsc.html`, `prediccion.html`, `modelo-etica.html`), el cubo OLAP pre-agregado (`data/bi_cube.json`), los tableros EPM/Auditoría (`data/bsc.json`, `data/model_audit.json`), los modelos ML XGBoost JSON y Random Forest binarios compactos (`data/rf_*.bin` `< 17 MB`, compatibles con el límite de `25 MB` de Cloudflare Pages) y el adaptador client-side [`src/saas_web/assets/lexplazo_static.js`](src/saas_web/assets/lexplazo_static.js) (OLAP + inferencia + TreeSHAP en navegador).

- **Desplegar `dist/` en Producción:**
  - **Cloudflare Pages (CLI):** `npx wrangler pages deploy dist --project-name lexplazo` (o arrastrar la carpeta `dist/` en *Create application → Pages → Direct Upload*).
  - **Netlify (CLI):** `npx netlify-cli deploy --prod --dir=dist` (usa [`netlify.toml`](netlify.toml) con Clean URLs y caché, o arrastrar `dist/` a Netlify Drop).

---

## Informes Técnicos y Entregables de Referencia

Para consultar el sustento normativo detallado (Ley 19.968, Ley 21.226, Ley 21.394), el diccionario de variables, los experimentos de modelado, la interpretabilidad SHAP y la bitácora metodológica completa:
* [`reports/01_Ingesta_acotada.md`](reports/01_Ingesta_acotada.md): Auditoría de la extracción REST vía API PJUD, parámetros de consulta y consolidación columnar Parquet.
* [`reports/02_Auditoria_Calidad_Datos.md`](reports/02_Auditoria_Calidad_Datos.md): Auditoría forense exhaustiva, fundamentos jurídicos, resolución del lote 2023, justificación de eliminación de `FECHA_FIRMA` y diccionario de las 36 variables preparadas.
* [`reports/03_evaluacion_proyecto_valor_industria.md`](reports/03_evaluacion_proyecto_valor_industria.md): Evaluación de valor para estudios jurídicos, barreras de entrada, ventajas competitivas, canales comerciales (legaltechs) y resolución de inconsistencias.
* [`reports/04_plan_avance_proyecto_feedback_profe.md`](reports/04_plan_avance_proyecto_feedback_profe.md): Plan de avance y decisión metodológica (Caso Universitario vs. Caso Producto), experimentos de predicción, cambio de régimen temporal y hoja de ruta integrada.
* [`reports/06_Avance_3_Modelado_y_XAI_Justificacion.md`](reports/06_Avance_3_Modelado_y_XAI_Justificacion.md): Informe técnico integral del **Avance 3** (sincronizado con la corrida maestra afinada).
* [`reports/07_Informe_Afinamiento_ML_Actual.md`](reports/07_Informe_Afinamiento_ML_Actual.md): Diagnóstico técnico de oportunidades de mejora previo al afinamiento final.
* [`reports/08_Resultados_Afinamiento_Final_ML.md`](reports/08_Resultados_Afinamiento_Final_ML.md): **Informe oficial de cierre del Afinamiento ML** (`Purged Expanding-Window CV`, ablación `LOBO`, 250 *trials* `Optuna`, calibración *Prior-Shift*, Tabla Maestra en `Test 2024–2025`, auditoría `2024 vs 2025` y suite `pytest 14/14`).
* [`reports/09_Guion_Presentacion_Final_Streamlit_QA.md`](reports/09_Guion_Presentacion_Final_Streamlit_QA.md): Guion cronometrado de 3–3,5 min para la demostración en vivo de Streamlit y banco de Q&A de defensa final.
* [`reports/Presentacion_Avance_3_EquipoEMCR.pptx`](reports/Presentacion_Avance_3_EquipoEMCR.pptx): Presentación oficial en PowerPoint del **Avance 3** (10 diapositivas principales + 2 láminas de anexo técnico).
* [`notebooks/04_Modelado_y_XAI_Avance3.ipynb`](notebooks/04_Modelado_y_XAI_Avance3.ipynb): Cuaderno Jupyter ejecutado y autocontenido del **Avance 3**.
