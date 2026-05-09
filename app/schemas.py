from pydantic import BaseModel, UUID4
from typing import Optional
from datetime import datetime
from enum import Enum

class LicenseType(str, Enum):
    VITALICIA = "Vitalicia"
    SUSCRIPCION = "Suscripción"

class LicenseStatus(str, Enum):
    ACTIVA = "Activa"
    INACTIVA = "Inactiva"
    BANEADA = "Baneada"

class ValidationResult(str, Enum):
    EXITO = "Éxito"
    FALLO = "Fallo"

class LicenseBase(BaseModel):
    license_key: str
    hwid: str

class LicenseCreate(BaseModel):
    tenant_id: int
    type: LicenseType
    expiration_date: Optional[datetime] = None

class LicenseResponse(BaseModel):
    license_key: str
    status: str
    valid: bool
    message: str
    token: Optional[str] = None

class AdminLicenseCreate(BaseModel):
    tenant_id: int
    type: LicenseType
    expiration_date: Optional[datetime] = None

class TenantCreate(BaseModel):
    name: str
    rfc_taxid: str
    contact: str
    plan_id: int

class TenantUpdate(BaseModel):
    name: Optional[str] = None
    rfc_taxid: Optional[str] = None
    contact: Optional[str] = None
    plan_id: Optional[int] = None
