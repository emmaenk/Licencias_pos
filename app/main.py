from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.database import engine, Base
from app.routes import client, admin
from app.middleware import ValidationLoggingMiddleware

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Licensing Server API",
    description="API para gestión y validación de licencias con bloqueo de HWID y JWT.",
    version="1.0.0"
)

# Add Middleware
app.add_middleware(ValidationLoggingMiddleware)

# Include Routers
app.include_router(client.router, prefix="/api", tags=["Client"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"]) # Changed prefix to /api/admin

# Serve Static Files
app.mount("/dashboard", StaticFiles(directory="app/static", html=True), name="static")

@app.get("/")
def read_root():
    return FileResponse("app/static/index.html")
