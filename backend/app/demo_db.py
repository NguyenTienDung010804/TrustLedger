"""CSDL demo dựng sẵn (backend/app/assets/demo.db) để khởi động lạnh không phải sinh dữ liệu.

- Dựng: `python scripts/build_demo_db.py` (chạy create_all + migrate + seed + seed_cic trên tệp mới rồi VACUUM).
- Khởi động: nếu CSDL SQLite đích chưa có, chép tệp dựng sẵn sang (vài ms), rồi DỜI mọi cột ngày/giờ thêm
  (hôm nay - ngày dựng) để dữ liệu luôn "tính đến hôm nay" như khi sinh trực tiếp, và nối lại chuỗi băm nhật ký.
- Thiếu tệp hoặc lỗi: trả False, boot() sẽ seed như cũ (dự phòng)."""
import os
import shutil
import sqlite3
from datetime import date
from pathlib import Path

ASSET = Path(__file__).resolve().parent / "assets" / "demo.db"
META = "demo_meta"


def sqlite_path(url: str) -> str | None:
    if not url.startswith("sqlite:///"):
        return None
    p = url[len("sqlite:///"):]
    return None if p in ("", ":memory:") else p


def _shift(path: str, days: int, today: date):
    """Dời mọi cột DATE/DATETIME của các bảng ứng dụng thêm `days` ngày (giữ nguyên phần thập phân giây)."""
    from .db import Base
    from sqlalchemy import Date, DateTime
    con = sqlite3.connect(path)
    try:
        have = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        for t in Base.metadata.sorted_tables:
            if t.name not in have:
                continue
            sets = []
            for c in t.columns:
                if isinstance(c.type, DateTime):
                    sets.append(f'"{c.name}" = CASE WHEN "{c.name}" IS NULL THEN NULL ELSE '
                                f'datetime("{c.name}", \'{days:+d} days\') || substr("{c.name}", 20) END')
                elif isinstance(c.type, Date):
                    sets.append(f'"{c.name}" = CASE WHEN "{c.name}" IS NULL THEN NULL ELSE date("{c.name}", \'{days:+d} days\') END')
            if sets and days:
                con.execute(f'UPDATE "{t.name}" SET ' + ", ".join(sets))
        con.execute(f"UPDATE {META} SET built_on = ?", (today.isoformat(),))
        con.commit()
    finally:
        con.close()


def restore(url: str) -> bool:
    """Chép CSDL demo dựng sẵn vào đích nếu đích chưa tồn tại. True nếu đã chép (bỏ qua seed nặng)."""
    from .services.analytics import today_vn
    path = sqlite_path(url)
    if not path or not ASSET.exists() or os.getenv("DEMO_PREBUILT", "1") == "0":
        return False
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return False
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".part"
        shutil.copyfile(ASSET, tmp)
        con = sqlite3.connect(tmp)
        try:
            built = date.fromisoformat(con.execute(f"select built_on from {META}").fetchone()[0])
        finally:
            con.close()
        today = today_vn()
        _shift(tmp, (today - built).days, today)
        os.replace(tmp, path)  # nguyên tử: tiến trình song song không thấy tệp dở dang
    except Exception as e:  # dự phòng: seed như cũ
        print(f"[demo_db] restore failed: {type(e).__name__}: {e}", flush=True)
        try:
            os.remove(path + ".part")
        except OSError:
            pass
        return False
    from .db import SessionLocal
    from .models import rebuild_audit_chain
    with SessionLocal() as db:  # mốc thời gian nhật ký đã dời: tính lại chuỗi băm
        rebuild_audit_chain(db)
    return True


def build(path: str):
    """Dựng tệp demo.db mới tại `path` (dùng trong scripts/build_demo_db.py, DATABASE_URL phải trỏ tới `path`)."""
    from .db import Base, engine, SessionLocal, migrate
    from .seed import seed, seed_cic
    from .services.analytics import today_vn
    Base.metadata.create_all(engine)
    migrate()
    with SessionLocal() as db:
        seed(db)
        seed_cic(db)
    engine.dispose()
    con = sqlite3.connect(path)
    try:
        con.execute(f"CREATE TABLE IF NOT EXISTS {META} (built_on TEXT NOT NULL)")
        con.execute(f"DELETE FROM {META}")
        con.execute(f"INSERT INTO {META} VALUES (?)", (today_vn().isoformat(),))
        con.commit()
        con.execute("VACUUM")
    finally:
        con.close()
