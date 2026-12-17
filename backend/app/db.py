import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{BASE / 'trustledger.db'}"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    # Serverless + Supabase pooler: không giữ pool, tắt prepared statements (transaction mode)
    from sqlalchemy.pool import NullPool
    engine = create_engine(DATABASE_URL, poolclass=NullPool, pool_pre_ping=True, connect_args={"prepare_threshold": None, "connect_timeout": 3})
    # Thử kết nối 1 lần; lỗi (sai mật khẩu, mạng) thì quay về SQLite tạm để web vẫn chạy
    try:
        with engine.connect() as _c:
            _c.execute(text("select 1"))
    except Exception as e:
        import re
        os.environ["BOOT_ERROR"] = re.sub(r"://[^@]*@", "://***@", f"{type(e).__name__}: {e}")[:400]
        DATABASE_URL = "sqlite:////tmp/trustledger.db"
        engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


# Postgres: đặt mọi bảng vào schema riêng (mặc định "trustledger") để dùng chung project Supabase an toàn
SCHEMA = None if DATABASE_URL.startswith("sqlite") else (os.getenv("DB_SCHEMA") or "trustledger")


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA)


def ensure_schema():
    if SCHEMA:
        with engine.begin() as c:
            c.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}"'))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate():
    """Nâng cấp nhẹ cho bảng đã tồn tại (create_all không thêm cột/chỉ mục vào bảng cũ). Mỗi lệnh độc lập, lỗi thì bỏ qua."""
    from sqlalchemy import inspect
    q = (lambda t: f'"{SCHEMA}".{t}') if SCHEMA else (lambda t: t)
    stmts = []
    try:
        cols = {c["name"] for c in inspect(engine).get_columns("businesses", schema=SCHEMA)}
    except Exception:
        cols = set()
    if cols and "cash_balance" not in cols:
        stmts.append(f"ALTER TABLE {q('businesses')} ADD COLUMN cash_balance BIGINT")
    # v3: cột mới, thêm idempotent (bỏ qua nếu đã có)
    want = {"businesses": [("owner_name", "VARCHAR(200) DEFAULT ''"), ("sector", "VARCHAR(20) DEFAULT ''"),
                           ("declared_revenue_12m", "BIGINT"), ("tax_filing_date", "DATE")],
            "transactions": [("created_at", "TIMESTAMP"), ("import_batch_id", "VARCHAR(40)"), ("edited_count", "INTEGER DEFAULT 0")],
            "audit_logs": [("prev_hash", "VARCHAR(64)")],
            "passport_documents": [("model_version", "VARCHAR(20)"), ("params_hash", "VARCHAR(64)"), ("prev_id", "VARCHAR(32)")]}
    for tb, cl in want.items():
        try:
            have = {c["name"] for c in inspect(engine).get_columns(tb, schema=SCHEMA)}
        except Exception:
            continue
        for name, typ in cl:
            if have and name not in have:
                stmts.append(f"ALTER TABLE {q(tb)} ADD COLUMN {name} {typ}")
    if SCHEMA:
        stmts.append(f"ALTER TABLE {q('transactions')} ALTER COLUMN amount TYPE BIGINT")
    stmts += [f"CREATE INDEX IF NOT EXISTS ix_tx_biz_date ON {q('transactions')} (business_id, date)",
              f"CREATE UNIQUE INDEX IF NOT EXISTS uq_tx_biz_dedup ON {q('transactions')} (business_id, dedup_key)",
              f"CREATE INDEX IF NOT EXISTS ix_audit_biz_at ON {q('audit_logs')} (business_id, at)",
              f"CREATE INDEX IF NOT EXISTS ix_audit_actor_at ON {q('audit_logs')} (actor_user_id, at)"]
    for s in stmts:
        try:
            with engine.begin() as c:
                c.execute(text(s))
        except Exception as e:
            print(f"[migrate] bỏ qua: {type(e).__name__}", flush=True)
