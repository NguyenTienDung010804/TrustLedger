"""Báo cáo tín dụng CIC (Trung tâm Thông tin tín dụng Quốc gia) gắn vào hộ chiếu.

Nguyên tắc pháp lý: chủ hộ là chủ thể dữ liệu, tự tra cứu báo cáo của mình (ứng dụng CIC Credit Connect / cic.gov.vn) rồi tải PDF
lên hoặc nhập số liệu. Hệ thống KHÔNG BAO GIỜ hỏi tài khoản/mật khẩu CIC. Tùy chọn "tra cứu hỗ trợ" chỉ tạo một yêu cầu có
đồng ý rõ ràng (Nghị định 13/2023/NĐ-CP) để đối tác được cấp phép xử lý sau; ở chế độ demo, yêu cầu được mô phỏng hoàn tất.

Các hàm ở đây là hàm thuần (trừ parse_pdf đọc bytes) để build_core() và bộ gợi ý dùng được."""
import io
import os
import re
import unicodedata
from datetime import date, datetime
from ..i18n import t

MAX_AGE_DAYS = 90
BONUS_VERIFIED = 5
BONUS_SELF = 2
A_GATE_AB_RELIEF = 0.60
SCORE_MIN, SCORE_MAX = 150, 850  # biên chấp nhận khi đọc; thang CIC thường gặp khoảng 403-706
CONSENT_VERSION = "CIC-CONSENT-1.0"
REQUEST_STATUSES = ("pending", "processing", "done", "cancelled")


def demo_mode() -> bool:
    return (os.getenv("DEMO_MODE") or "true").strip().lower() not in ("0", "false", "no", "off")


def params() -> dict:
    return {"max_age_days": MAX_AGE_DAYS, "bonus_verified": BONUS_VERIFIED, "bonus_self": BONUS_SELF,
            "a_gate_ab_relief": A_GATE_AB_RELIEF, "group2_cap": "B", "knockout": "group>=3 or bad_debt_5y"}


def score_band(score: int | None) -> str | None:
    if score is None:
        return None
    return "good" if score >= 600 else "fair" if score >= 500 else "weak"


def _d(v) -> date | None:
    if v is None or isinstance(v, date) and not isinstance(v, datetime):
        return v
    if isinstance(v, datetime):
        return v.date()
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def complete(rep: dict | None) -> bool:
    """Báo cáo đủ số liệu để chấm điểm (yêu cầu hỗ trợ đang chờ hoặc tệp chưa xác nhận thì chưa)."""
    return bool(rep) and rep.get("debt_group") is not None and _d(rep.get("report_date")) is not None


def effective(ctx: dict, today: date) -> dict | None:
    """Báo cáo CIC còn hiệu lực (<= 90 ngày, đủ số liệu) hoặc None."""
    rep = ctx.get("cic")
    if not complete(rep):
        return None
    age = (today - _d(rep["report_date"])).days
    return rep if 0 <= age <= MAX_AGE_DAYS or age < 0 else None


def has_debt(rep: dict) -> bool:
    return (rep.get("total_outstanding") or 0) > 0 or (rep.get("monthly_debt_service") or 0) > 0 or (rep.get("lenders_count") or 0) > 0


def bonus(rep: dict | None) -> int:
    if not rep or rep.get("debt_group") != 1 or rep.get("has_bad_debt_5y"):
        return 0
    b = BONUS_VERIFIED if rep.get("verified") else BONUS_SELF
    if rep.get("card_overdue"):
        b = 0
    elif (rep.get("cic_score") or 999) < 500:
        b = max(0, b - 2)
    return b


def undeclared(rep: dict | None, debts: list[dict]) -> str | None:
    """So khai báo nợ của chủ hộ với CIC. Trả về 'none_declared' | 'group_understated' | 'outstanding_understated' | None."""
    if not rep or not has_debt(rep):
        return None
    if not debts:
        return None  # chưa khai báo gì: CIC đóng vai trò khai báo, không phạt
    real = [d for d in debts if d.get("lender") or d.get("monthly_payment") or d.get("outstanding")]
    if not real:
        return "none_declared"
    if max(d.get("debt_group") or 1 for d in real) < (rep.get("debt_group") or 1):
        return "group_understated"
    cic_out = rep.get("total_outstanding") or 0
    if cic_out >= 10_000_000 and sum(d.get("outstanding") or 0 for d in real) < 0.5 * cic_out:
        return "outstanding_understated"
    return None


def view(ctx: dict, today: date, lang: str = "vi") -> dict:
    """Khối cic trong payload hộ chiếu."""
    rep, req = ctx.get("cic"), ctx.get("cic_request")
    out = {"status": "none", "source": None, "verified": False, "report_date": None, "age_days": None, "debt_group": None,
           "cic_score": None, "score_band": None, "total_outstanding": None, "monthly_debt_service": None, "lenders_count": None,
           "has_bad_debt_5y": None, "card_overdue": None, "bonus_points": 0, "badge": False,
           "request_status": req.get("status") if req else None, "note": ""}
    if complete(rep):
        age = (today - _d(rep["report_date"])).days
        out.update({k: rep.get(k) for k in ("source", "debt_group", "cic_score", "total_outstanding", "monthly_debt_service",
                                             "lenders_count", "has_bad_debt_5y", "card_overdue")})
        out.update({"verified": bool(rep.get("verified")), "report_date": _d(rep["report_date"]).isoformat(), "age_days": age,
                    "score_band": rep.get("score_band") or score_band(rep.get("cic_score"))})
        if age > MAX_AGE_DAYS:
            out["status"] = "stale"
        else:
            out["status"] = "verified" if rep.get("verified") else "self_reported"
            out["bonus_points"] = bonus(rep)
            out["badge"] = out["status"] == "verified" and rep.get("debt_group") == 1 and not rep.get("has_bad_debt_5y")
    elif req and req.get("status") in ("pending", "processing"):
        out["status"] = "pending"
    g = out["debt_group"]
    if out["status"] in ("verified", "self_reported"):
        key = "knockout" if (g or 0) >= 3 or out["has_bad_debt_5y"] else "group2" if g == 2 else "group1"
        out["note"] = t(lang, f"cic.note.{key}", src=t(lang, f"cic.src.{out['status']}"), bonus=out["bonus_points"])
    else:
        out["note"] = t(lang, f"cic.note.{out['status']}", days=MAX_AGE_DAYS)
    return out


# ---------------- đọc PDF báo cáo CIC (cố gắng hết mức, không bắt buộc) ----------------
def _ascii(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def _num(s: str) -> int:
    return int(re.sub(r"[^\d]", "", s) or 0)


MARKER = re.compile(r"(trung tam thong tin tin dung|credit information cent|\bcic\b)")
RX = {
    "report_date": re.compile(r"(?:ngay (?:bao cao|tra cuu|cung cap)|report date|date of report)\s*[:\-]?\s*(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})"),
    "cic_score": re.compile(r"(?:diem tin dung|diem so|credit score|diem)\s*[:\-]?\s*(\d{3})\b"),
    "debt_group": re.compile(r"(?:nhom no(?: cao nhat| hien tai)?|debt group|loan group)\s*[:\-]?\s*(?:nhom\s*)?([1-5])\b"),
    "total_outstanding": re.compile(r"(?:tong du no|du no hien tai|total outstanding|outstanding balance)\s*[:\-]?\s*([\d][\d., ]*)"),
    "monthly_debt_service": re.compile(r"(?:nghia vu tra no hang thang|tra no hang thang|monthly (?:debt service|repayment|payment))\s*[:\-]?\s*([\d][\d., ]*)"),
    "lenders_count": re.compile(r"(?:so (?:to chuc tin dung|tctd)(?: dang co quan he| co du no)?|number of (?:lenders|credit institutions))\s*[:\-]?\s*(\d{1,2})\b"),
    "bad_debt": re.compile(r"(?:no xau(?: trong)? 5 nam|bad debt (?:in|within) (?:the last )?5 years)\s*[:\-]?\s*(co|khong|yes|no)\b"),
    "card": re.compile(r"(?:the tin dung qua han|credit card overdue|qua han the)\s*[:\-]?\s*(co|khong|yes|no)\b"),
}


def extract_text(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""
    try:
        r = PdfReader(io.BytesIO(data))
        if len(r.pages) > 50:  # báo cáo CIC chỉ vài trang; tệp quá dài coi như không đọc được
            return ""
        out, total = [], 0
        for p in r.pages[:10]:
            t_ = (p.extract_text() or "")[:100_000]
            out.append(t_)
            total += len(t_)
            if total > 200_000:
                break
        return "\n".join(out)[:200_000]
    except Exception:
        return ""


def parse_text(text: str, today: date) -> dict:
    """Trả về {fields, parsed_ok, verified, missing}. verified=true chỉ khi có dấu hiệu CIC và các trường nhất quán."""
    s = _ascii(text or "")
    f: dict = {}
    if m := RX["report_date"].search(s):
        try:
            f["report_date"] = date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            pass
    if m := RX["cic_score"].search(s):
        f["cic_score"] = int(m.group(1))
    if m := RX["debt_group"].search(s):
        f["debt_group"] = int(m.group(1))
    for k in ("total_outstanding", "monthly_debt_service"):
        if m := RX[k].search(s):
            f[k] = _num(m.group(1))
    if m := RX["lenders_count"].search(s):
        f["lenders_count"] = int(m.group(1))
    if m := RX["bad_debt"].search(s):
        f["has_bad_debt_5y"] = m.group(1) in ("co", "yes")
    if m := RX["card"].search(s):
        f["card_overdue"] = m.group(1) in ("co", "yes")
    need = ("report_date", "debt_group", "total_outstanding")
    missing = [k for k in need if k not in f]
    parsed_ok = not missing
    ok = parsed_ok and bool(MARKER.search(s))
    if ok:
        rd = date.fromisoformat(f["report_date"])
        ok = rd <= today and (today - rd).days <= 365
        if "cic_score" in f and not (SCORE_MIN <= f["cic_score"] <= SCORE_MAX):
            ok = False
        if f.get("has_bad_debt_5y") and f["debt_group"] < 3 and f.get("total_outstanding", 0) > 0:
            pass  # nợ xấu đã tất toán vẫn có thể là nhóm 1 hiện tại: nhất quán
        if f["debt_group"] >= 2 and f.get("total_outstanding", 0) == 0:
            ok = False  # nhóm nợ 2+ mà không có dư nợ: mâu thuẫn
    if "cic_score" in f:
        f["score_band"] = score_band(f["cic_score"])
    return {"fields": f, "parsed_ok": parsed_ok, "verified": ok, "missing": missing}


def parse_pdf(data: bytes, today: date) -> dict:
    return parse_text(extract_text(data), today)


def consent_text(lang: str = "vi") -> str:
    return t(lang, "cic.consent")
