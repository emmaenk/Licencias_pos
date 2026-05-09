import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Enum, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Plan(Base):
    __tablename__ = "plans"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, index=True) # Básico, Pro
    max_stores = Column(Integer)
    price = Column(Integer)
    
    tenants = relationship("Tenant", back_populates="plan")

class Tenant(Base):
    __tablename__ = "tenants"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    rfc_taxid = Column(String(20), unique=True)
    contact = Column(String(100))
    plan_id = Column(Integer, ForeignKey("plans.id"))
    
    plan = relationship("Plan", back_populates="tenants")
    licenses = relationship("License", back_populates="tenant")

class License(Base):
    __tablename__ = "licenses"
    license_key = Column(String(36), primary_key=True, index=True) # UUID
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    type = Column(Enum("Vitalicia", "Suscripción", name="license_type"))
    status = Column(Enum("Activa", "Inactiva", "Baneada", name="license_status"), default="Activa")
    expiration_date = Column(DateTime, nullable=True)
    hwid_locked = Column(String(255), nullable=True)
    
    tenant = relationship("Tenant", back_populates="licenses")
    hwid_history = relationship("HWIDHistory", back_populates="license")

class ValidationLog(Base):
    __tablename__ = "validation_logs"
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    license_key = Column(String(36))
    ip_address = Column(String(45))
    hwid_sent = Column(String(255))
    result = Column(Enum("Éxito", "Fallo", name="validation_result"))

class HWIDHistory(Base):
    __tablename__ = "hwid_history"
    id = Column(Integer, primary_key=True, index=True)
    license_key = Column(String(36), ForeignKey("licenses.license_key"))
    hwid = Column(String(255))
    status = Column(Enum("Banned", "Allowed", name="hwid_status"), default="Allowed")
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    license = relationship("License", back_populates="hwid_history")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
