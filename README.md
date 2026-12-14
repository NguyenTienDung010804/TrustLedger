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

Tài khoản demo (mật khẩu `Demo1234`, chỉ dùng thử): `cafe@demo.vn`, `nongsan@demo.vn`, `thoitrang@demo.vn`, `canbo@nganhangxanh.vn`, `canbo@nganhangsao.vn`. Dữ liệu và tên ngân hàng đều là giả lập.

Stack: FastAPI + SQLAlchemy + SQLite · React 19 + Vite + Tailwind v4 + Recharts · Claude API. Mô tả API: [API.md](API.md).
