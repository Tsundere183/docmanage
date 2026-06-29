"""测试环境配置"""

BASE_URL = "http://192.168.130.58:5173"
UPLOAD_REQUEST_PATH = "/data/UploadRequest"
LOGIN_PATH = "/login"

USERNAME = "liudehui"
PASSWORD = "123456"

# 常见 API 路径候选（自动探测时使用）
LOGIN_API_CANDIDATES = [
    "/api/login",
    "/api/auth/login",
    "/api/user/login",
    "/login",
    "/data/login",
]

UPLOAD_API_CANDIDATES = [
    "/api/UploadRequest",
    "/api/uploadRequest",
    "/api/upload/request",
    "/data/UploadRequest",
    "/api/data/UploadRequest",
]

# 边界值常量
BOUNDARY = {
    "username_min_len": 1,
    "username_max_len": 50,
    "password_min_len": 6,
    "password_max_len": 32,
    "title_max_len": 200,
    "description_max_len": 2000,
    "file_max_size_mb": 50,
    "file_min_size_bytes": 1,
}
