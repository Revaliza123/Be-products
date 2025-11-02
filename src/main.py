import uuid
from database.database import Base, get_db, engine
from fastapi import FastAPI
from middleware.cors_middleware import cors_middleware

# Import routers
from service.products import router as products_router
from service.users import router as users_router

# Buat tables
Base.metadata.create_all(bind=engine)

app = FastAPI()

# Tambahkan CORS middleware
app.middleware("http")(cors_middleware)

# Include routers
app.include_router(products_router)
app.include_router(users_router)

# ==================== HANDLE OPTIONS REQUEST ====================
@app.options("/{path:path}")
async def options_handler(path: str):
    return {"message": "OK"}

@app.get("/")
async def root():
    return {"message": "API is running with custom CORS middleware"}