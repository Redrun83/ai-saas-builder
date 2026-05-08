import os
from fastapi import APIRouter, Query
from pydantic import BaseModel
from pathlib import Path

try:
    from openai import OpenAI
except Exception:  # pragma: no cover
    OpenAI = None

router = APIRouter(prefix="/ai", tags=["ai"])

class QARequest(BaseModel):
    question: str
    regulation: str | None = None


def load_policy_snippets(regulation: str, max_chars: int = 1600) -> str:
    policy_dir = Path(__file__).resolve().parent.parent / "data" / "policies"
    snippets = []
    if not policy_dir.exists():
        return ""
    for path in policy_dir.glob(f"{regulation.upper()}_*.md"):
        content = path.read_text(encoding="utf-8")
        snippets.append(f"### {path.stem.replace('_', ' ')}\n" + content[:max_chars])
    return "\n\n".join(snippets)


@router.post("/questionnaire/answer")
def answer_questionnaire(req: QARequest):
    api_key = os.getenv("OPENAI_API_KEY", "")
    policy_ctx = ""
    if req.regulation:
        policy_ctx = load_policy_snippets(req.regulation)
    if not api_key or not OpenAI:
        # deterministic stub that includes policy titles to stay useful in dev
        preview = "[AI assistant placeholder]"
        if policy_ctx:
            preview += "\n\nContext snippets:\n" + "\n".join([line.split('\n')[0] for line in policy_ctx.split('\n')[:5]])
        return {"answer": preview, "ok": True}
    try:
        client = OpenAI(api_key=api_key)
        system_prompt = "You are a senior compliance engineer. Answer concisely and cite relevant policy snippets when available. Return practical, actionable guidance and reference the policy section titles you used."
        user_prompt = f"Question: {req.question}\n"
        if policy_ctx:
            user_prompt += f"Policy context:\n{policy_ctx}\n"
        user_prompt += "\nAnswer succinctly and professionally, include short citations like [Policy: Title]."
        res = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1"),
            temperature=0.2,
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        )
        msg = res.choices[0].message.content or ""
        return {"answer": msg.strip(), "ok": True}
    except Exception as e:  # pragma: no cover
        return {"ok": False, "error": str(e)}
