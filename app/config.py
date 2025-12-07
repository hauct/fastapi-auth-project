from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    """
    Class chứa tất cả cấu hình của ứng dụng
    
    Tại sao dùng Pydantic Settings?
    - Tự động load từ file .env
    - Validate kiểu dữ liệu
    - Type hints rõ ràng
    """
    
    # ============= APP SETTINGS =============
    app_name: str = "User Management API"
    app_version: str = "2.0.0"
    debug: bool = False
    
    # ============= DATABASE =============
    database_url: str = "postgresql://postgres:postgres@localhost:5432/user_management"
    # Format: postgresql://username:password@host:port/database_name
    
    # Giải thích:
    # - postgresql:// → Loại database
    # - postgres:postgres → username:password
    # - localhost:5432 → host:port (5432 là port mặc định của PostgreSQL)
    # - user_management → tên database
    
    # ============= JWT (JSON Web Token) =============
    secret_key: str = "your-secret-key-change-this-in-production"
    # Secret key để mã hóa JWT token
    # QUAN TRỌNG: Phải thay đổi trong production!
    # Tạo secret key ngẫu nhiên:
    # python -c "import secrets; print(secrets.token_hex(32))"
    
    algorithm: str = "HS256"
    # Thuật toán mã hóa JWT (HS256 là phổ biến nhất)
    
    access_token_expire_minutes: int = 30
    # Access token hết hạn sau 30 phút
    # Access token: Token ngắn hạn để truy cập API
    
    refresh_token_expire_days: int = 7
    # Refresh token hết hạn sau 7 ngày
    # Refresh token: Token dài hạn để lấy access token mới
    
    # ============= CORS =============
    allowed_origins: list[str] = ["http://localhost:3000"]
    # Danh sách domain được phép gọi API
    # Ví dụ: Frontend React chạy ở localhost:3000
    
    class Config:
        env_file = ".env"  # Đọc từ file .env
        case_sensitive = False  # Không phân biệt hoa thường

@lru_cache()
def get_settings() -> Settings:
    """
    Lấy settings instance (cached)
    
    @lru_cache() là gì?
    - Decorator của Python để cache kết quả
    - Chỉ tạo Settings object 1 lần duy nhất
    - Các lần sau sẽ dùng lại object đã tạo
    
    Tại sao cần cache?
    - Tránh đọc file .env nhiều lần
    - Tăng performance
    """
    return Settings()

# Tạo instance global để dùng trong toàn bộ app
settings = get_settings()