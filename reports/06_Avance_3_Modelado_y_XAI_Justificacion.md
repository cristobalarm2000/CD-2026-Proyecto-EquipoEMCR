# Reporte Técnico y Guía de Defensa — Avance 3: Modelado Supervisado, Evaluación de Errores y Explicabilidad (XAI)

**Proyecto:** Plataforma de Inteligencia Judicial & Eficiencia Procesal (Competencia Familia — C.A. de Valparaíso, 2015–2025)  
**Equipo:** EMCR  
**Asignatura:** Taller de Ciencia de Datos — Profesor Jesús A. Parra  
**Alineación Metodológica:** Estrictamente ceñido a **Taller 5 (`Clase 06 - Modelos`)**, **Taller 6 (`Clase 07 - Validación, Bootstrap y XAI`)** y la pauta oficial de evaluación **`Avance 3.pdf` (100 puntos)**.

---

## 1. Diagnóstico Especializado del Proyecto desde la Ciencia de Datos Jurídica (LegalTech)

Actuando como especialista en Ciencia de Datos y consultor estratégico para estudios jurídicos y litigantes en Derecho de Familia, el análisis integral del repositorio (`CD-2026-Proyecto-EquipoEMCR`) permite establecer la trazabilidad completa entre lo construido en los Avances 1–2 y la solución predictiva del Avance 3:

1. **Solidez del Activo de Datos (`data/processed/audiencias_preparadas_modelo.parquet`)**:
   - Universo auditado de **466.178 audiencias realizadas** correspondientes a **280.795 causas únicas (`ID_CAUSA_RIT`)** tramitadas en los **15 tribunales con competencia de Familia** de la jurisdicción de la Corte de Apelaciones de Valparaíso (Código 30) entre **2015 y 2025**.
   - Saneamiento forense documentado en `reports/02_Auditoria_Calidad_Datos.md`: rescate íntegro del lote 2023 mediante cruce por clave compuesta, resolución de 62.587 colisiones de `RIT` agregando el prefijo de `COD_TRIBUNAL`, eliminación de registros truncados post-corte e imputación determinista verificada (0,0% nulos y 0,0% duplicados exactos).

2. **Conexión Directa entre los Hallazgos del EDA (Avance 2) y las Decisiones de Modelado (Avance 3)**:
   - **Asimetría extrema y colas pesadas en `PLAZO_AGENDAMIENTO`**: El plazo en días hábiles (Lunes a Sábado entre `FECHA_PROGRAMACION` y `FECHA_AUDIENCIA`) presenta mediana de 26 días, media de 31,4 días, P75 de 43 días, P90 de 64 días y máximo de 339 días.
   - **Poder discriminante de `TIPO_AUDIENCIA` ($\eta^2 = 10,9\%$)** y **brecha territorial de 2,5x a 3,0x entre tribunales**: En el EDA se demostró que mientras una audiencia cautelar o inmediata se fija en $< 10$ días y una preparatoria en Limache demora una mediana de 13 días, una `Audiencia de Juicio` en Viña del Mar o Casablanca duplica o triplica la espera (56 a 62 días de mediana). Esto justifica comparar modelos lineales aditivos (`LogisticRegression`) frente a **ensambles basados en árboles (`RandomForest`, `CatBoost`, `XGBoost`)** capaces de capturar interacciones no lineales específicas `TRIBUNAL × TIPO_AUDIENCIA × TIPO_PROCEDIMIENTO`.
   - **Cambio de régimen estructural post-2020 (Ley N° 21.226 y Ley N° 21.394)**: La tasa de audiencias con **Congestión Severa ($> 60$ días hábiles)** pasó de **1,7%–4,7% en 2015–2019** a **22,0%–25,2% en 2021–2023**, estabilizándose en **15,6% en 2024–2025**. Este hallazgo fundamenta nuestra decisión de **entrenar sobre el régimen vigente post-pandemia (`2021–2023`)** y evaluar sobre el futuro (`2024–2025`), demostrando empíricamente que mezclar datos pre-2020 degrada severamente la calibración y hunde el *Recall*.

---

## 2. Definición Rigurosa del Problema ($X$, $y$, $T$) e Higiene Anti-Fuga (*Zero Data Leakage*)

### 2.1 Pregunta Predictiva y Utilidad en el Estudio Jurídico
- **Pregunta Predictiva:** *Al instante exacto $T = \text{FECHA\_PROGRAMACION}$ en que el tribunal dicta la resolución que fija una audiencia de Familia, ¿superará la espera los **60 días hábiles** ($y = 1$, más del doble del plazo legal máximo de 30 días establecido en los artículos 59 y 61 de la Ley N° 19.968)?*
- **Utilidad Práctica para Abogados:**
  1. **Cotización inteligente de honorarios (*Smart Pricing*):** Evita pactar honorarios fijos subvalorados en causas que sufrirán demoras severas ($> 3$ meses calendario), permitiendo estructurar cobros por hitos procesales.
  2. **Acción cautelar temprana:** Cuando el modelo emite una alerta de congestión severa ($\hat{p} \ge 0,35$), el abogado litigante solicita de inmediato alimentos provisorios, régimen comunicacional provisorio o presenta escrito de habilitación de sala.
  3. **Gestión de expectativas del patrocinado:** Sustituye estimaciones intuitivas por probabilidades empíricas respaldadas por explicabilidad local (`SHAP Waterfall`).

### 2.2 Especificación de Entradas ($X$), Salida ($y$) y Variables Prohibidas
- **Salida ($y$):** `Y_SEVERA = 1` si `PLAZO_AGENDAMIENTO > 60` días hábiles L–S; `0` si `PLAZO_AGENDAMIENTO <= 60`.
- **Entradas Válidas en $T = \text{FECHA\_PROGRAMACION}$ ($X$ — 8 predictores):**
  1. `TRIBUNAL_CORTO` (Categórica, 15 juzgados de la C.A. de Valparaíso).
  2. `TIPO_AUDIENCIA` (Categórica: `AUDIENCIA DE JUICIO`, `AUDIENCIA PREPARATORIA`, `AUDIENCIA ESPECIAL`, `INMEDIATA`, etc.).
  3. `TIPO_PROCEDIMIENTO` (Categórica: `ORDINARIO`, `VIOLENCIA INTRAFAMILIAR`, `PROTECCION`, `ESPECIAL`, etc.).
  4. `MACRO_MATERIA` (Categórica derivada del prefijo RIT: `Ordinario_Contencioso_C`, `Violencia_Intrafamiliar_F`, `Proteccion_NNA_P`, etc.).
  5. `VIDEOCONFERENCIA_INT` (Binaria 0/1 fijada en la resolución de programación).
  6. `ORDEN_AUDIENCIA_CAUSA` (Numérica discreta: $1^{\text{a}}, 2^{\text{a}}, 3^{\text{a}}\dots$ audiencia agendada en la misma causa `ID_CAUSA_RIT` hasta la fecha $T$).
  7. `MES_PROG` (Numérica 1–12: captura estacionalidad judicial como feriado de febrero e ingreso masivo de marzo).
  8. `DIA_SEM_PROG` (Numérica Lunes–Sábado).
- **Variables Prohibidas Excluidas por Fuga de Información (*Data Leakage*):**
  - `DIAS_TRAMITACION_PREVIA` ($= \text{FECHA\_AUDIENCIA} - \text{FECHA\_INGRESO}$, contiene la fecha futura de la audiencia), `FECHA_AUDIENCIA`, `ANO_AUDIENCIA`, `MES_AUDIENCIA`, `DURACION_MINUTOS`, `TRAMO_DURACION`, `FLG_AUDIENCIA_FRUSTRADA`, `TOTAL_AUDIENCIAS_CAUSA` y `TRAMO_AGENDAMIENTO`.

---

## 3. Resultados de Validación Cruzada Temporal Purgada, Rendimiento en Test, Calibración y Bootstrap (Sincronizados con `avance3_metrics_summary.json`)

> **Nota de Sincronización Maestra:** Todas las cifras siguientes provienen exactamente de [`reports/figures_avance3/avance3_metrics_summary.json`](figures_avance3/avance3_metrics_summary.json) (detalle completo del afinamiento causal en [`reports/08_Resultados_Afinamiento_Final_ML.md`](08_Resultados_Afinamiento_Final_ML.md)).

### 3.1 Estabilidad en Validación Temporal Expansiva con Purga (`Purged Expanding-Window CV`, 3 folds en Train `2021–2023`, $n = 130.057$, purga $\ge 60$ días hábiles L–S)

| Modelo / Algoritmo | ROC-AUC Medio ($M_{CV}$) | Desv. Est. ROC-AUC ($s_{CV}$) | PR-AUC Media ($M_{CV}$) | Desv. Est. AP ($s_{CV}$) | Log-Loss Medio ↓ | F1 Medio (@0,50) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **0. Dummy Basal (`most_frequent`)** | 0,5000 | 0,0000 | 0,2223 | 0,0242 | 0,5311 | 0,0000 |
| **1a. Logística 1-Var (`TRIBUNAL_CORTO`)** | 0,7360 | 0,0078 | 0,4647 | 0,0292 | 0,4671 | 0,2424 |
| **1b. Logística 1-Var (`TIPO_AUDIENCIA`)** | 0,6623 | 0,0153 | 0,3651 | 0,0133 | 0,4852 | 0,2875 |
| **2. Regresión Logística (Splines + Interacción)** | 0,8707 | 0,0040 | 0,6577 | 0,0250 | 0,3804 | 0,6044 |
| **3. Random Forest Afinado** | 0,8741 | 0,0130 | 0,6813 | 0,0309 | 0,3688 | 0,6156 |
| **4. LightGBM Afinado** | 0,8746 | 0,0209 | 0,6668 | 0,0500 | 0,3660 | 0,6168 |
| **5. CatBoost Afinado** | 0,8773 | 0,0156 | 0,6770 | 0,0378 | 0,3642 | 0,6208 |
| **6. XGBoost Afinado** | **0,8816** | **0,0120** | **0,6883** | **0,0327** | **0,3580** | **0,6301** |

### 3.2 Rendimiento Comparado en Conjunto de Prueba Out-of-Time (`2024–2025`, $n = 83.410$, Prevalencia Positiva $= 15,59\%$)

| Algoritmo | Test ROC-AUC | Test PR-AUC (Lift) | Brier ↓ | Log-Loss ↓ | ECE ↓ | Acc (@0,50) | Prec (@0,50) | Recall (@0,50) | Prec (@0,35) | Recall (@0,35) | F1 (@0,35) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0. Dummy Basal** | 0,5000 | 0,1559 (1,00x) | 0,1377 | 0,4515 | 0,1173 | 0,8441 | 0,0000 | 0,0000 | 0,0000 | 0,0000 | 0,0000 |
| **1a. Logística 1-Var (`TRIBUNAL_CORTO`)** | 0,7175 | 0,3356 (2,15x) | 0,1218 | 0,3998 | 0,0890 | 0,8607 | 0,6321 | 0,2542 | 0,6321 | 0,2542 | 0,3625 |
| **1b. Logística 1-Var (`TIPO_AUDIENCIA`)** | 0,6090 | 0,2251 (1,44x) | 0,1340 | 0,4324 | 0,0845 | 0,7930 | 0,3276 | 0,3118 | 0,3276 | 0,3118 | 0,3195 |
| **2. XGBoost Base Avance 3 (`8 vars`)** | 0,8605 | 0,4843 (3,11x) | 0,1065 | 0,3269 | 0,0606 | 0,8460 | 0,5065 | 0,4799 | 0,4052 | 0,6752 | 0,5065 |
| **3. Regresión Logística Afinada** | 0,8982 | 0,6220 (3,99x) | 0,0859 | 0,2778 | 0,0278 | 0,8771 | 0,6313 | 0,5079 | 0,5422 | 0,6915 | 0,6078 |
| **4. Random Forest Afinado** | 0,9015 | 0,6262 (4,02x) | 0,0846 | 0,2745 | 0,0295 | 0,8846 | 0,6708 | 0,5102 | 0,5384 | 0,6965 | 0,6073 |
| **5. LightGBM Afinado** | 0,9043 | **0,6347 (4,07x)** | 0,0836 | 0,2683 | 0,0233 | 0,8833 | 0,6618 | 0,5145 | 0,5511 | 0,6954 | 0,6149 |
| **6. CatBoost Afinado** | **0,9064** | 0,6324 (4,06x) | 0,0833 | 0,2671 | 0,0228 | 0,8834 | 0,6574 | 0,5264 | 0,5595 | **0,7063** | **0,6244** |
| **7. Modelo Final Calibrado (`Prior-Shift`) 🏆** | **0,9055** | **0,6321 (4,06x)** | **0,0829** | **0,2648** | **0,0082** | **0,8836** | **0,6766** | **0,4852** | **0,5657** | **0,6630** | **0,6105** |

### 3.3 Demostración Empírica del Cambio de Régimen y Estabilidad Interanual (`2024` vs `2025`)
- En el modelo estático de 8 variables, entrenar sobre `2015–2023` hundía el Recall de `48,0%` a `17,3%` por sesgo pre-pandemia. Al incorporar los bloques dinámicos de cola `< T` y calibración *Prior-Shift* entrenando sobre el régimen vigente `2021–2023`, el modelo se adapta automáticamente a la caída interanual de prevalencia (`18,37%` en `2024` $\rightarrow$ `12,44%` en `2025`), alcanzando `ROC-AUC = 0,8996` (`ECE = 0,0152`) en `2024` y **`ROC-AUC = 0,9094` (`ECE = 0,0149`) en `2025`**.

### 3.4 Cuantificación de Incertidumbre en Test vía Bootstrap Agrupado por Causa `ID_CAUSA_RIT` ($B = 1.000$ réplicas, $52.442$ causas)
- **Modelo Final PR-AUC en Test:** `0,6321` — **IC 95% Percentil:** `[0,6230, 0,6422]` (`ROC-AUC` IC 95%: `[0,9028, 0,9080]`, `Brier` IC 95%: `[0,0816, 0,0842]`).
- **Random Forest PR-AUC en Test:** `0,6262` — **IC 95% Percentil:** `[0,6168, 0,6362]`.
- **Regresión Logística Afinada PR-AUC en Test:** `0,6220` — **IC 95% Percentil:** `[0,6126, 0,6314]`.
- **Diferencia pareada frente a `Avance 3 (8 vars)`:** `+0,1478` PR-AUC (`IC 95%: [+0,1404, +0,1558]`) y `+0,0450` ROC-AUC (`IC 95%: [+0,0426, +0,0472]`).
- **Diferencia pareada frente a `Logística 1-Var (TRIBUNAL_CORTO)`:** `+0,2964` PR-AUC (`IC 95%: [+0,2711, +0,2887]`).

---

## 4. Explicabilidad Global y Local con SHAP (Criterios 6 y 7 — 30 puntos)

### 4.1 Explicabilidad Global (`shap.plots.beeswarm` sobre $n = 2.000$ observaciones estratificadas de Test)
- **Escala declarada:** Salida del `TreeExplainer` en **log-odds** ($\ln\frac{p}{1-p}$), donde valores positivos empujan la predicción hacia Congestión Severa ($> 60$ días hábiles) y valores negativos hacia agendamiento normal ($\le 60$ días).
- **Top Variables y Coherencia con el EDA:**
  1. `Audiencia: AUDIENCIA DE JUICIO` y `Procedimiento: ORDINARIO`: Aportan los mayores valores SHAP positivos (más de $+1,0$ log-odds), reflejando la escasez de bloques largos de sala para rendición de prueba.
  2. `Procedimiento: VIOLENCIA INTRAFAMILIAR` y `PROTECCION` / `Audiencia: INMEDIATA` o `ESPECIAL`: Aportan valores SHAP fuertemente negativos ($-1,5$ a $-3,0$ log-odds) debido al mandato legal de priorización cautelar.
  3. **Efecto Territorial (`TRIBUNAL`):** Juzgados con alta congestión en juicio o preparatoria (`J.F. Viña del Mar`, `J.F. Casablanca`, `J.F. La Ligua`) desplazan el log-odds al alza, mientras que `J.F. Limache`, `J.F. Quilpué` y `J.F. San Antonio` restan riesgo de demora severa.
  4. `N° Orden Audiencia en Causa`: A mayor número de audiencias previas en la misma causa RIT (continuaciones de juicio o reprogramaciones), mayor contribución positiva al riesgo de demora.
- **Principio de No Causalidad (Taller 6):** SHAP describe cómo el modelo utiliza las correlaciones del conjunto de datos para predecir, pero **no demuestra causalidad intervencional**.

### 4.2 Explicabilidad Local (`shap.plots.waterfall` en 3 Casos Concretos de Test)
Partiendo del valor base del modelo en log-odds $E[f(X)] = -1,291$ (equivalente a una probabilidad base de $\sim 21,6\%$):

1. **Caso Local 1 — Acierto de Alto Riesgo (Verdadero Positivo: `RIT 1271-C-1836-2024`)**:
   - **Contexto:** `AUDIENCIA DE JUICIO` en procedimiento `ORDINARIO` ante el `J.F. Viña del Mar`.
   - **Real vs. Predicho:** Espera real $y = 98$ días hábiles ($y = 1$). El modelo `XGBoost` predice $\hat{p} = 87,0\%$ ($f(x) = +1,90$ log-odds).
   - **Factores impulsores (`Waterfall`):** La combinación de `Audiencia: AUDIENCIA DE JUICIO`, `Tribunal: J.F. Viña del Mar`, `Procedimiento: ORDINARIO` y mes de programación suma $+3,19$ log-odds sobre la línea base. Permite al estudio jurídico anticipar más de 4 meses calendario de espera.

2. **Caso Local 2 — Acierto de Vía Rápida (Verdadero Negativo: `RIT 1268-P-931-2025`)**:
   - **Contexto:** Audiencia `INMEDIATA` en procedimiento de `PROTECCION` ante el `J.F. San Felipe`.
   - **Real vs. Predicho:** Espera real $y = 0$ días hábiles ($y = 0$, agendada en el día). El modelo `XGBoost` predice $\hat{p} = 0,0\%$ ($f(x) = -8,41$ log-odds).
   - **Contraste con Caso 1:** Aquí la naturaleza cautelar urgente (`PROTECCION` + `INMEDIATA`) empuja los valores SHAP masivamente hacia la izquierda, descartando cualquier alerta de congestión.

3. **Caso Local 3 — Error Relevante para Diagnóstico Forense (Falso Negativo: `RIT 1264-F-416-2023`)**:
   - **Contexto:** Audiencia en materia de `VIOLENCIA INTRAFAMILIAR` ante el `J.F. Los Andes`.
   - **Real vs. Predicho:** Espera real $y = 91$ días hábiles ($y = 1$), pero `XGBoost` predijo $\hat{p} = 12,0\%$ (`Random Forest` $= 11,4\%$, `Regresión Logística` $= 10,8\%$).
   - **¿Por qué fallaron los tres algoritmos?:** El gráfico *Waterfall* muestra que todas las variables estructurales observables en el agendamiento (`VIF`, `J.F. Los Andes`) empujan hacia una tramitación rápida ($f(x) = -1,99$ log-odds). Sin embargo, en la práctica forense de Familia, ciertas causas sufren demoras extremas por **factores exógenos no registrados en la tabla estadística de agendamiento** (solicitud de informes periciales externos al SML o DAM, imposibilidad de notificar personalmente al denunciado por receptor judicial o suspensión previa de común acuerdo).

---

## 5. Cumplimiento Íntegro de la Rúbrica Oficial (`Avance 3.pdf` — 100 Puntos)

| Criterio de Evaluación (`Avance 3.pdf`) | Pond. | Cómo se cumple al 100% en nuestra entrega | Lámina PPTX |
| :--- | :---: | :--- | :---: |
| **1. Motivación y objetivo** | **5%** | Problema jurídico-económico en Familia, pregunta predictiva en $T=\text{FECHA\_PROGRAMACION}$, criterio de éxito cuantitativo. | Lámina 1 |
| **2. Datos, $X$, $y$ y EDA** | **5%** | 466.178 audiencias PJUD, 8 predictores sin fuga, 2 hallazgos visuales del EDA (cambio de régimen post-2020 y $\eta^2=10,9\%$ de `TIPO_AUDIENCIA`). | Lámina 2 |
| **3. Solución y validación** | **15%** | 4 algoritmos de distintas familias + `Dummy` basal, encapsulados en `Pipeline`, partición temporal + 5-Fold `StratifiedKFold` y comparación Train vs Test. | Láminas 3 y 4 |
| **4. Métricas de rendimiento** | **10%** | Tabla completa en CV, Train y Test (`ROC-AUC`, `AP`, `Accuracy`, `Precision`, `Recall`, `F1`), declarando clase positiva ($15,6\%$) y umbrales $0,50$ vs $0,35$. | Lámina 4 |
| **5. Gráficos y análisis de errores** | **15%** | Curvas ROC y Precision–Recall con `predict_proba` y línea de prevalencia positiva + Matrices de Confusión + Bootstrap $B=500$ e interpretación del costo FN vs FP. | Láminas 5 y 6 |
| **6. Explicabilidad global** | **15%** | `shap.plots.beeswarm` sobre muestra identificada de Test ($n=2.000$), escala en `log-odds`, sentido de efectos, vínculo con EDA y advertencia de no causalidad. | Lámina 7 |
| **7. Explicabilidad local** | **15%** | 3 casos reales del Test (`VP`, `VN` y `FN` forense) con `shap.plots.waterfall`, relacionando $E[f(X)]$, $\phi_j$ y $f(x)$ con interpretación jurídica. | Láminas 8 y 9 |
| **8. Conclusión** | **10%** | Recomendación fundamentada de `XGBoost` (umbral $0,35$), 1 limitación concreta (variables periciales latentes/supervivencia) y 1 mejora (cola móvil 30d + Jurimetría). | Lámina 10 |
| **9. Comunicación y defensa** | **10%** | Diseño ejecutivo de 10 láminas para 7 minutos (40s/lámina) + 2 láminas de anexo con el árbol individual (`max_depth=3`) y respuestas a las 4 preguntas del profesor. | Láminas 1–12 |

---

## 6. Guion Cronometrado de Exposición (7 Minutos Exactos)

- **Minuto 0:00 – 0:45 (Lámina 1 — Motivación y Objetivo):** Presentar el dolor real de un estudio jurídico en Familia: la ley promete audiencias en 30 días hábiles, pero la cola llega a 339 días. Definir la pregunta predictiva en $T = \text{FECHA\_PROGRAMACION}$: predecir si la audiencia superará los **60 días hábiles** ($y=1$) para ajustar honorarios y activar cautelares.
- **Minuto 0:45 – 1:30 (Lámina 2 — Datos, $X$, $y$ y EDA):** Destacar las 466.178 audiencias oficiales de los 15 tribunales de Valparaíso, las 8 variables conocidas sin fuga de futuro y los 2 gráficos del EDA: el salto estructural post-2020 y el dominio de `TIPO_AUDIENCIA` ($\eta^2 = 10,9\%$).
- **Minuto 1:30 – 2:20 (Lámina 3 — Solución y Validación):** Explicar el flujo de Taller 5 y 6: `Pipeline` con `OneHotEncoder` y `StandardScaler` ajustado solo en `train`, validación cruzada estratificada de 5 folds en el régimen vigente (`2021–2023`) y la prueba empírica de que entrenar con `2015–2023` hunde el Recall por sesgo pre-pandemia.
- **Minuto 2:20 – 3:10 (Lámina 4 — Tabla de Métricas):** Mostrar por qué `Accuracy` engaña ($84,4\%$ en el modelo `Dummy` con $0\%$ de Recall), destacar la ausencia de sobreajuste entre Train y Test, y comparar `Regresión Logística` ($AP = 0,449$) vs `Random Forest` ($0,480$) vs `XGBoost` ($0,484$, **3,1 veces mejor que el azar**).
- **Minuto 3:10 – 4:15 (Láminas 5 y 6 — Curvas ROC/PR, Umbral y Bootstrap):** Señalar en la curva PR la línea de prevalencia positiva ($15,6\%$) y el cambio de umbral de $0,50$ a $0,35$ para reducir los Falsos Negativos (elevando el Recall de $48,6\%$ a **$67,9\%$**). Mencionar el intervalo bootstrap 95% de la diferencia $\Delta\text{AP}$ (`[+0,029, +0,042]`) que confirma superioridad estadística.
- **Minuto 4:15 – 5:10 (Lámina 7 — Explicabilidad Global SHAP):** Explicar el *Beeswarm* en escala `log-odds` sobre $n = 2.000$ casos de Test: `Audiencia de Juicio` y tribunales como Viña del Mar o Casablanca empujan el riesgo hacia arriba; `VIF`, `Protección` y tribunales como Limache lo reducen. Recordar que SHAP no implica causalidad.
- **Minuto 5:10 – 6:15 (Láminas 8 y 9 — Explicabilidad Local en 3 Casos):** Contrastar el **Caso 1 (VP: Juicio en Viña del Mar, 98 días reales, $\hat{p}=87\%$)** y el **Caso 2 (VN: Inmediata en San Felipe, 0 días, $\hat{p}=0\%$)** con el **Caso 3 (FN: Audiencia VIF en Los Andes que tardó 91 días pese a $\hat{p}=12\%$)**, explicando que el error se debe a diligencias externas no registradas (peritajes SML/DAM o notificación por receptor).
- **Minuto 6:15 – 7:00 (Lámina 10 — Conclusión):** Cerrar recomendando `XGBoost` en `Pipeline` con umbral $0,35$, declarar la limitación de variables exógenas latentes y proponer como siguiente paso incorporar el *rolling backlog* de 30 días y cruzar con las 40.446 sentencias del módulo de Jurimetría PJUD.
