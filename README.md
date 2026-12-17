# TrustLedger

[![CI](https://github.com/NguyenTienDung010804/TrustLedger/actions/workflows/ci.yml/badge.svg)](https://github.com/NguyenTienDung010804/TrustLedger/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Live demo:** https://trust-ledger-coral.vercel.app

Sổ sách số và hộ chiếu tín dụng cho hộ kinh doanh Việt Nam. Chủ hộ chia sẻ hồ sơ cho ngân hàng bằng quyền có thời hạn (tối đa 180 ngày) và thu hồi được bất cứ lúc nào.

*Digital books and a credit passport for Vietnamese household businesses. Owners share a verifiable profile with the banks they choose, for a limited time, and can revoke access at any moment.*

## Tính năng / Features

- **Cổng Hộ kinh doanh (business portal):** tổng quan dòng tiền, nhập sao kê CSV/XLSX/XML hoặc ảnh hóa đơn, phân loại giao dịch, dự báo, sức khỏe tài chính, độ tin cậy dữ liệu, hộ chiếu tín dụng PDF song ngữ có mã xác minh, sổ S1a/S2a, báo cáo CIC, chia sẻ dữ liệu, trợ lý AI, agent dòng tiền và thuế.
- **Cổng Ngân hàng (bank portal):** chỉ xem hồ sơ đã được cấp quyền theo từng phạm vi, thử kịch bản trả nợ (DSCR), in memo thẩm định.
- **Xác minh công khai:** `/verify/<mã tài liệu>` đối chiếu tài liệu đã phát hành, chỉ trả dữ liệu tối thiểu.
- Web + PWA, giao diện tiếng Việt và tiếng Anh.

## Tài khoản demo / Demo accounts

Mật khẩu `Demo1234` (chỉ dùng thử, dữ liệu giả lập):

| Vai trò | Email |
|---|---|
| Hộ kinh doanh | `cafe@demo.trustledger.app`, `produce@demo.trustledger.app`, `fashion@demo.trustledger.app`, `grocery@demo.trustledger.app` |
| Cán bộ ngân hàng | `banker@greenbank.demo`, `banker@starbank.demo` |

## Kiến trúc / Architecture

```
Trình duyệt (React 19 + Vite + Tailwind v4, PWA)
        |  /api/*  (cùng tên miền, rewrite trên Vercel)
        v
FastAPI (Vercel Python serverless, api/index.py)
        |  SQLAlchemy
        v
PostgreSQL (Supabase, schema riêng)  hoặc SQLite khi chạy máy cá nhân
```

- `backend/app/routers`: auth, hộ kinh doanh, ngân hàng, xác minh công khai, agent.
- `backend/app/services`: chấm điểm, hộ chiếu, CIC, nhập tệp, PDF, LLM, hàng đợi job.
- `frontend/src`: trang React, i18n, client API.
- Phương pháp chấm điểm: [docs/METHODOLOGY.md](docs/METHODOLOGY.md). Giá và agent: [docs/PRICING_AND_AGENTS.md](docs/PRICING_AND_AGENTS.md). API: [API.md](API.md).

## Chạy máy cá nhân / Local setup

```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # tùy chọn: điền khóa AI
.venv/bin/uvicorn app.main:app --port 8000
```

```bash
cd frontend && npm install && npm run dev   # http://localhost:5173
```

## Kiểm thử / Tests

```bash
cd backend && .venv/bin/pytest -q
cd frontend && npm run build
```

GitHub Actions chạy cả hai ở mỗi lần push và pull request (`.github/workflows/ci.yml`).

## Biến môi trường / Environment variables

| Biến | Bắt buộc | Ý nghĩa |
|---|---|---|
| `JWT_SECRET` | Có (production) | Khóa ký phiên đăng nhập, ngẫu nhiên tối thiểu 32 ký tự (khuyến nghị `openssl rand -hex 32`). Thiếu thì hệ thống dùng khóa ngẫu nhiên tạm thời, không bao giờ dùng khóa công khai |
| `DATABASE_URL` | Có (production) | Chuỗi kết nối PostgreSQL. Không đặt: dùng SQLite cục bộ |
| `DB_SCHEMA` | Không | Schema Postgres, mặc định `trustledger` |
| `PUBLIC_BASE_URL` | Khuyến nghị | Tên miền dùng trong liên kết xác minh trên PDF (ví dụ `https://trust-ledger-coral.vercel.app`) |
| `DEMO_MODE` | Không | Mặc định bật; chỉ tài khoản demo mới dùng được nút mô phỏng tra cứu CIC |
| `CRON_SECRET` | Khuyến nghị | Vercel Cron gửi `Authorization: Bearer <CRON_SECRET>` tới `/api/v1/agents/worker` mỗi ngày |
| `WORKER_SECRET` | Không | Cho trình lập lịch khác gọi worker với header `X-Worker-Secret` |
| `ANTHROPIC_API_KEY` | Không | Trợ lý AI và đọc ảnh hóa đơn |
| `GROQ_API_KEY`, `GROQ_MODEL` | Không | Nhà cung cấp LLM thứ 1 cho agent (mặc định `llama-3.3-70b-versatile`) |
| `CEREBRAS_API_KEY`, `CEREBRAS_MODEL` | Không | Dự phòng thứ 2 |
| `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_MODEL` | Không | Dự phòng thứ 3 (Workers AI) |
| `LLM_TIMEOUT_S` | Không | Mặc định 20 giây |
| `REVENUE_EXEMPT` | Không | Ngưỡng doanh thu năm không chịu thuế, mặc định 500000000 |
| `RATE_LIMIT_SCALE` | Không | Hệ số nhân cho mọi giới hạn tần suất (mặc định 1) |

Không có khóa LLM nào thì agent vẫn chạy bằng mẫu cố định. Định danh (MST, số điện thoại, số tài khoản, email, tên) được che trước khi gửi tới LLM.

## Triển khai / Deployment (Vercel)

1. Import repo vào Vercel; `vercel.json` đã cấu hình build, rewrite, header bảo mật và cron.
2. Đặt `JWT_SECRET`, `DATABASE_URL`, `PUBLIC_BASE_URL`, `CRON_SECRET` trong Project Settings, Environment Variables.
3. Khuyến nghị thêm luật Firewall giới hạn tần suất cho `/api/v1/auth/*` và `/api/v1/verify/*`.

Hàng đợi job: bảng `jobs` (queued, running, done, error), mỗi lượt xử lý tối đa 45 giây. Cron chạy hằng ngày (giới hạn gói Hobby); job của người dùng còn được xử lý ngay khi họ gọi API agent.

## Bảo mật / Security

- **Xác thực:** mật khẩu băm bcrypt; JWT HS256 hết hạn sau 12 giờ, vai trò được kiểm tra lại với CSDL ở mỗi yêu cầu; thời gian phản hồi đăng nhập như nhau dù email có tồn tại hay không.
- **Giới hạn tần suất:** đăng nhập theo IP và theo cặp IP + email (không ai khóa được tài khoản của người khác), đăng ký theo IP, xác minh công khai theo IP, AI theo người dùng. Bộ đếm lưu trong CSDL nên dùng chung giữa các instance serverless.
- **Phân quyền dữ liệu:** mọi truy vấn lọc theo hộ kinh doanh của người đăng nhập; ngân hàng chỉ đọc được hồ sơ có quyền chia sẻ còn hiệu lực và đúng phạm vi. Có test chống truy cập chéo (IDOR).
- **Nhật ký kiểm toán:** chỉ ghi thêm, nối chuỗi băm SHA-256; `GET /api/v1/audit/verify` kiểm tra toàn vẹn cả chuỗi.
- **Tệp tải lên:** giới hạn dung lượng, kiểm tra chữ ký tệp, chống zip bomb với XLSX, XML qua `defusedxml` (chặn XXE), dừng sớm khi quá số dòng; tệp không được ghi ra đĩa. Báo cáo CIC tải lên luôn được tính là tự khai vì chưa kiểm chứng được chữ ký số.
- **Header HTTP:** CSP chặt, HSTS, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`; API trả `Cache-Control: no-store`.
- **Lỗi:** không trả stack trace hay chi tiết nội bộ; thông báo lỗi theo ngôn ngữ (`?lang=en`, header `X-Lang` hoặc `Accept-Language`).
- **SQL:** chỉ dùng SQLAlchemy ORM/Core có tham số.

Phát hiện lỗ hổng bảo mật: vui lòng báo riêng cho nhóm phát triển, không mở issue công khai.

## Giấy phép / License

[MIT](LICENSE) © 2026 TrustLedger team
