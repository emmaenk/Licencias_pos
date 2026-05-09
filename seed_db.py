from app.database import SessionLocal, Plan, Tenant, engine, Base

def init_db():
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    # Add Plans
    if not db.query(Plan).first():
        basic = Plan(name="Básico", max_stores=1, price=500)
        pro = Plan(name="Pro", max_stores=10, price=2000)
        db.add_all([basic, pro])
        db.commit()
        print("Planes inicializados.")
    
    # Add a Test Tenant
    if not db.query(Tenant).first():
        plan = db.query(Plan).filter(Plan.name == "Básico").first()
        tenant = Tenant(
            name="Cliente de Prueba",
            rfc_taxid="XAXX010101000",
            contact="contacto@prueba.com",
            plan_id=plan.id
        )
        db.add(tenant)
        db.commit()
        print("Tenant de prueba creado.")
    
    db.close()

if __name__ == "__main__":
    init_db()
