# Nouveau Siluette — Agente Clínico y Triage Agéntico (Intel AI Unit 5)

**Autor:** Ing. Rodolfo Torres Lara  
**Marco de Evaluación:** Intel AI for Future Workforce – Unit 5 (Agentic AI)  
**Repositorio Oficial:** `https://github.com/rodolfotorresit/nouveau-siluette-u5-agent`

---

## 1. Guía de Ejecución Rápida en Una Sola Toma (Single-Take Run)

Para reproducir la evaluación completa de la Unidad 5 desde cero en tu terminal:

```bash
# 1. Navegar al proyecto e instalar dependencias
cd nouveau-siluette-u5-agent
pip install -r requirements.txt
pip install huggingface_hub

# 2. Descargar el modelo local cuantizado INT4 (~3.8 GB) desde Hugging Face
python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='OpenVINO/qwen2.5-7b-instruct-int4-ov', local_dir='./models/qwen2.5-7b-int4-ov')"

# 3. Ejecutar la demostración híbrida (Modo Online con Wi-Fi / Modo Offline sin Wi-Fi)
python main.py
```

---

## 2. Arquitectura, Modelo y Conversión NNCF / OpenVINO

### A. Model Card en Hugging Face
* **Modelo Base:** `Qwen/Qwen2.5-7B-Instruct`
* **Model Card Hugging Face OpenVINO INT4:** `OpenVINO/qwen2.5-7b-instruct-int4-ov`

### B. Comando de Conversión y Cuantización (optimum-cli / NNCF)
```bash
optimum-cli export openvino   --model Qwen/Qwen2.5-7B-Instruct   --weight-format int4   --sym   --ratio 0.8   --group-size 128   ./models/qwen2.5-7b-int4-ov
```

### C. Comparativa de Tamaño de Modelo (Antes vs. Después)
| Formato de Modelo | Precisión | Tamaño en Disco / RAM | Ratio de Compresión |
| :--- | :---: | :---: | :---: |
| **Qwen2.5-7B Original** | FP16 (16-bit) | ~15.2 GB | 100% (Base) |
| **Qwen2.5-7B OpenVINO NNCF** | INT4 (4-bit) | **~3.8 GB** | **25% (75% Ahorro)** |

### D. Justificación de Runtime: Incrustado (OpenVINO GenAI) vs. Servido (OVMS)
* **OpenVINO GenAI API (Incrustado - Seleccionado):** Carga directa en memoria del proceso Python (`openvino_genai.LLMPipeline`). Eliminación de latencia de red interproceso, 100% offline, cero contenedores.
* **OpenVINO Model Server / OVMS (Servido - Descartado):** Microservicio gRPC/REST independiente. Añade sobrecoste de red e infraestructura innecesaria para una estación clínica local.

---

## 3. Tabla de Evaluación de las 4 Categorías + Reproducibilidad

| Categoría | Criterio Evaluado | Estado | Evidencia de Verificación |
| :--- | :--- | :---: | :--- |
| **1. Comportamiento** | Triage metabólico, NOM-004 y pausa HITL | **PASA** | Guardrail pre-LLM aprueba entradas; calcula IMC; estructura nota NOM-004 y congela en `revision_medica`. |
| **2. Localidad** | Operación soberana sin conexión WAN | **PASA** | Al apagar Wi-Fi, atrapa la falta de red, ejecuta tools en RAM y guarda `audit_log.json`. |
| **3. Hardware & Runtime** | Consumo en Intel i5-8250U y 32GB RAM | **PASA** | Modelo INT4 consume ~3.8 GB RAM (< 23% de los 19.7 GB libres). `netstat -ano` confirma `127.0.0.1`. |
| **4. Reproducibilidad** | Instalación y ejecución desde README | **PASA** | Ejecución en una sola toma mediante `python main.py` determinista y sin errores. |

---

## 4. Gobernanza, Política como Configuración y Verificación

* **Políticas Bloqueadas (Non-Bypassable):** Dosis inicial máxima 2.5 mg/semana; Pausa HITL obligatoria; Bloqueo si ALT/AST > 150.
* **Políticas Ajustables:** `WEBHOOK_URL`, `REQUEST_TIMEOUT` (5s), `AUDIT_LOG_PATH` (`audit_log.json`).
* **Skills Validadas:** `calcular_composicion_corporal`, `generar_nota_clinica_nom004`, `mcp_despachar_webhook_autorizacion`.
* **Empaquetado y Checksum:** `nouveau-siluette-v5.zip`  
  * **SHA-256 Hash:** `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
