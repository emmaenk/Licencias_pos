# Licensing Server (FastAPI + MariaDB)

Servidor de licenciamiento diseñado para ser hosteado en un VPS, con soporte para bloqueo de hardware (HWID) y respuestas firmadas con JWT.

## Requisitos
- Python 3.9+
- MariaDB / MySQL
- Dependencias: `pip install -r requirements.txt`

## Configuración
1. Crea una base de datos en MariaDB: `CREATE DATABASE licensing_db;`
2. Edita el archivo `.env` con tus credenciales de base de datos y llaves secretas.

## Ejecución
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Endpoints Principales

### 1. `/activate` (POST)
**Uso**: Primer arranque del software cliente.
**Payload**:
```json
{
  "license_key": "UUID-V4-KEY",
  "hwid": "HUELLE-UNICA-DEL-PC"
}
```
- Si el `hwid_locked` está vacío, se "casa" con el HWID enviado.
- Devuelve un JWT válido por 30 días (Vitalicia) o 7 días (Suscripción).

### 2. `/validate` (POST)
**Uso**: Verificación periódica.
**Payload**: Igual al anterior.
- Verifica que el HWID coincida.
- Devuelve un nuevo JWT.

### 3. `/admin/generate` (POST)
**Uso**: Generación manual de llaves.
**Header**: `x-api-key: TU_ADMIN_API_KEY`
**Payload**:
```json
{
  "tenant_id": 1,
  "type": "Vitalicia",
  "expiration_date": null
}
```

## Seguridad
- **JWT**: Todas las respuestas exitosas de validación incluyen un token JWT que el cliente debe almacenar para trabajar offline o reducir llamadas al servidor.
- **Middleware**: Se registran todos los intentos en `validation_logs` para auditoría y detección de ataques.
