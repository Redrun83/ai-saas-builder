from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from pydantic import BaseModel
from typing import Optional
import os

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./test.db")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class Control(Base):
    __tablename__ = "controls"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(String)
    status = Column(String, default="not_started")  # not_started, in_progress, complete

class ControlCreate(BaseModel):
    name: str
    description: Optional[str] = None
    status: Optional[str] = "not_started"

class ControlUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

# For FastAPI response_model
from pydantic import BaseModel as PydanticBaseModel
class ControlOut(PydanticBaseModel):
    id: int
    name: str
    description: Optional[str]
    status: str
    class Config:
        orm_mode = True
