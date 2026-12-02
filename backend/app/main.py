
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import test_database_connection
from app.api.datasets import router as datasets_router
from app.api.chat import router as chat_router
from app.api.metabase import router as metabase_router


app = FastAPI(
    title="AI Data Analytics Platform",
    description="AI-powered conversational data analytics platform",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(datasets_router)
app.include_router(chat_router)
app.include_router(metabase_router)


@app.get("/")
def root():
    return {
        "message": "AI Data Analytics Platform is running",
        "status": "success"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "AI Data Analytics Platform"
    }


@app.get("/database-health")
def database_health():
    try:
        return test_database_connection()

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )
