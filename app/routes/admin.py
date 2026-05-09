import uuid
import os
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from app.database import get_db, License, Tenant
from app.schemas import AdminLicenseCreate, TenantCreate
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY")

def verify_admin(x_api_key: str = Header(...)):
    if x_api_key != ADMIN_API_KEY:
        raise HTTPException(status_code=401, detail="No autorizado")
    return True

@router.post("/generate", dependencies=[Depends(verify_admin)])
def generate_license(data: AdminLicenseCreate, db: Session = Depends(get_db)):
    # Verify tenant exists
    tenant = db.query(Tenant).filter(Tenant.id == data.tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant no encontrado")
        
    new_key = str(uuid.uuid4())
    db_license = License(
        license_key=new_key,
        tenant_id=data.tenant_id,
        type=data.type,
        expiration_date=data.expiration_date,
        status="Activa"
    )
    db.add(db_license)
    db.commit()
    db.refresh(db_license)
    
    return {
        "license_key": new_key,
        "tenant": tenant.name,
        "type": data.type,
        "expiration_date": data.expiration_date
    }

@router.get("/tenants", dependencies=[Depends(verify_admin)])
def get_tenants(db: Session = Depends(get_db)):
    return db.query(Tenant).all()

@router.get("/licenses", dependencies=[Depends(verify_admin)])
def get_licenses(db: Session = Depends(get_db)):
    from app.database import License
    return db.query(License).all()

@router.get("/logs", dependencies=[Depends(verify_admin)])
def get_logs(db: Session = Depends(get_db)):
    from app.database import ValidationLog
    return db.query(ValidationLog).order_by(ValidationLog.timestamp.desc()).limit(100).all()

@router.get("/plans", dependencies=[Depends(verify_admin)])
def get_plans(db: Session = Depends(get_db)):
    from app.database import Plan
    return db.query(Plan).all()

@router.get("/stats", dependencies=[Depends(verify_admin)])
def get_stats(db: Session = Depends(get_db)):
    from app.database import License, Tenant, ValidationLog
    from datetime import datetime, timedelta
    
    total_licenses = db.query(License).count()
    active_licenses = db.query(License).filter(License.status == "Activa").count()
    total_tenants = db.query(Tenant).count()
    
    # Validations in last 7 days
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_validations = db.query(ValidationLog).filter(ValidationLog.timestamp >= seven_days_ago).count()
    
    # Failed validations in last 7 days
    failed_validations = db.query(ValidationLog).filter(
        ValidationLog.timestamp >= seven_days_ago, 
        ValidationLog.result == "Fallo"
    ).count()
    
    # History for Chart (Last 7 days)
    history = []
    for i in range(6, -1, -1):
        day_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=i)
        day_end = day_start + timedelta(days=1)
        
        count = db.query(ValidationLog).filter(
            ValidationLog.timestamp >= day_start,
            ValidationLog.timestamp < day_end
        ).count()
        
        history.append({
            "date": day_start.strftime("%d %b"),
            "count": count
        })
    
    return {
        "total_licenses": total_licenses,
        "active_licenses": active_licenses,
        "total_tenants": total_tenants,
        "recent_validations": recent_validations,
        "failed_validations": failed_validations,
        "history": history
    }

@router.post("/licenses/{license_key}/reset-hwid", dependencies=[Depends(verify_admin)])
def reset_hwid(license_key: str, db: Session = Depends(get_db)):
    from app.database import License, HWIDHistory
    lic = db.query(License).filter(License.license_key == license_key).first()
    if not lic:
        raise HTTPException(status_code=404, detail="Licencia no encontrada")
    
    # If there was a locked HWID, ban it in history so it can't reactivate easily
    if lic.hwid_locked:
        history = db.query(HWIDHistory).filter(
            HWIDHistory.license_key == license_key,
            HWIDHistory.hwid == lic.hwid_locked
        ).first()
        if history:
            history.status = "Banned"
    
    lic.hwid_locked = None
    db.commit()
    return {"message": "Hardware Lock reseteado. El equipo anterior ha sido enviado a la lista negra."}

@router.get("/licenses/{license_key}/history", dependencies=[Depends(verify_admin)])
def get_license_history(license_key: str, db: Session = Depends(get_db)):
    from app.database import HWIDHistory
    return db.query(HWIDHistory).filter(HWIDHistory.license_key == license_key).all()

@router.get("/history/all", dependencies=[Depends(verify_admin)])
def get_all_hwid_history(db: Session = Depends(get_db)):
    from app.database import HWIDHistory
    return db.query(HWIDHistory).all()

@router.patch("/history/{history_id}/status", dependencies=[Depends(verify_admin)])
def toggle_hwid_status(history_id: int, status: str, db: Session = Depends(get_db)):
    from app.database import HWIDHistory
    if status not in ["Banned", "Allowed"]:
        raise HTTPException(status_code=400, detail="Estado inválido")
        
    history = db.query(HWIDHistory).filter(HWIDHistory.id == history_id).first()
    if not history:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    
    history.status = status
    db.commit()
    return {"message": f"Equipo {status}"}

@router.patch("/licenses/{license_key}/status", dependencies=[Depends(verify_admin)])
def update_license_status(license_key: str, status: str, db: Session = Depends(get_db)):
    from app.database import License
    if status not in ["Activa", "Inactiva", "Baneada"]:
        raise HTTPException(status_code=400, detail="Estado inválido")
        
    lic = db.query(License).filter(License.license_key == license_key).first()
    if not lic:
        raise HTTPException(status_code=404, detail="Licencia no encontrada")
    
    lic.status = status
    db.commit()
    return {"message": f"Estado actualizado a {status}"}

@router.post("/tenants", dependencies=[Depends(verify_admin)])
def create_tenant(data: TenantCreate, db: Session = Depends(get_db)):
    # Check if RFC already exists
    existing = db.query(Tenant).filter(Tenant.rfc_taxid == data.rfc_taxid).first()
    if existing:
        raise HTTPException(status_code=400, detail="El RFC/TaxID ya existe")
        
    new_tenant = Tenant(
        name=data.name,
        rfc_taxid=data.rfc_taxid,
        contact=data.contact,
        plan_id=data.plan_id
    )
    db.add(new_tenant)
    db.commit()
    db.refresh(new_tenant)
    return new_tenant
