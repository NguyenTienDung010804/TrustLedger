"""Bản dịch thông báo lỗi API sang tiếng Anh. Ngôn ngữ lấy theo: tham số ?lang, header X-Lang, rồi Accept-Language."""
import re

EN = {
    "Chưa đăng nhập": "You are not signed in",
    "Email hoặc mật khẩu không đúng": "Incorrect email or password",
    "Phiên đăng nhập không hợp lệ hoặc đã hết hạn": "Your session is invalid or has expired",
    "Sai khóa worker": "Invalid worker key",
    "Tài khoản không tồn tại": "Account not found",
    "Chỉ dành cho cán bộ ngân hàng": "Bank officers only",
    "Chỉ dành cho hộ kinh doanh": "Business owners only",
    "Doanh nghiệp chưa cấp quyền hoặc đã thu hồi quyền chia sẻ dữ liệu": "The business has not granted access or has revoked it",
    "Doanh nghiệp không chia sẻ phạm vi này": "The business has not shared this scope",
    "Worker chưa bật": "Worker is not enabled",
    "Không tìm thấy báo cáo CIC": "CIC report not found",
    "Không tìm thấy giao dịch": "Transaction not found",
    "Không tìm thấy khai báo": "Declaration not found",
    "Không tìm thấy ngân hàng": "Bank not found",
    "Không tìm thấy quyền chia sẻ": "Consent not found",
    "Không tìm thấy": "Not found",
    "Phương thức không hỗ trợ": "Method not allowed",
    "Email đã được đăng ký": "This email is already registered",
    "Yêu cầu không ở trạng thái chờ": "The request is not pending",
    "Đã có yêu cầu đang xử lý": "A request is already in progress",
    "Tệp quá lớn (tối đa 2 MB)": "File too large (max 2 MB)",
    "Tệp quá lớn (tối đa 5 MB)": "File too large (max 5 MB)",
    "Ảnh quá lớn (tối đa 5 MB)": "Image too large (max 5 MB)",
    "Định dạng ảnh không hỗ trợ": "Unsupported image format",
    "Bạn cần đồng ý với điều khoản sử dụng": "You need to accept the terms of use",
    "Cần tên bên cho vay": "Lender name is required",
    "Cần tệp PDF báo cáo CIC": "A CIC report PDF is required",
    "Cần xác nhận toàn bộ cam kết phiên bản hiện hành": "Please confirm all statements of the current version",
    "Cần đồng ý chia sẻ dữ liệu CIC (phiên bản hiện hành)": "Consent to share CIC data (current version) is required",
    "Danh mục không hợp lệ": "Invalid category",
    "Không sửa được kết quả tra cứu hỗ trợ": "Assisted lookup results cannot be edited",
    "Không tìm thấy cột Ngày và Số tiền trong tệp": "Could not find Date and Amount columns in the file",
    "Không đọc được tệp, vui lòng kiểm tra định dạng": "Could not read the file, please check its format",
    "Mật khẩu phải có ít nhất 8 ký tự": "Password must be at least 8 characters",
    "Mật khẩu tối đa 72 byte": "Password must be at most 72 bytes",
    "Ngày báo cáo không hợp lệ": "Invalid report date",
    "Nhóm ngành phải từ 1 đến 4": "Industry group must be between 1 and 4",
    "Phạm vi chia sẻ không hợp lệ": "Invalid sharing scope",
    "Thiếu ảnh tải lên": "No image uploaded",
    "Thời hạn chia sẻ phải từ 1 ngày trở lên": "Sharing period must be at least 1 day",
    "Thời hạn chia sẻ tối đa là 180 ngày": "Sharing period is at most 180 days",
    "Tin nhắn cuối phải là câu hỏi của bạn": "The last message must be your question",
    "Bạn đã dùng AI quá nhiều, thử lại sau ít phút": "AI usage limit reached, please try again shortly",
    "Đăng nhập sai quá nhiều lần, thử lại sau 15 phút": "Too many failed sign-in attempts, try again in 15 minutes",
    "Đăng ký quá nhiều lần, thử lại sau": "Too many sign-ups, please try again later",
    "Quá nhiều yêu cầu, vui lòng thử lại sau": "Too many requests, please try again later",
    "Quá nhiều yêu cầu xác minh, vui lòng thử lại sau": "Too many verification requests, please try again later",
    "Không thể kết nối dịch vụ AI, vui lòng thử lại sau": "Could not reach the AI service, please try again later",
    "Chưa cấu hình ANTHROPIC_API_KEY nên tính năng AI tạm thời không khả dụng.": "AI features are temporarily unavailable.",
    "Hệ thống đang bận, vui lòng thử lại": "Something went wrong, please try again",
    "Tệp Excel quá lớn sau khi giải nén": "The Excel file is too large when unpacked",
    "Tệp Excel có cấu trúc bất thường": "The Excel file has an unusual structure",
    "Tệp Excel không hợp lệ": "Invalid Excel file",
    "Tệp XML không hợp lệ": "Invalid XML file",
    "Tệp CSV không hợp lệ": "Invalid CSV file",
    "Định dạng tệp không được hỗ trợ (chỉ .csv, .xlsx, .xml)": "Unsupported file type (only .csv, .xlsx, .xml)",
}
PATTERNS = [(re.compile(r"^Tệp có quá nhiều dòng \(tối đa (\d+)\)$"), "The file has too many rows (max {0})")]

FIELD_EN = {"email": "Email", "password": "Password", "name": "Full name", "business_name": "Business name", "tax_code": "Tax code",
            "industry_group": "Industry group", "agree": "Terms agreement", "bank_id": "Bank", "scopes": "Sharing scopes",
            "purpose": "Purpose", "days": "Duration", "loan_amount": "Loan amount", "months": "Term (months)", "rate_pct": "Interest rate",
            "messages": "Messages", "content": "Message content", "role": "Message role", "items": "Transactions", "amount": "Amount",
            "date": "Date", "direction": "Direction", "description": "Description", "category": "Category", "file": "File",
            "image": "Image", "year": "Year", "quarter": "Quarter", "opening_balance": "Opening balance", "page": "Page"}


def request_lang(request) -> str:
    q = (request.query_params.get("lang") or "").lower()
    if q in ("vi", "en"):
        return q
    h = (request.headers.get("x-lang") or "").lower()
    if h in ("vi", "en"):
        return h
    al = (request.headers.get("accept-language") or "").lower().strip()
    return "en" if al.startswith("en") else "vi"


def translate(msg, lang: str):
    if lang != "en" or not isinstance(msg, str):
        return msg
    if msg in EN:
        return EN[msg]
    for rx, tpl in PATTERNS:
        if m := rx.match(msg):
            return tpl.format(*m.groups())
    return msg
