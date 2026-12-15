# 📦 SOFTWARE BILL OF MATERIALS (SBOM v2.0)
**Proyecto:** Nouveau Siluette — Agente Clínico Híbrido & Soberano  
**Autor:** Ing. SC Rodolfo Torres Lara
**Estándar:** CycloneDX / SPDX Compliant (Lite Specification)  

---

## 1. COMPONENTES PRINCIPALES Y DEPENDENCIAS DE PYTHON

| Nombre del Paquete | Versión | Licencia | Propósito en el Sistema |
| :--- | :---: | :---: | :--- |
| `python` | 3.12.x / 3.14.x | PSF | Entorno de ejecución principal |
| `langgraph` | 0.2.x | MIT | Orquestación del Grafo Dirigido (DAG), Checkpointer y soporte HITL |
| `langchain-core` | 0.3.x | MIT | Mensajes (`HumanMessage`, `SystemMessage`), herramientas (`@tool`) |
| `langchain-google-genai` | 2.0.x | MIT | Interfaz de modelo Gemini API (`gemini-3.5-flash-lite`) |
| `requests` | 2.32.x | Apache 2.0 | Cliente HTTP para despacho MCP Webhook y gestión de timeouts |
| `pydantic` | 2.9.x | MIT | Validación de esquemas y estructuras TypedDict de estado |
| `openvino-genai` | 2024.5.0 | Apache 2.0 | Engine de inferencia local de respaldo optimizado para Intel |
| `nncf` | 2.14.0 | Apache 2.0 | Neural Network Compression Framework (Soporte Cuantización INT4) |

---

## 2. ARQUITECTURA DE PERFIL DE HARDWARE LOCAL

- **Procesador Objetivo:** Intel® Core™ i5-8250U CPU @ 1.60GHz (4 Núcleos, 8 Hilos, 6 MB Caché L3).
- **Memoria RAM Requerida:** 32.0 GB DDR4 (Consumo máximo del agente en modo local: ~3.8 GB en RAM, < 23% del disponible).
- **Almacenamiento Persistente:** SSD NVMe M.2 (Respaldo local de auditoría en `audit_log.json`).

---

## 3. AUDITORÍA DE SEGURIDAD Y PRIVACIDAD DE DEPENDENCIAS

- **Exposición de Credenciales:** 0 llaves de API o tokens expuestos en código plano (uso de `os.environ.get`).
- **Resiliencia de Red:** Tolerancia a caídas con manejo explícito de excepciones (`try/except`) en `httpx`/`requests`.
