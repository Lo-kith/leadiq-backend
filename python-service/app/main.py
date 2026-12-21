"""
LeadIQ Python service — FastAPI application factory.

This service runs alongside the existing Node.js / MongoDB backend and adds
a relational sales-operations layer on SQLite + SQLAlchemy. It does not
modify or replace the existing backend.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routes import (
    leads,
    customer_accounts,
    opportunities,
    quotes,
    orders,
    classification,
    reconciliation,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise database tables on startup."""
    init_db()
    yield


app = FastAPI(
    title="LeadIQ Python Service",
    description=(
        "Relational sales-operations service for LeadIQ. "
        "Built with FastAPI, SQLAlchemy, and SQLite. Runs alongside the "
        "existing Node.js / MongoDB backend."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to known origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(leads.router)
app.include_router(customer_accounts.router)
app.include_router(opportunities.router)
app.include_router(quotes.router)
app.include_router(orders.router)
app.include_router(classification.router)
app.include_router(reconciliation.router)


@app.get("/", tags=["health"])
def root():
    return {
        "service": "leadiq-python-service",
        "status": "running",
        "version": "1.0.0",
    }


@app.get("/health", tags=["health"])
def health():
    return {"status": "healthy"}
