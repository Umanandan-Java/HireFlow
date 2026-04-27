from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from .database import Base, engine
from .routers import auth, jobs, profile, resume, tracker
from .scheduler import create_scheduler

load_dotenv()

scheduler = create_scheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(
    title="HireFlow API",
    description="Unified Job Intelligence and Application Assistant",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in os.getenv("CORS_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173").split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(profile.router)
app.include_router(resume.router)
app.include_router(tracker.router)


@app.get("/")
def root():
    return {"message": "HireFlow backend is running"}
