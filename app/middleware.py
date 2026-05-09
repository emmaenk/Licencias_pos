from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.database import SessionLocal, ValidationLog
from datetime import datetime

class ValidationLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # We only care about /activate and /validate for specific logging
        # But we could log everything if needed.
        
        response = await call_next(request)
        
        # Post-request logic could go here if we wanted to log responses 
        # specifically in the DB, but usually we do this in the route 
        # handler for more context (license_key, etc).
        
        return response

def log_validation_attempt(db, license_key: str, ip: str, hwid: str, result: str):
    log_entry = ValidationLog(
        license_key=license_key,
        ip_address=ip,
        hwid_sent=hwid,
        result=result,
        timestamp=datetime.utcnow()
    )
    db.add(log_entry)
    db.commit()
