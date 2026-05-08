from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Control, Evidence, Regulation
from services.scoring_engine import calculate_score

router = APIRouter(prefix="/trust", tags=["trust"])

@router.get("/summary")
def trust_summary(db: Session = Depends(get_db)):
    regs = [r.code for r in db.query(Regulation).all()]
    out = []
    for code in regs:
        controls = db.query(Control).filter(Control.regulation == code).all()
        evidence = db.query(Evidence).all()
        ev_map = {e.control_id: [e] for e in evidence}
        score = calculate_score(controls, ev_map, code)
        out.append({"regulation": code, "overall_score": score["overall_score"], "status": score["status"], "controls": len(controls)})
    return {"frameworks": out}
