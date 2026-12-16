import csv
import io
import re
from defusedxml import ElementTree as ET
from datetime import date, datetime
from sqlalchemy.exc import IntegrityError
from ..models import Transaction
from .classifier import classify, norm
from .anomaly import recompute

ALIAS = {
    "date": ["date", "ngay", "ngay giao dich", "thoi gian"],
    "amount": ["amount", "so tien", "sotien", "gia tri", "tien"],
    "description": ["description", "mo ta", "dien giai", "noi dung", "ghi chu"],
    "counterparty": ["counterparty", "doi tac", "doi tuong", "nguoi gui", "khach hang"],
    "direction": ["direction", "loai", "chieu", "thu/chi"],
}


def parse_date(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()[:10]
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    raise ValueError(f"Ngày không hợp lệ: {v}")


def parse_amount(v) -> float:
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r"[^\d,.\-]", "", str(v))
    if s.count(".") > 1 or (s.count(",") >= 1 and s.count(".") == 0 and len(s.split(",")[-1]) == 3):
        s = s.replace(".", "").replace(",", "")
    else:
        s = s.replace(",", "")
    return float(s)


def canon_rows(raw: list[dict]) -> list[dict]:
    out = []
    for r in raw:
        n = {norm(str(k)).strip(): v for k, v in r.items() if k}
        g = {}
        for key, al in ALIAS.items():
            for a in al:
                if a in n and n[a] not in (None, ""):
                    g[key] = n[a]
                    break
        if "date" not in g or "amount" not in g:
            continue
        try:
            amt = parse_amount(g["amount"])
            d = parse_date(g["date"])
        except ValueError:
            continue
        dr = norm(str(g.get("direction", "")))
        if dr in ("out", "chi", "debit", "rut"):
            direction = "out"
        elif dr in ("in", "thu", "credit", "nop"):
            direction = "in"
        else:
            direction = "out" if amt < 0 else "in"
        out.append({"date": d, "amount": int(abs(amt)), "direction": direction,
                    "description": str(g.get("description", "")).strip(), "counterparty": str(g.get("counterparty", "")).strip()})
    return out


def read_file(name: str, data: bytes) -> list[dict]:
    low = name.lower()
    if low.endswith(".csv"):
        text = data.decode("utf-8-sig", errors="replace")
        try:
            dialect = csv.Sniffer().sniff(text[:2000], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        return canon_rows(list(csv.DictReader(io.StringIO(text), dialect=dialect)))
    if low.endswith(".xlsx"):
        import openpyxl
        ws = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True).active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        head = [str(h or "") for h in rows[0]]
        return canon_rows([dict(zip(head, r)) for r in rows[1:]])
    if low.endswith(".xml"):
        root = ET.fromstring(data)
        raw = []
        for el in root.iter():
            kids = {c.tag.split("}")[-1]: (c.text or "") for c in el if len(c) == 0}
            if len(kids) >= 2 and any(norm(k) in ALIAS["amount"] for k in kids):
                raw.append(kids)
        return canon_rows(raw)
    raise ValueError("Định dạng tệp không được hỗ trợ (chỉ .csv, .xlsx, .xml)")


def key_of(bid, r):
    return f"{bid}|{r['date']}|{r['amount']}|{r['direction']}|{norm(r['description'])[:40]}"


MAX_ROWS = 5000


def _tx(bid, r, k, source, batch=None):
    return Transaction(import_batch_id=batch, business_id=bid, date=r["date"], amount=r["amount"], direction=r["direction"],
                       description=r["description"][:400], counterparty=r.get("counterparty", "")[:200],
                       category=classify(r["description"], r["direction"]), category_by="rule",
                       source_kind=source, dedup_key=k)


def insert_rows(db, bid: int, rows: list[dict], source: str) -> tuple[int, int]:
    import secrets
    batch = f"{source}-{secrets.token_hex(6)}"  # mỗi lần nhập 1 lô: dùng để nhận diện lô khởi tạo và ghi muộn
    keys = {key_of(bid, r) for r in rows}
    existing = set()
    kl = list(keys)
    for i in range(0, len(kl), 500):
        existing |= {k for (k,) in db.query(Transaction.dedup_key).filter(Transaction.business_id == bid,
                                                                             Transaction.dedup_key.in_(kl[i:i + 500])).all()}
    new, dup = [], 0
    for r in rows:
        k = key_of(bid, r)
        if k in existing:
            dup += 1
            continue
        existing.add(k)
        new.append((r, k))
    try:
        db.add_all([_tx(bid, r, k, source, batch) for r, k in new])
        db.flush()
        added = len(new)
    except IntegrityError:  # tải lên đồng thời: chèn từng dòng, bỏ dòng trùng
        db.rollback()
        added = 0
        for r, k in new:
            try:
                with db.begin_nested():
                    db.add(_tx(bid, r, k, source, batch))
                added += 1
            except IntegrityError:
                dup += 1
    recompute(db, bid)
    db.commit()
    return added, dup
