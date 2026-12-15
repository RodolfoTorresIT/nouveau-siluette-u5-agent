# SOVEREIGNTY & DATA PRIVACY SPECIFICATION (v2.0)
**Proyecto:** Agente Clínico y Triage Paraclínico — *Nouveau Siluette*  
**Autores:** Ing. SC Rodolfo Torres Lara 
**Curso:** Intel-AI for Future Workforce — Unit 5 (Agentic AI Local)  
**Estatus:** **LIBERACIÓN HÍBRIDA & SOBERANA APROBADA (Local-First / Resilient Fallback)**

---

## 1. DECLARACIÓN DE ARQUITECTURA HÍBRIDA Y CLASIFICACIÓN SOBERANA

Se clasifica el sistema agéntico de Nouveau Siluette bajo el estándar **Hybrid Resilient & Sovereign AI Architecture**.

- **Modo Estándar (Online / High Performance):** Inferencia mediante `gemini-3.5-flash-lite` y despacho de notificaciones vía Webhook MCP (`webhook.site`).
- **Modo Soberano (Offline / Air-Gapped Fallback):** Conmutación automática ante desconexión de red (Wi-Fi desactivado / fallo WAN). El razonamiento y las reglas de triage se ejecutan al 100% en Python local sobre el hardware del equipo (**Intel® Core™ i5-8250U, 32.0 GB RAM DDR4**).
- **Protección de Datos Médicos (NOM-004-SSA3-2012):** En ausencia de red WAN, ningún dato clínico o analítico paraclínico sale del equipo. El expediente se respalda en el archivo de auditoría local estructurado `audit_log.json`.

---

## 2. ESPECIFICACIÓN DEL ENTORNO DE HARDWARE Y AUDITORÍA DE RED

### 2.1 Perfil de Hardware Validado
- **Procesador (CPU):** Intel® Core™ i5-8250U CPU @ 1.60GHz (4 núcleos físicos, 8 subprocesadores lógicos, 6 MB Caché L3).
- **Memoria RAM:** 32.0 GB DDR4 (19.7 GB disponibles).
- **Binding de Interfaces:** Escucha y ejecución en interfaz de bucle de retorno local (`127.0.0.1`).

### 2.2 Verificación de Sockets y Red
```bash
# Verificación de interfaces locales y aislamiento
netstat -ano | findstr 127.0.0.1
```

### 2.3 Resistencia a Desconexión WAN (Prueba Wi-Fi Off)
El sistema ha sido probado y validado con las interfaces de red (Wi-Fi y Ethernet) deshabilitadas, logrando una funcionalidad del 100% en el triage clínico local, la aplicación del Guardrail y el almacenamiento de seguridad en `audit_log.json`.

---

## 3. GOBERNANZA HUMAN-IN-THE-LOOP (HITL)

- **Soberanía Médica Obligatoria:** Ni en modo online ni en modo offline el agente emite prescripciones finales de forma autónoma.
- **Punto de Interrupción:** El grafo de LangGraph se congela en el estado `PAUSADO en ('revision_medica',)` hasta recibir la confirmación y firma digital de la especialista (**Dra. María Itzel González Herrera, Cédula 6022375**), en estricto apego al marco **NIST AI RMF** y la **NOM-004-SSA3-2012**.

---

## 4. DECISIÓN FORMAL DE LIBERACIÓN

Se autoriza la liberación operacional de `main.py` (v2.0) al cumplir con los criterios de resiliencia híbrida, privacidad médica local y tolerancia a fallos sin red WAN en procesadores Intel.
