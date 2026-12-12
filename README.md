# Proyecto 17 – Serverless AI: AWS Bedrock + Lambda

## 1. Descripción del proyecto

Construcción de una API de inteligencia artificial serverless para clasificar incidencias ficticias de seguros de automóvil.

La solución recibe una incidencia mediante una petición HTTP, valida los datos, invoca un modelo de Amazon Bedrock y devuelve una respuesta estructurada en JSON.

El sistema clasifica las incidencias según:

- **Categoría:** siniestro, póliza, recibos, asistencia o documentación.
- **Prioridad:** alta, media o baja.
- **Respuesta:** mensaje dirigido al cliente.

## 2. Arquitectura

La solución utiliza los siguientes servicios de AWS:

1. **Amazon API Gateway (HTTP API):** expone el endpoint HTTPS y gestiona la autenticación IAM.
2. **AWS Lambda:** valida la petición, invoca el modelo y valida la respuesta.
3. **Amazon Bedrock:** ejecuta el modelo de lenguaje.
4. **Amazon CloudWatch:** almacena los registros y las métricas de ejecución.

Flujo de funcionamiento:

Cliente → API Gateway (IAM/SigV4) → Lambda → Amazon Bedrock → Lambda → Respuesta JSON.

## 3. Configuración

| Parámetro | Configuración |
|---|---|
| Región | eu-north-1 |
| Función Lambda | clasificador-incidencias-seguros |
| Runtime | Python 3.13 |
| Memoria Lambda | 128 MB |
| Timeout Lambda | 24 segundos |
| Modelo | eu.amazon.nova-2-lite-v1:0 |
| Variable de entorno | BEDROCK_MODEL_ID |
| API Gateway | HTTP API |
| Método y ruta | POST /clasificar |
| Autenticación | AWS IAM |
| Formato de integración | Payload 2.0 |

La función utiliza el SDK de AWS para Python (Boto3).

## 4. Seguridad y permisos

La API utiliza autenticación IAM y firma de peticiones AWS Signature Version 4 (SigV4).

Se han configurado permisos para:

- Permitir a la identidad cliente invocar la ruta de API Gateway mediante `execute-api:Invoke`.
- Permitir a Lambda invocar el modelo mediante `bedrock:InvokeModel`.
- Limitar los permisos de Bedrock al perfil de inferencia y al modelo base correspondientes.

Las credenciales temporales se utilizan mediante variables de entorno y no se incluyen en el repositorio.

## 5. Validaciones y control de errores

La función Lambda incorpora las siguientes validaciones:

- Comprobación de que el cuerpo recibido es un objeto JSON.
- Validación del campo obligatorio `texto`.
- Rechazo de textos vacíos.
- Límite máximo de 1.000 caracteres.
- Comprobación del tiempo restante de ejecución.
- Validación de la categoría, prioridad y respuesta devueltas por el modelo.

Se utiliza `toolConfig` para solicitar una salida estructurada y se vuelve a validar el resultado dentro de Lambda.

Los errores de entrada generan respuestas controladas HTTP 400. La falta de tiempo genera HTTP 504 y los errores generales de procesamiento devuelven HTTP 502.

## 6. Pruebas realizadas

Se han realizado pruebas de:

- Invocación directa de Lambda.
- Integración de API Gateway con Lambda.
- Autenticación IAM mediante peticiones firmadas SigV4.
- Clasificación correcta de incidencias.
- Validación de textos vacíos y entradas incorrectas.
- Registro de errores en CloudWatch.
- Comprobación de las métricas de ejecución.

Endpoint:

`https://1zuvesuwlb.execute-api.eu-north-1.amazonaws.com/clasificar`

Ejemplo de petición:

```json
{
  "texto": "He tenido un accidente con otro vehículo y necesito comunicar el siniestro."
}
```

La respuesta contiene la categoría, prioridad, mensaje de respuesta, latencia y consumo de tokens.

## 7. Observabilidad y rendimiento

Se registran en CloudWatch:

- Latencia total.
- Latencia de invocación del modelo.
- Tokens de entrada.
- Tokens de salida.
- Modelo utilizado.
- Estado de procesamiento.
- Errores de validación y procesamiento.

Se han identificado arranques en frío mediante el campo `Init Duration` de los registros `REPORT` de Lambda y se han comparado con ejecuciones calientes.

Las mediciones se han obtenido mediante ejecuciones reales del servicio.

## 8. Estimación de costes

Se ha elaborado una estimación para 1.000 peticiones teniendo en cuenta:

- Tokens de entrada y salida de Amazon Bedrock.
- Duración y memoria de AWS Lambda.
- Solicitudes de API Gateway.
- Registros de CloudWatch.

La estimación se basa en las mediciones observadas y en las tarifas y condiciones de uso consideradas para la región `eu-north-1`. Los costes efectivos dependerán del consumo real, las tarifas vigentes y la elegibilidad para los niveles gratuitos.

No se han ejecutado 1.000 peticiones reales.

## 9. Límites y decisiones de arquitectura

Se han establecido límites de entrada, tokens de salida, reintentos, tiempo de ejecución y concurrencia.

La configuración de timeouts busca que Lambda pueda controlar los errores antes de que se agote el tiempo de integración de API Gateway.

Para cargas de trabajo más largas podrían utilizarse arquitecturas asíncronas con SQS o Step Functions.

Para streaming se podría estudiar una integración compatible con `ConverseStream`. Para tráfico sostenido o requisitos de latencia más estrictos podrían valorarse otras opciones de despliegue y capacidad.

## 10. Alternativas en otros proveedores cloud

**Microsoft Azure**

Azure Functions junto con Azure AI Foundry permitiría construir una solución equivalente. Para procesos largos o asíncronos podrían utilizarse colas y servicios de orquestación.

**Google Cloud**

Cloud Run o Cloud Functions, junto con Vertex AI, permitirían implementar una arquitectura equivalente. Cloud Run sería especialmente interesante para servicios que necesiten mayor control del entorno de ejecución o tráfico sostenido.

La elección dependería de los requisitos de latencia, streaming, duración de las tareas, volumen de peticiones y costes.

## 11. Estructura del proyecto

```text
proyecto 17/
│
├── evidencias/
│   └── Capturas de configuración, pruebas y métricas
│
├── lambda_function.py
│
├── README.md
│
└── .gitignore
```

Los documentos de consulta del profesor se conservan fuera de la entrega.

## 12. Limpieza de recursos

Antes de finalizar el proyecto se revisarán los recursos desplegados en AWS para evitar costes innecesarios.

Se documentará la eliminación de los recursos que ya no sean necesarios, conservando las evidencias y la documentación del proyecto.

---

**Proyecto:** 17 – Serverless AI  
**Tecnologías:** AWS Bedrock, AWS Lambda, API Gateway, Boto3, Python y CloudWatch.