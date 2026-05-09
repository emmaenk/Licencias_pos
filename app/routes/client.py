from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.database import get_db, License, ValidationLog, HWIDHistory
from app.schemas import LicenseBase, LicenseResponse
from app.auth import create_validation_token
from app.middleware import log_validation_attempt
from datetime import datetime

router = APIRouter()

@router.post("/activate", response_model=LicenseResponse)
def activate_license(data: LicenseBase, request: Request, db: Session = Depends(get_db)):
    db_license = db.query(License).filter(License.license_key == data.license_key).first()
    
    if not db_license:
        log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Fallo")
        raise HTTPException(status_code=404, detail="Licencia no encontrada")

    if db_license.status != "Activa":
        log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Fallo")
        raise HTTPException(status_code=403, detail="Licencia inactiva")

    if db_license.hwid_locked:
        if db_license.hwid_locked != data.hwid:
            log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Fallo")
            raise HTTPException(status_code=403, detail="Esta licencia ya está vinculada a otro hardware")
    else:
        # Check if this HWID was previously banned for this license
        history = db.query(HWIDHistory).filter(
            HWIDHistory.license_key == data.license_key,
            HWIDHistory.hwid == data.hwid
        ).first()
        
        if history and history.status == "Banned":
            log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Fallo")
            raise HTTPException(status_code=403, detail="Este equipo ha sido bloqueado para esta licencia")

        # Initial Handshake: Lock to HWID
        db_license.hwid_locked = data.hwid
        
        # Upsert History
        if not history:
            history = HWIDHistory(license_key=data.license_key, hwid=data.hwid)
            db.add(history)
        else:
            history.status = "Allowed" # Re-allow if it was manually whitelisted or just used again
            history.last_seen = datetime.utcnow()
            
        db.commit()

    log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Éxito")
    
    # Return a token immediately upon activation? 
    # Usually, activation is just the handshake. 
    # Let's return a token to save an extra request.
    days = 30 if db_license.type == "Vitalicia" else 7
    token = create_validation_token(data.license_key, data.hwid, days)
    
    return {
        "license_key": db_license.license_key,
        "status": "Activa",
        "valid": True,
        "message": "Licencia activada con éxito",
        "token": token
    }

@router.post("/validate", response_model=LicenseResponse)
def validate_license(data: LicenseBase, request: Request, db: Session = Depends(get_db)):
    db_license = db.query(License).filter(License.license_key == data.license_key).first()
    
    if not db_license or db_license.status != "Activa":
        log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Fallo")
        raise HTTPException(status_code=403, detail="Validación fallida: Licencia inválida o inactiva")

    if db_license.hwid_locked:
        if db_license.hwid_locked != data.hwid:
            log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Fallo")
            raise HTTPException(status_code=403, detail="Esta licencia ya está vinculada a otro hardware")
    else:
        # Check if this HWID was previously banned for this license
        history = db.query(HWIDHistory).filter(
            HWIDHistory.license_key == data.license_key,
            HWIDHistory.hwid == data.hwid
        ).first()
        
        if history and history.status == "Banned":
            log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Fallo")
            raise HTTPException(status_code=403, detail="Este equipo ha sido bloqueado para esta licencia")

        # Auto-activate/lock if it's the first time
        db_license.hwid_locked = data.hwid
        
        # Upsert History
        if not history:
            history = HWIDHistory(license_key=data.license_key, hwid=data.hwid)
            db.add(history)
        else:
            history.last_seen = datetime.utcnow()
            
        db.commit()

    # Check expiration if Subscription
    if db_license.type == "Suscripción" and db_license.expiration_date:
        if db_license.expiration_date < datetime.utcnow():
            db_license.status = "Inactiva"
            db.commit()
            log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Fallo")
            raise HTTPException(status_code=403, detail="Suscripción expirada")

    days = 30 if db_license.type == "Vitalicia" else 7
    token = create_validation_token(data.license_key, data.hwid, days)
    
    log_validation_attempt(db, data.license_key, request.client.host, data.hwid, "Éxito")
    
    return {
        "license_key": db_license.license_key,
        "status": "Activa",
        "valid": True,
        "message": "Licencia válida",
        "token": token
    }
