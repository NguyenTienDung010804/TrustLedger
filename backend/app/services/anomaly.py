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
    from ..models import Transaction
    for d in ("in", "out"):
        rows = db.query(Transaction).filter_by(business_id=business_id, direction=d).all()
        for r, f in zip(rows, mad_flags([float(x.amount) for x in rows])):
            r.is_anomaly = f
