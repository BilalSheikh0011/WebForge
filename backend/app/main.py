import sys
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import ai, runs, auth_history

# Required on Windows so Playwright can launch Chromium without crashing Uvicorn
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

app = FastAPI(
    title="WebForge LLM QA Co-Pilot API",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    auth_history.init_db()


app.include_router(auth_history.router)
app.include_router(ai.router)
app.include_router(runs.router)


@app.get("/")
def root():
    return {"status": "WebForge Backend Online"}