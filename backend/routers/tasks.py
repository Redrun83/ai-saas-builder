from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db
from models import Task

router = APIRouter(prefix="/tasks", tags=["tasks"])

@router.get("/")
def list_tasks(db: Session = Depends(get_db), regulation: Optional[str] = None):
    q = db.query(Task)
    if regulation:
        q = q.filter(Task.regulation == regulation)
    return [
        {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "owner": t.owner,
            "due_date": t.due_date,
            "status": t.status,
            "regulation": t.regulation,
            "control_id": t.control_id,
        }
        for t in q.order_by(Task.created_at.desc()).all()
    ]

@router.post("/")
def create_task(item: dict, db: Session = Depends(get_db)):
    task = Task(
        title=item.get("title", "Untitled Task"),
        description=item.get("description"),
        owner=item.get("owner"),
        due_date=item.get("due_date"),
        status=item.get("status", "open"),
        regulation=item.get("regulation"),
        control_id=item.get("control_id"),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"ok": True, "id": task.id}

@router.patch("/{task_id}")
def update_task(task_id: int, item: dict, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        return {"ok": False, "error": "task not found"}
    for field in ["title", "description", "owner", "due_date", "status", "regulation", "control_id"]:
        if field in item:
            setattr(task, field, item[field])
    db.commit()
    return {"ok": True}
