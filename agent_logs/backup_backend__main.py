from fastapi import FastAPI
from . import evidence, checklist, scoring
from .models import Base, engine
import os

app = FastAPI()

# Create tables
Base.metadata.create_all(bind=engine)

app.include_router(evidence.router)
app.include_router(checklist.router)
app.include_router(scoring.router)

@app.get("/")
def root():
    return {"message": "Compliance SaaS API"}
