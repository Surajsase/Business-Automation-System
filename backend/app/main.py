from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv(override=True)

from app.core.config import settings
from app.api import api_router
from app.core.database import Base, engine
import app.models

Base.metadata.create_all(bind=engine)

from app.core.database import SessionLocal
from app.agents.registry import seed_digital_workers
db = SessionLocal()
try:
    seed_digital_workers(db)
except Exception as e:
    print(f"Error seeding digital workers: {e}")
finally:
    db.close()


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Enterprise-grade backend for autonomous agents",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.responses import RedirectResponse

app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/")
async def root():
    return RedirectResponse(url="/docs")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
