import json
import boto3
import os
import time
import logging

from botocore.config import Config

# --------------------------------------------------
# CONFIGURACIÓN
# --------------------------------------------------

logger = logging.getLogger()
logger.setLevel(logging.INFO)

REGION = "eu-north-1"

MODEL_ID = os.environ.get(
    "BEDROCK_MODEL_ID",
    "eu.amazon.nova-2-lite-v1:0"
)

sdk_config = Config(
    connect_timeout=2,
    read_timeout=15,
    retries={"total_max_attempts": 1}
)

bedrock = boto3.client(
    "bedrock-runtime",
    region_name=REGION,
    config=sdk_config
)

CATEGORIAS = [
    "siniestro",
    "poliza",
    "recibos",
    "asistencia",
    "documentacion"
]

PRIORIDADES = ["alta", "media", "baja"]

# --------------------------------------------------
# SALIDA ESTRUCTURADA CON TOOL CONFIG
# --------------------------------------------------

TOOL_CONFIG = {
    "tools": [
        {
            "toolSpec": {
                "name": "clasificar_incidencia",
                "description": (
                    "Clasifica una incidencia de seguros "
                    "y devuelve categoría, prioridad "
                    "y respuesta para el cliente."
                ),
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "categoria": {
                                "type": "string",
                                "enum": CATEGORIAS
                            },
                            "prioridad": {
                                "type": "string",
                                "enum": PRIORIDADES
                            },
                            "respuesta": {
                                "type": "string"
                            }
                        },
                        "required": [
                            "categoria",
                            "prioridad",
                            "respuesta"
                        ],
                        "additionalProperties": False
                    }
                }
            }
        }
    ],
    "toolChoice": {
        "tool": {
            "name": "clasificar_incidencia"
        }
    }
}

# --------------------------------------------------
# REGISTRO DE ERRORES CONTROLADOS
# --------------------------------------------------

def error_controlado(status, mensaje, codigo):

    logger.warning(
        "ERROR_VALIDACION: %s",
        json.dumps({
            "codigo": codigo,
            "mensaje": mensaje,
            "status": status
        }, ensure_ascii=False)
    )

    return respuesta(status, {
        "error": mensaje
    })


# --------------------------------------------------
# FUNCIÓN PRINCIPAL
# --------------------------------------------------

def lambda_handler(event, context):

    inicio_total = time.perf_counter()

    try:

        # 1. Obtener y validar el cuerpo

        body = event.get("body", event)

        if isinstance(body, str):
            try:
                body = json.loads(body)
            except json.JSONDecodeError:
                return error_controlado(
                    400,
                    "JSON inválido",
                    "JSON_INVALIDO"
                )

        if not isinstance(body, dict):
            return error_controlado(
                400,
                "El cuerpo debe ser un objeto JSON",
                "CUERPO_NO_VALIDO"
            )

        texto = body.get("texto", "")

        if not isinstance(texto, str) or not texto.strip():
            return error_controlado(
                400,
                "El campo texto es obligatorio",
                "TEXTO_OBLIGATORIO"
            )

        if len(texto) > 1000:
            return error_controlado(
                400,
                "El texto supera los 1000 caracteres",
                "TEXTO_EXCESIVO"
            )

        # 2. Comprobar el tiempo restante

        tiempo_restante = (
            context.get_remaining_time_in_millis() / 1000
        )

        if tiempo_restante < 20:
            return error_controlado(
                504,
                "Tiempo insuficiente para procesar la petición",
                "TIEMPO_INSUFICIENTE"
            )

        # 3. Preparar el prompt

        prompt = f"""
        Eres un asistente especializado en seguros de automóvil.

        Clasifica la siguiente incidencia utilizando exclusivamente
        las categorías y prioridades permitidas en la estructura.

        Incidencia:
        {texto}
        """

        # 4. Invocar Bedrock y medir su latencia

        inicio_modelo = time.perf_counter()

        response = bedrock.converse(
            modelId=MODEL_ID,
            messages=[
                {
                    "role": "user",
                    "content": [{"text": prompt}]
                }
            ],
            inferenceConfig={
                "maxTokens": 300,
                "temperature": 0.1
            },
            toolConfig=TOOL_CONFIG
        )

        latencia_modelo = round(
            time.perf_counter() - inicio_modelo, 4
        )

        # 5. Recuperar consumo de tokens

        usage = response.get("usage", {})

        tokens_entrada = usage.get("inputTokens", 0)
        tokens_salida = usage.get("outputTokens", 0)

        # 6. Extraer la respuesta estructurada

        contenido = response["output"]["message"]["content"]

        resultado = None

        for bloque in contenido:
            if "toolUse" in bloque:
                tool_use = bloque["toolUse"]

                if tool_use.get("name") == "clasificar_incidencia":
                    resultado = tool_use.get("input")
                    break

        if not isinstance(resultado, dict):
            raise ValueError(
                "Bedrock no devolvió la estructura esperada"
            )

        # 7. Validar nuevamente el resultado

        if resultado.get("categoria") not in CATEGORIAS:
            raise ValueError("Categoría no válida")

        if resultado.get("prioridad") not in PRIORIDADES:
            raise ValueError("Prioridad no válida")

        if not isinstance(resultado.get("respuesta"), str):
            raise ValueError("Respuesta no válida")

        if not resultado["respuesta"].strip():
            raise ValueError("La respuesta está vacía")

        # 8. Calcular duración total

        duracion_total = round(
            time.perf_counter() - inicio_total, 4
        )

        # 9. Registrar métricas en CloudWatch

        metricas = {
            "latencia_total_segundos": duracion_total,
            "latencia_modelo_segundos": latencia_modelo,
            "tokens_entrada": tokens_entrada,
            "tokens_salida": tokens_salida,
            "modelo": MODEL_ID,
            "estado": "correcto"
        }

        logger.info(
            "METRICAS: %s",
            json.dumps(metricas, ensure_ascii=False)
        )

        # 10. Devolver respuesta

        resultado["latencia_total_segundos"] = duracion_total
        resultado["latencia_modelo_segundos"] = latencia_modelo
        resultado["tokens_entrada"] = tokens_entrada
        resultado["tokens_salida"] = tokens_salida

        return respuesta(200, resultado)

    except Exception:

        logger.exception("ERROR_PROCESAMIENTO")

        duracion_total = round(
            time.perf_counter() - inicio_total, 4
        )

        logger.error(
            "METRICAS_ERROR: %s",
            json.dumps({
                "latencia_total_segundos": duracion_total,
                "estado": "error"
            })
        )

        return respuesta(502, {
            "error": "No se pudo procesar la incidencia"
        })


# --------------------------------------------------
# RESPUESTA HTTP
# --------------------------------------------------

def respuesta(status, body):

    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(
            body,
            ensure_ascii=False
        )
    }
