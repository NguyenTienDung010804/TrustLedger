import hmac
import json
import os
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import User, iso_z
from ..security import current_hkd
from ..services import agents as AG, jobs as J, llm, analytics as A

router = APIRouter(prefix="/agents")
LangQ = Query("vi", pattern="^(vi|en)$")


def _opportunistic(db, u: User):
    """Vercel Hobby giới hạn cron: tranh thủ xử lý job đang chờ của chính người dùng khi họ gọi API (ngân sách nhỏ)."""
    try:
        J.process_pending(db, business_id=u.business_id, budget_s=10, limit=3)
    except Exception:
        db.rollback()


def _job_out(j):
    if not j:
        return None
    return {"id": j.id, "status": j.status, "created_at": iso_z(j.created_at), "finished_at": iso_z(j.finished_at),
            "error": j.error, "result": json.loads(j.result_json) if j.result_json else None}


@router.get("/status")
def status(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    _opportunistic(db, u)
    return {"ai": llm.status(), "worker": {"secret_configured": bool(os.getenv("WORKER_SECRET")), "mode": "cron" if (os.getenv("WORKER_SECRET") or os.getenv("CRON_SECRET")) else "inline"}}


class RunIn(BaseModel):
    lang: Literal["vi", "en"] = "vi"


@router.post("/cashflow/run")
def cashflow_run(body: RunIn | None = None, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    from .hkd import ai_guard
    lang = body.lang if body else "vi"
    ai_guard(db, u, "ai.agent_cashflow", "cashflow agent run")
    j = J.enqueue(db, "cashflow", u.business_id, u.id, {"lang": lang})
    if J.claim(db, j.id):
        j = J.run_one(db, j)
    return _job_out(db.get(J.Job, j.id))


@router.get("/cashflow")
def cashflow_get(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    _opportunistic(db, u)
    return {"last": _job_out(J.latest(db, u.business_id, "cashflow")),
            "pending": _job_out(J.latest(db, u.business_id, "cashflow", status="queued"))}


@router.get("/tax")
def tax_get(year: int | None = Query(None, ge=2000, le=2100), period: str = Query("year", pattern=r"^(year|YEAR|[QqMm]\d{1,2})$"),
            lang: str = LangQ, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return AG.tax(db, u.business_id, year or A.today_vn().year, period, lang)


class AskIn(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    lang: Literal["vi", "en"] = "vi"


@router.post("/tax/ask")
def tax_ask(body: AskIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    from .hkd import ai_guard
    ai_guard(db, u, "ai.agent_tax_ask", "tax agent question")
    return AG.tax_ask(body.question, body.lang)


def _worker_auth(x_worker_secret: str | None, authorization: str | None):
    """Chấp nhận X-Worker-Secret (WORKER_SECRET) hoặc Authorization: Bearer <CRON_SECRET> do Vercel Cron gửi."""
    ws, cs = os.getenv("WORKER_SECRET") or "", os.getenv("CRON_SECRET") or ""
    if not ws and not cs:
        raise HTTPException(403, "Worker chưa bật")
    if ws and x_worker_secret and hmac.compare_digest(x_worker_secret, ws):
        return
    if cs and authorization and authorization.startswith("Bearer ") and hmac.compare_digest(authorization[7:], cs):
        return
    raise HTTPException(401, "Sai khóa worker")


@router.api_route("/worker", methods=["GET", "POST"])
def worker(x_worker_secret: str | None = Header(None), authorization: str | None = Header(None), db: Session = Depends(get_db)):
    _worker_auth(x_worker_secret, authorization)
    done = J.process_pending(db, budget_s=J.STEP_BUDGET_S)
    return {"processed": done}
