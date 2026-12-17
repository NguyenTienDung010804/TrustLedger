import os

# Test gọi đăng nhập rất nhiều lần từ cùng một "IP": nới giới hạn tần suất (test riêng sẽ đặt lại về 1)
os.environ.setdefault("RATE_LIMIT_SCALE", "1000")
