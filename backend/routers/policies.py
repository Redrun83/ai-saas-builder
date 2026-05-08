from fastapi import APIRouter, Query, Body
from pathlib import Path

router = APIRouter(prefix="/policies", tags=["policies"])

POLICY_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"

@router.get("/")
def list_policies(regulation: str = Query(...)):
    items = []
    code = regulation.upper()
    for path in POLICY_DIR.glob("*.md"):
        if not path.name.upper().startswith(code):
            continue
        title = path.stem.replace("_", " ")
        items.append({"title": title, "filename": path.name})
    return items

@router.get("/get")
def get_policy(filename: str = Query(...)):
    path = POLICY_DIR / filename
    if not path.exists():
        return {"ok": False, "error": "not found"}
    return {"ok": True, "title": path.stem.replace("_", " "), "content": path.read_text(encoding="utf-8")}


@router.post("/draft")
def create_policy_draft(
    regulation: str = Body(...),
    title: str = Body(...),
    content: str = Body(...),
):
    POLICY_DIR.mkdir(parents=True, exist_ok=True)
    safe_title = "".join(ch if ch.isalnum() or ch in (" ", "-") else "_" for ch in title).strip().replace(" ", "_")
    filename = f"{regulation.upper()}_{safe_title}_Draft.md"
    path = POLICY_DIR / filename
    header = f"# {title}\n\nRegulation: {regulation.upper()}\nStatus: Draft\n\n"
    path.write_text(header + content, encoding="utf-8")
    return {"ok": True, "filename": filename}
