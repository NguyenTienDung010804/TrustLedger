# TrustLedger


**Dùng thử:** https://trust-ledger-coral.vercel.app
Sổ sách số và hộ chiếu tín dụng cho hộ kinh doanh Việt Nam. Chủ hộ chia sẻ hồ sơ cho ngân hàng bằng quyền có thời hạn (≤ 180 ngày) và thu hồi được bất cứ lúc nào.

- **Cổng Hộ kinh doanh:** tổng quan dòng tiền, nhập sao kê/hóa đơn/ảnh, giao dịch, dự báo, sức khỏe tài chính, độ tin cậy dữ liệu, hộ chiếu tín dụng, sổ S1a/S2a, chia sẻ dữ liệu, trợ lý AI.
- **Cổng Ngân hàng:** chỉ xem hồ sơ đã được cấp quyền, thử kịch bản trả nợ (DSCR), in memo thẩm định.
- Web + PWA, giao diện tiếng Việt.

## Chạy
```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # điền ANTHROPIC_API_KEY nếu muốn dùng AI
.venv/bin/uvicorn app.main:app --port 8000
```
```bash
cd frontend && npm install && npm run dev   # http://localhost:5173
```

Tài khoản demo (mật khẩu `Demo1234`, chỉ dùng thử): `cafe@demo.trustledger.app` (Corner Brew Coffee), `produce@demo.trustledger.app` (Green Valley Produce), `fashion@demo.trustledger.app` (Urban Thread Boutique), `grocery@demo.trustledger.app` (Sunrise Mini Mart), `banker@greenbank.demo` (Green Bank (Demo)), `banker@starbank.demo` (Star Bank (Demo)). Demo data is in English for foreign investors; the seed removes legacy `@demo.vn` demo accounts automatically. Dữ liệu và tên ngân hàng đều là giả lập.

Stack: FastAPI + SQLAlchemy + SQLite · React 19 + Vite + Tailwind v4 + Recharts · Claude API. Mô tả API: [API.md](API.md).

## Agent miễn phí (dòng tiền, thuế)

Trang `/app/agents`. Mọi con số do code tính; LLM (miễn phí, chuẩn OpenAI) chỉ viết đoạn tóm tắt và trả lời Q&A có trích dẫn. Không cấu hình khóa nào thì agent vẫn chạy, dùng mẫu cố định. Định danh (MST, số điện thoại, số tài khoản, email, tên) được che trước khi gửi. Trợ lý Claude cũ (`ANTHROPIC_API_KEY`) vẫn giữ nguyên.

| Biến môi trường | Ý nghĩa |
|---|---|
| `GROQ_API_KEY`, `GROQ_MODEL` (mặc định `llama-3.3-70b-versatile`) | Nhà cung cấp thứ 1 |
| `CEREBRAS_API_KEY`, `CEREBRAS_MODEL` (mặc định `llama-3.3-70b`) | Dự phòng thứ 2 |
| `CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_API_TOKEN` (hoặc `CF_ACCOUNT_ID` + `CF_API_TOKEN`), `CLOUDFLARE_MODEL` | Dự phòng thứ 3 (Workers AI) |
| `LLM_TIMEOUT_S` (mặc định 20) | Quá thời gian, 429 hoặc 5xx thì chuyển nhà cung cấp kế tiếp |
| `WORKER_SECRET` | Bật `POST /api/v1/agents/worker` (header `X-Worker-Secret`) cho pg_cron/pg_net gọi mỗi phút. Không đặt: job chạy trực tiếp khi người dùng yêu cầu |
| `REVENUE_EXEMPT` (mặc định 500000000) | Ngưỡng doanh thu năm không chịu thuế, cần kiểm chứng |

Hàng đợi: bảng `jobs` (queued, running, done, error); mỗi lượt xử lý giới hạn 45s. Vercel Hobby giới hạn cron nên job đang chờ của người dùng còn được xử lý tranh thủ khi họ gọi API agent.
