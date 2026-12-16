import statistics


def mad_flags(values: list[float], threshold: float = 3.5) -> list[bool]:
    """Robust modified z-score (median/MAD)."""
    if len(values) < 8:
        return [False] * len(values)
    med = statistics.median(values)
    mad = statistics.median([abs(v - med) for v in values])
    if mad == 0:
        mad = statistics.mean([abs(v - med) for v in values]) or 1
        k = 0.7979
    else:
        k = 0.6745
    return [abs(k * (v - med) / mad) > threshold for v in values]


def recompute(db, business_id: int):
    """Đánh dấu bất thường cho 365 ngày gần nhất; chỉ đọc (id, amount)."""
    from datetime import timedelta
    from sqlalchemy import update
    from ..models import Transaction as T
    from .analytics import today_vn
    since = today_vn() - timedelta(days=365)
    for d in ("in", "out"):
        rows = db.query(T.id, T.amount, T.is_anomaly).filter(T.business_id == business_id, T.direction == d, T.date >= since).all()
        flags = mad_flags([float(a) for _, a, _ in rows])
        on = [i for (i, _, old), f in zip(rows, flags) if f and not old]
        off = [i for (i, _, old), f in zip(rows, flags) if not f and old]
        for ids, v in ((on, True), (off, False)):
            for j in range(0, len(ids), 500):
                db.execute(update(T).where(T.id.in_(ids[j:j + 500])).values(is_anomaly=v))
