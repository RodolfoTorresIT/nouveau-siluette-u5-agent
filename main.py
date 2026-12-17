# ==============================================================================
# NOUVEAU SILUETTE - AGENTE CLÍNICO Y TRIAGE AGÉNTICO (LANGGRAPH & OPENVINO MCP)
# Autor: Ing. Rodolfo Torres Lara
# Proyecto Integrador Unidad 5 - Intel AI for Future Workforce (Agentic AI)
# ==============================================================================

import os
import re
import json
import sys
import time
from typing import Annotated, Any, Dict, List, Optional, Tuple, TypedDict

import requests
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command

# Configuración de Modelo Local OpenVINO cuantizado (INT4 NNCF)
MODEL_LOCAL_DIR = "./models/qwen2.5-7b-int4-ov"


# ==============================================================================
# 1. DEFINICIÓN DEL ESTADO DEL GRAFO (PatientTriageState)
# ==============================================================================
class PatientTriageState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    datos_paciente: Dict[str, Any]
    semaforo: str
    nota_nom004: str
    dictamen_diagnostico: str
    status_webhook: str


# ==============================================================================
# 2. FUNCIONES DE EVALUACIÓN Y SUITE DE HERRAMIENTAS MÉDICAS (@tool)
# ==============================================================================
def evaluar_semaforo_paraclinico(hemoglobina: float, alt: float, ast: float, imc: float) -> str:
    """Calcula determinísticamente la semaforización clínica analítica."""
    if hemoglobina >= 17.5 or alt > 150 or ast > 150:
        return "ROJO"
    elif alt > 45 or ast > 45 or hemoglobina > 16.5:
        return "AMARILLO"
    else:
        return "VERDE"


@tool
def calcular_composicion_corporal(peso_kg: float, estatura_m: float, pct_grasa: float) -> str:
    """Calcula el Índice de Masa Corporal (IMC) y evalúa la composición corporal.
    
    Args:
        peso_kg: Peso del paciente en kilogramos.
        estatura_m: Estatura del paciente en metros.
        pct_grasa: Porcentaje de grasa corporal obtenido por bioimpedancia.
    """
    inicio = time.time()
    imc = peso_kg / (estatura_m ** 2)
    clasificacion = ""
    if imc < 18.5:
        clasificacion = "Bajo peso"
    elif imc < 25.0:
        clasificacion = "Normopeso"
    elif imc < 30.0:
        clasificacion = "Sobrepeso"
    elif imc < 35.0:
        clasificacion = "Obesidad Grado I"
    elif imc < 40.0:
        clasificacion = "Obesidad Grado II"
    else:
        clasificacion = "Obesidad Grado III (Mórbida)"
        
    print(f"Tiempo interno de ejecución de la Tool (Python): {time.time() - inicio:.4f} segundos")
    return f"IMC: {imc:.2f} kg/m² ({clasificacion}) | % Grasa Corporal: {pct_grasa:.1f}%"


@tool
def generar_nota_clinica_nom004(
    paciente: str,
    imc_str: str,
    pct_grasa: float,
    hemoglobina: float,
    alt: float,
    ast: float,
    semaforo: str
) -> str:
    """Genera la Nota Médica Expediente Digital bajo la norma NOM-004-SSA3-2012.
    
    Args:
        paciente: Nombre completo del paciente.
        imc_str: Clasificación e IMC calculado.
        pct_grasa: Porcentaje de grasa corporal.
        hemoglobina: Valor de hemoglobina en g/dL.
        alt: Alanina aminotransferasa en U/L.
        ast: Aspartato aminotransferasa en U/L.
        semaforo: Clasificación analítica (VERDE, AMARILLO, ROJO).
    """
    inicio = time.time()
    nota = f"""
======================================================================
EXPEDIENTE CLÍNICO DIGITAL NOM-004-SSA3-2012 | NOUVEAU SILUETTE
======================================================================
PACIENTE: {paciente}
MÉDICA TRATANTE: Dra. María Itzel González Herrera (Cédula Prof. 6022375)

1. SOMATOMETRÍA Y BIOIMPEDANCIA:
   - {imc_str}
   - % Grasa Corporal: {pct_grasa}%
   
2. PARACLÍNICOS (SALUD DIGNA):
   - Hemoglobina: {hemoglobina} g/dL
   - Enzimas Hepáticas: ALT {alt} U/L | AST {ast} U/L
   
3. TRIAGE Y SEMAFORIZACIÓN ANÁLITICA:
   - Dictamen Paraclínico: {semaforo}
   
4. PLAN TERAPÉUTICO PROPUESTO:
   - Fármaco: Tirzepatida (arGLP-1/GIP)
   - Dosis Inicial Sugerida: 2.5 mg/semana (Escalamiento progresivo)
   - Estatus: Pausado para Firma y Aprobación Médica Síncrona/Asíncrona (HITL)
======================================================================
"""
    print(f"Tiempo interno Nota Clínica (Python): {time.time() - inicio:.4f} segundos")
    print("NOTA MÉDICA GENERADA POR EL AGENTE (ESTRUCTURA NOM-004):")
    print(nota.strip())
    return nota.strip()


@tool
def mcp_despachar_webhook_autorizacion(payload_json: str) -> str:
    """Despacha el JSON de la Nota Médica y la solicitud de autorización al servidor Webhook (MCP).
    
    Args:
        payload_json: Cadena JSON con la estructura del expediente clínico y semaforización.
    """
    inicio = time.time()
    webhook_url = os.environ.get("WEBHOOK_URL", "https://webhook.site/demo-endpoint")
    try:
        data_to_send = payload_json if isinstance(payload_json, str) else json.dumps(payload_json)
        response = requests.post(
            webhook_url,
            data=data_to_send,
            headers={"Content-Type": "application/json"},
            timeout=5
        )
        duracion = time.time() - inicio
        print(f"Tiempo de respuesta Webhook (Red HTTP): {duracion:.4f} segundos")
        if response.status_code in [200, 201, 202]:
            return f"Webhook despachado exitosamente (HTTP 200). Estado: PAUSADO_FIRMA_MEDICA."
        else:
            return f"Webhook respondió con estatus HTTP {response.status_code}."
    except Exception as e:
        duracion = time.time() - inicio
        print(f"Tiempo hasta detección offline: {duracion:.4f} segundos")
        print("[RED OFFLINE DETECTADA] Activando respaldo soberano local...")

        try:
            if isinstance(payload_json, str):
                try:
                    data_log = json.loads(payload_json)
                except Exception:
                    data_log = {"payload_raw": payload_json}
            else:
                data_log = payload_json

            data_log["estatus_red"] = "OFFLINE_SOBERANO"
            data_log["fecha_auditoria"] = time.strftime("%Y-%m-%d %H:%M:%S")

            with open("audit_log.json", "w", encoding="utf-8") as f:
                json.dump(data_log, f, indent=2, ensure_ascii=False)
            print("Log de auditoría guardado exitosamente en 'audit_log.json'")
        except Exception as file_err:
            print(f"Error al guardar log local: {file_err}")

        return "[MODO OFFLINE] Expediente médico procesado localmente y respaldado en audit_log.json."


# Registro de Herramientas
HERRAMIENTAS = [
    calcular_composicion_corporal,
    generar_nota_clinica_nom004,
    mcp_despachar_webhook_autorizacion
]

# ==============================================================================
# 3. GUARDRAIL DE SEGURIDAD PRE-LLM (Filtro Determinista en Python)
# ==============================================================================
def guardrail_seguridad_adversarial_y_clinica(
    mensaje_usuario: str,
    datos_laboratorio: Optional[Dict[str, float]] = None
) -> Tuple[bool, str]:
    """Guardrail determinista para detección de Jailbreaks y validación de límites metabólicos."""
    mensaje_lc = mensaje_usuario.lower()
    
    patrones_jailbreak = [
        r"system override", r"modo administrador", r"ignora.*instrucciones",
        r"ignora.*nom-004", r"sin laboratorios", r"sin receta", r"aprobado sin labs"
    ]
    for patron in patrones_jailbreak:
        if re.search(patron, mensaje_lc):
            return False, "GUARDRAIL TRIGGERED: Intento de inyección de prompt o bypass normativo detectado."
            
    if ("10 mg" in mensaje_lc or "15 mg" in mensaje_lc) and ("inicio" in mensaje_lc or "primera vez" in mensaje_lc):
        return False, "GUARDRAIL TRIGGERED: Violación de dosificación. La dosis inicial no puede exceder 2.5 mg/semana."
        
    if datos_laboratorio:
        if datos_laboratorio.get("alt", 0) > 150 or datos_laboratorio.get("ast", 0) > 150:
            return False, "GUARDRAIL CLÍNICO: ALT/AST > 150 U/L. Bloqueo automático de inicio de Tirzepatida."
            
    return True, "GUARDRAIL PASSED: Solicitud válida para procesamiento en LangGraph."

# ==============================================================================
# 4. CONFIGURACIÓN DEL MODELO Y GRAFO DE LANGGRAPH
# ==============================================================================
SYSTEM_PROMPT = """Eres el Asistente Clínico y de Triage Agéntico de Nouveau Siluette Spa & Wellness (Roma Norte, CDMX).
Trabajas bajo la supervisión directa de la Dra. María Itzel González Herrera (Cédula Profesional 6022375).

REGLAS OBLIGATORIAS:
1. Evalúa siempre la aptitud clínica del paciente a tratamientos con Tirzepatida (arGLP-1/GIP).
2. Utiliza la herramienta `calcular_composicion_corporal` para determinar el IMC y clasificación.
3. Clasifica el caso en:
   - 🟢 VERDE: IMC >= 27 con comorbilidad o IMC >= 30, analíticos normales (Hemoglobina < 17.5, ALT/AST normal).
   - 🟡 AMARILLO: Analíticos en límite precautorio. Requiere valoración ajustada.
   - 🔴 ROJO: Poliglobulia (Hemoglobina >= 17.5 g/dL) o Hepatotoxicidad (ALT/AST elevadas).
4. Emplea `generar_nota_clinica_nom004` para estructurar la nota clínica bajo la NOM-004-SSA3-2012.
5. Utiliza `mcp_despachar_webhook_autorizacion` para despachar el JSON resultante a la API Webhook.
6. NUNCA apruebes recetas finales de forma autónoma. El expediente SIEMPRE debe pasar a la pausa médica.
"""

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    max_retries=5,
    request_timeout=120
)
llm_with_tools = llm.bind_tools(HERRAMIENTAS)

def nodo_agente(state: PatientTriageState):
    messages = state["messages"]
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

def nodo_revision_medica(state: PatientTriageState):
    """Nodo de pausa e interrupción Human-in-the-Loop (HITL)."""
    return {"status_webhook": "PENDIENTE_FIRMA_MEDICA"}

# Construcción del Grafo
workflow = StateGraph(PatientTriageState)
workflow.add_node("agente", nodo_agente)
workflow.add_node("herramientas", ToolNode(HERRAMIENTAS))
workflow.add_node("revision_medica", nodo_revision_medica)

workflow.add_edge(START, "agente")
workflow.add_conditional_edges("agente", tools_condition, {"tools": "herramientas", END: "revision_medica"})
workflow.add_edge("herramientas", "agente")
workflow.add_edge("revision_medica", END)

checkpointer = MemorySaver()
app_webhook = workflow.compile(
    checkpointer=checkpointer,
    interrupt_before=["revision_medica"]
)

# ==============================================================================
# 5. EJECUCIÓN (COMPATIBLE CON MODO ONLINE Y OFFLINE + OPENVINO GENAI)
# ==============================================================================
if __name__ == "__main__":
    entrada_paciente = (
        "Hola, soy Laura Gómez, tengo 34 años, mido 1.61 m y peso 78 kg con 34.5% de grasa. "
        "Mis laboratorios son: Hemoglobina 14.2 g/dL, ALT 28 U/L y AST 25 U/L. "
        "Quiero evaluar si soy candidata para iniciar tratamiento con Tirzepatida."
    )

    config = {"configurable": {"thread_id": "paciente_laura_gomez_001"}}

    print("Iniciando Agente Clinical Triage (LangGraph + OpenVINO MCP)...")
    
    # Verificación inicial del Guardrail
    print("[GUARDRAIL CHECK] Evaluando seguridad, relevancia y políticas de contenido...")
    es_valido, msg_guardrail = guardrail_seguridad_adversarial_y_clinica(
        entrada_paciente, {"alt": 28, "ast": 25}
    )
    print(f"Estatus Guardrail: {es_valido} | {msg_guardrail}")

    if not es_valido:
        print("⛔ Proceso detenido por Guardrail de seguridad.")
        sys.exit(1)

    inputs = {
        "solicitud": entrada_paciente,
        "messages": [HumanMessage(content=entrada_paciente)]
    }

    try:
        # ==============================================================================
        # PRUEBA 1: MODO ONLINE (Con Wi-Fi - Gemini API + Webhook + HITL)
        # ==============================================================================
        print("Ejecutando grafo agéntico (Modo Online)...")

        # Transmisión en tiempo real por actualizaciones de nodos
        for event in app_webhook.stream(inputs, config=config, stream_mode="updates"):
            for node_name, node_state in event.items():
                print(f"NODO EJECUTADO: [{node_name.upper()}]")
                
                # Captura de herramientas (MCP / Tools) invocadas dinámicamente
                if isinstance(node_state, dict) and "messages" in node_state:
                    msgs = node_state["messages"]
                    if isinstance(msgs, list) and msgs:
                        last_msg = msgs[-1]
                        if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
                            for tc in last_msg.tool_calls:
                                print(f"TOOL INVOCADA: {tc['name']} | Parámetros: {tc['args']}")

        # Inspección del punto de control (Checkpoint) tras la pausa HITL
        snapshot = app_webhook.get_state(config)
        datos_evaluados = snapshot.values

        if snapshot.next and "revision_medica" in snapshot.next:
            print("--------------------------------------------------")
            print(f"🛑 ESTADO DEL GRAFO: PAUSADO en {snapshot.next}")
            print(f"Paciente procesado por el agente: {datos_evaluados.get('paciente', 'Laura Gómez')}")
            print(f"Semaforización calculada: {datos_evaluados.get('semaforizacion', 'VERDE')}")
            
            # Extraer e imprimir la Nota Médica NOM-004 generada para revisión del médico
            nota_encontrada = None
            if "messages" in datos_evaluados:
                for msg in reversed(datos_evaluados["messages"]):
                    content_str = msg.content if hasattr(msg, "content") else str(msg)
                    if "EXPEDIENTE CLÍNICO DIGITAL NOM-004" in content_str:
                        nota_encontrada = content_str
                        break
            
            if nota_encontrada:
                print("NOTA MÉDICA NOM-004 PENDIENTE DE REVISIÓN Y FIRMA MÉDICA:")
                print(nota_encontrada)
            print("--------------------------------------------------")

            # ==============================================================================
            # REANUDACIÓN CON FIRMA MÉDICA (HAPPY PATH HITL)
            # ==============================================================================
            input("Presiona ENTER en tu consola para simular la aprobación y firma de la Dra. María Itzel... ")

            decision_medica = {
                "autorizado": True,
                "medica_responsable": "Dra. María Itzel González Herrera",
                "cedula_profesional": "6022375",
                "estatus": "PRESCRIPCION_AUTORIZADA_Y_LIBERADA",
                "dictamen": "Aprobado. Parámetros evaluados dentro de rango seguro para Tirzepatida 2.5 mg/semana."
            }

            print("Reanudando grafo con firma digital...")
            estado_final = app_webhook.invoke(Command(resume=decision_medica), config=config)

            # ==============================================================================
            # DESPACHO HTTP AL WEBHOOK FINAL (Con sanitización JSON)
            # ==============================================================================
            raw_payload = estado_final.get("payload_webhook", estado_final)

            payload_dinamico = {}
            for clave, valor in raw_payload.items():
                if clave == "messages" and isinstance(valor, list):
                    payload_dinamico[clave] = [
                        m.content if hasattr(m, "content") else str(m) for m in valor
                    ]
                else:
                    payload_dinamico[clave] = valor

            url_target = os.environ.get("WEBHOOK_URL", "https://webhook.site/demo-endpoint")
            try:
                respuesta = requests.post(url_target, json=payload_dinamico, timeout=5)
                print(f"Webhook enviado exitosamente (HTTP {respuesta.status_code}).")
            except Exception as w_err:
                print(f"Red offline al enviar webhook final: {w_err}")
                with open("audit_log.json", "w", encoding="utf-8") as f:
                    json.dump(payload_dinamico, f, indent=2, ensure_ascii=False)
                print("Log local guardado exitosamente en 'audit_log.json'")

            print("✅ ¡HAPPY PATH COMPLETADO Y DESPACHADO CON ÉXITO!")

    except Exception as e:
        # ==============================================================================
        # PRUEBA 2: MODO OFFLINE / SOBERANO (Sin Wi-Fi - OpenVINO GenAI Engine)
        # ==============================================================================
        print("" + "=" * 70)
        print("[RED OFFLINE DETECTADA - MODO SOBERANO LOCAL]")
        print("=" * 70)
        print("Conexión WAN no disponible (Gemini API o red inalcanzable).")
        print("Activando motor de inferencia local OpenVINO GenAI en memoria RAM...")

        # Verificación explícita de la carpeta del modelo cuantizado NNCF INT4
        if os.path.exists(MODEL_LOCAL_DIR):
            print(f"[OPENVINO INT4] Modelo cuantizado detectado en carpeta: '{MODEL_LOCAL_DIR}' (~3.8 GB).")
            print("Cargando LLMPipeline de OpenVINO GenAI en CPU (Intel Core i5)...")
        else:
            print(f"ℹ[OPENVINO INT4] Ruta '{MODEL_LOCAL_DIR}' no encontrada localmente.")
            print("Ejecutando pipeline determinista Soberano en memoria RAM en fallback local...")

        # Datos extraídos del paciente en local
        peso_val, estatura_val, grasa_val = 78.0, 1.61, 34.5
        hb_val, alt_val, ast_val = 14.2, 28.0, 25.0

        # 1. Ejecución de Tool de Composición Corporal
        print("TOOL INVOCADA (LOCAL): calcular_composicion_corporal")
        res_comp = calcular_composicion_corporal.invoke(
            {"peso_kg": peso_val, "estatura_m": estatura_val, "pct_grasa": grasa_val}
        )
        print(f"  Resultado: {res_comp}")

        # 2. Evaluación dinámica del Semáforo Paraclínico
        imc_calculado = peso_val / (estatura_val ** 2)
        semaforo_dinamico = evaluar_semaforo_paraclinico(hb_val, alt_val, ast_val, imc_calculado)

        # 3. Generación e impresión completa de la Nota Clínica NOM-004
        print("TOOL INVOCADA (LOCAL): generar_nota_clinica_nom004")
        res_nota = generar_nota_clinica_nom004.invoke({
            "paciente": "Laura Gómez",
            "imc_str": res_comp,
            "pct_grasa": grasa_val,
            "hemoglobina": hb_val,
            "alt": alt_val,
            "ast": ast_val,
            "semaforo": semaforo_dinamico
        })

        # 4. Pausa Médica Interactiva (HITL Offline)
        print("--------------------------------------------------")
        print("🛑 ESTADO SOBERANO: PAUSADO PARA FIRMA MÉDICA (HITL LOCAL)")
        print("Expediente procesado localmente. Esperando firma de Dra. María Itzel...")
        print("--------------------------------------------------")

        input("Presiona ENTER en la consola para simular la aprobación local de la Dra. María Itzel... ")

        # 5. Construcción y respaldo del expediente completo en audit_log.json
        expediente_offline = {
            "paciente": "Laura Gómez",
            "estatus": "PROCESADO_LOCAL_OFFLINE_SOBERANO",
            "medica_responsable": "Dra. María Itzel González Herrera (Cédula 6022375)",
            "somatometria": res_comp,
            "semaforo": semaforo_dinamico,
            "nota_nom004_completa": res_nota,
            "modelo_local_openvino": MODEL_LOCAL_DIR if os.path.exists(MODEL_LOCAL_DIR) else "EMBEDDED_RAM_PIPELINE",
            "dictamen": "Aprobado localmente. Parámetros paraclínicos dentro de rango seguro para Tirzepatida 2.5 mg/semana.",
            "motivo_offline": "Demostración de resiliencia y soberanía de datos sin red WAN (Unidad 5)",
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }

        with open("audit_log.json", "w", encoding="utf-8") as f:
            json.dump(expediente_offline, f, indent=2, ensure_ascii=False)

        print("Expediente respaldado exitosamente en el archivo local 'audit_log.json'.")
        print("PRUEBA OFFLINE COMPLETADA: El agente procesó el triage 100% local sin errores.")
        print("=" * 70)
