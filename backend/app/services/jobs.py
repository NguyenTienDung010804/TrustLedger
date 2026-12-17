"""Hàng đợi job đơn giản trên bảng jobs. Claim bằng UPDATE có điều kiện status='queued' (an toàn khi chạy song song
trên cả SQLite và Postgres). Mỗi lần xử lý giới hạn ~45s để vừa giới hạn 60s của Vercel."""
import json
import time
from datetime import timedelta
from sqlalchemy import update
from ..models import Job, now_utc

STEP_BUDGET_S = 45
MAX_ATTEMPTS = 3
HANDLERS: dict = {}


def handler(kind):
    def deco(fn):
        HANDLERS[kind] = fn
        return fn
    return deco


def enqueue(db, kind: str, business_id: int | None, user_id: int | None, payload: dict | None = None) -> Job:
    j = Job(kind=kind, business_id=business_id, user_id=user_id, payload_json=json.dumps(payload or {}), status="queued")
    db.add(j)
    db.commit()
    return j


def claim(db, job_id: int) -> bool:
    r = db.execute(update(Job).where(Job.id == job_id, Job.status == "queued")
                   .values(status="running", started_at=now_utc(), attempts=Job.attempts + 1))
    db.commit()
    return r.rowcount == 1


def _requeue_stale(db):
    """Job 'running' quá 2 phút (tiến trình bị ngắt) được đưa lại hàng đợi hoặc báo lỗi."""
    stale = now_utc() - timedelta(minutes=2)
    db.execute(update(Job).where(Job.status == "running", Job.started_at < stale, Job.attempts < MAX_ATTEMPTS).values(status="queued"))
    db.execute(update(Job).where(Job.status == "running", Job.started_at < stale).values(status="error", error="timeout"))
    db.commit()


def run_one(db, j: Job) -> Job:
    fn = HANDLERS.get(j.kind)
    try:
        if not fn:
            raise ValueError(f"unknown job kind {j.kind}")
        res = fn(db, j, json.loads(j.payload_json or "{}"))
        j.result_json = json.dumps(res, ensure_ascii=False, default=str)
        j.status, j.error = "done", None
    except Exception as e:  # lưu lỗi gọn, không lộ chi tiết
        jid = j.id
        db.rollback()
        j = db.get(Job, jid)
        print(f"[jobs] job {j.id} ({j.kind}) lỗi: {type(e).__name__}: {str(e)[:300]}", flush=True)
        j.status, j.error = "error", "job_failed"  # không trả chi tiết nội bộ cho người dùng
    j.finished_at = now_utc()
    db.commit()
    return j


def process_pending(db, business_id: int | None = None, budget_s: float = STEP_BUDGET_S, limit: int = 20) -> list[int]:
    """Xử lý job đang chờ (tùy chọn chỉ của 1 hộ) trong ngân sách thời gian. Trả danh sách id đã chạy."""
    t0 = time.monotonic()
    _requeue_stale(db)
    q = db.query(Job.id).filter(Job.status == "queued")
    if business_id is not None:
        q = q.filter(Job.business_id == business_id)
    done = []
    for (jid,) in q.order_by(Job.created_at, Job.id).limit(limit).all():
        if time.monotonic() - t0 > budget_s:
            break
        if claim(db, jid):
            run_one(db, db.get(Job, jid))
            done.append(jid)
    return done


def latest(db, business_id: int, kind: str, status: str | None = "done") -> Job | None:
    q = db.query(Job).filter(Job.business_id == business_id, Job.kind == kind)
    if status:
        q = q.filter(Job.status == status)
    return q.order_by(Job.id.desc()).first()
