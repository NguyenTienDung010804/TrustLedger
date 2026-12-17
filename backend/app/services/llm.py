"""Bộ định tuyến LLM miễn phí, chuẩn OpenAI (chat/completions) qua httpx.

Chuỗi nhà cung cấp lấy từ env: Groq > Cerebras > Cloudflare Workers AI. Lỗi 429, 5xx hoặc quá thời gian
(LLM_TIMEOUT_S, mặc định 20s) thì chuyển sang nhà cung cấp kế tiếp. Không có khóa nào thì trả None để
nơi gọi dùng mẫu cố định. Mọi định danh cá nhân được che trước khi gửi đi. Không bao giờ ghi log prompt.
"""
import os
import re
import time
import logging

log = logging.getLogger("trustledger.llm")


def providers() -> list[dict]:
    out = []
    if os.getenv("GROQ_API_KEY"):
        out.append({"name": "groq", "base": "https://api.groq.com/openai/v1", "key": os.getenv("GROQ_API_KEY"),
                    "model": os.getenv("GROQ_MODEL") or "llama-3.3-70b-versatile"})
    if os.getenv("CEREBRAS_API_KEY"):
        out.append({"name": "cerebras", "base": "https://api.cerebras.ai/v1", "key": os.getenv("CEREBRAS_API_KEY"),
                    "model": os.getenv("CEREBRAS_MODEL") or "llama-3.3-70b"})
    acc = os.getenv("CLOUDFLARE_ACCOUNT_ID") or os.getenv("CF_ACCOUNT_ID")
    tok = os.getenv("CLOUDFLARE_API_TOKEN") or os.getenv("CF_API_TOKEN")
    if acc and tok:
        out.append({"name": "cloudflare", "base": f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/v1", "key": tok,
                    "model": os.getenv("CLOUDFLARE_MODEL") or "@cf/meta/llama-3.3-70b-instruct-fp8-fast"})
    return out


def status() -> dict:
    ps = providers()
    return {"enabled": bool(ps), "providers": [p["name"] for p in ps], "model": ps[0]["model"] if ps else None,
            "free_model": True}


# ---- Che định danh cá nhân ----
_PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.-]?\d){9,10}(?!\d)")),
    ("TAXCODE", re.compile(r"(?<!\d)\d{10}(?:-\d{3})?(?!\d)")),
    ("ACCOUNT", re.compile(r"(?<!\d)\d{8,19}(?!\d)")),
]


def mask(text: str, names: list[str] | None = None) -> tuple[str, dict]:
    """Thay định danh bằng token [KIND_n]. Trả (văn bản đã che, bảng tra để khôi phục)."""
    table: dict[str, str] = {}
    for n in sorted({x for x in (names or []) if x and len(x) >= 3}, key=len, reverse=True):
        tok = f"[NAME_{len(table) + 1}]"
        if n in text:
            table[tok] = n
            text = text.replace(n, tok)
    for kind, rx in _PATTERNS:
        def rep(m, kind=kind):
            tok = f"[{kind}_{len(table) + 1}]"
            table[tok] = m.group(0)
            return tok
        text = rx.sub(rep, text)
    return text, table


def unmask(text: str, table: dict) -> str:
    for tok, v in table.items():
        text = text.replace(tok, v)
    return text


def timeout_s() -> float:
    try:
        return float(os.getenv("LLM_TIMEOUT_S") or 20)
    except ValueError:
        return 20.0


def complete(messages: list[dict], max_tokens: int = 400, temperature: float = 0.2, names: list[str] | None = None,
             transport=None) -> dict | None:
    """Gọi chuỗi nhà cung cấp. Trả {"text", "provider", "model", "latency_ms"} hoặc None nếu không có/không gọi được."""
    ps = providers()
    if not ps:
        return None
    table: dict = {}
    safe = []
    for m in messages:
        t, tb = mask(str(m.get("content", "")), names)
        # gộp bảng (token có thể trùng số giữa các tin nhắn: đánh lại tiền tố theo vị trí)
        for k, v in tb.items():
            if k in table and table[k] != v:
                nk = k[:-1] + f"_{len(table)}]"
                t = t.replace(k, nk)
                k = nk
            table[k] = v
        safe.append({"role": m.get("role", "user"), "content": t})
    for p in ps:
        t0 = time.monotonic()
        try:
            import httpx  # nạp muộn: chỉ khi thật sự gọi LLM (giảm thời gian khởi động lạnh)
            with httpx.Client(timeout=timeout_s(), transport=transport) as c:
                r = c.post(p["base"] + "/chat/completions", headers={"Authorization": "Bearer " + p["key"]},
                           json={"model": p["model"], "messages": safe, "max_tokens": max_tokens, "temperature": temperature})
            if r.status_code == 429 or r.status_code >= 500:
                log.warning("llm %s http %s, fallback", p["name"], r.status_code)
                continue
            if r.status_code >= 400:
                log.warning("llm %s http %s", p["name"], r.status_code)
                continue
            text = r.json()["choices"][0]["message"]["content"] or ""
            text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
            if not text:
                continue
            return {"text": unmask(text, table), "provider": p["name"], "model": p["model"],
                    "latency_ms": int((time.monotonic() - t0) * 1000)}
        except (httpx.TimeoutException, httpx.TransportError, KeyError, IndexError, ValueError) as e:
            log.warning("llm %s error %s, fallback", p["name"], type(e).__name__)
            continue
    return None
