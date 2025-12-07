from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from app.config import settings
from app.schemas import TokenData
from uuid import UUID

# ============= TẠO ACCESS TOKEN =============
def create_access_token(data: Dict[str, Any]) -> str:
    """
    Tạo JWT access token (ngắn hạn)
    
    Args:
        data: Dictionary chứa thông tin cần encode
              Thường là {"sub": user_id}
              
    Returns:
        JWT token string
        
    Example:
        >>> token = create_access_token({"sub": "550e8400-..."})
        >>> print(token)
        'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'
    """
    
    # 1. Copy data để không thay đổi original dict
    to_encode = data.copy()
    
    """
    TẠI SAO PHẢI COPY?
    
    Không copy:
      data = {"sub": "user123"}
      to_encode = data  # ← Cùng reference!
      to_encode["exp"] = ...
      
      print(data)  # {"sub": "user123", "exp": ...}
      ← data bị thay đổi!
    
    Có copy:
      data = {"sub": "user123"}
      to_encode = data.copy()  # ← Copy mới!
      to_encode["exp"] = ...
      
      print(data)  # {"sub": "user123"}
      ← data không đổi
    """
    
    # 2. Tính thời gian hết hạn
    expire = datetime.utcnow() + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    
    """
    GIẢI THÍCH THỜI GIAN:
    
    datetime.utcnow():
      - Lấy thời gian hiện tại theo UTC
      - UTC = Coordinated Universal Time (giờ chuẩn quốc tế)
      - Ví dụ: 2024-01-01 10:00:00
    
    timedelta(minutes=30):
      - Khoảng thời gian 30 phút
      - Có thể dùng: days, hours, minutes, seconds
    
    expire = utcnow + timedelta:
      - Thời gian hết hạn = Hiện tại + 30 phút
      - Ví dụ: 2024-01-01 10:30:00
    
    TẠI SAO DÙNG UTC?
      - Tránh vấn đề múi giờ
      - Server ở Việt Nam (UTC+7)
      - Client ở Mỹ (UTC-5)
      - Dùng UTC → Không bị lỗi
    """
    
    # 3. Thêm expiration vào payload
    to_encode.update({"exp": expire})
    
    """
    PAYLOAD SAU KHI UPDATE:
    
    Input data:
    {
      "sub": "550e8400-...",
      "email": "john@company.com"
    }
    
    Sau khi update:
    {
      "sub": "550e8400-...",
      "email": "john@company.com",
      "exp": 1709820000  ← Unix timestamp
    }
    
    Unix timestamp là gì?
      - Số giây từ 1970-01-01 00:00:00 UTC
      - Ví dụ: 1709820000 = 2024-03-07 14:00:00 UTC
      - Dùng timestamp để dễ so sánh thời gian
    """
    
    # 4. Encode thành JWT token
    encoded_jwt = jwt.encode(
        to_encode,
        # Payload (dữ liệu cần encode)
        
        settings.secret_key,
        # Secret key để tạo signature
        # PHẢI GIỮ BÍ MẬT!
        
        algorithm=settings.algorithm
        # Thuật toán mã hóa (HS256)
    )
    
    """
    QUÁ TRÌNH ENCODE:
    
    1. Tạo header:
       header = {"alg": "HS256", "typ": "JWT"}
       encoded_header = base64(json.dumps(header))
    
    2. Encode payload:
       encoded_payload = base64(json.dumps(to_encode))
    
    3. Tạo signature:
       data = encoded_header + "." + encoded_payload
       signature = HMAC-SHA256(data, secret_key)
       encoded_signature = base64(signature)
    
    4. Kết hợp:
       token = encoded_header + "." + encoded_payload + "." + encoded_signature
    
    Kết quả:
       eyJhbGc...  .  eyJzdWI...  .  SflKxwR...
       ↑ header      ↑ payload      ↑ signature
    """
    
    return encoded_jwt


# ============= TẠO REFRESH TOKEN =============
def create_refresh_token(data: Dict[str, Any]) -> str:
    """
    Tạo JWT refresh token (dài hạn)
    
    Refresh token dùng để lấy access token mới khi hết hạn
    
    Args:
        data: Dictionary chứa thông tin (thường là {"sub": user_id})
        
    Returns:
        JWT refresh token string
    """
    to_encode = data.copy()
    
    # Refresh token hết hạn sau 7 ngày
    expire = datetime.utcnow() + timedelta(
        days=settings.refresh_token_expire_days
    )
    
    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    
    return encoded_jwt

"""
ACCESS TOKEN vs REFRESH TOKEN:

┌─────────────────────────────────────────────────────────────┐
│  ACCESS TOKEN (Ngắn hạn - 30 phút)                           │
└─────────────────────────────────────────────────────────────┘

Mục đích:
  - Truy cập API
  - Gửi trong mỗi request

Đặc điểm:
  - Hết hạn nhanh (30 phút)
  - Nếu bị đánh cắp → Hacker chỉ dùng được 30 phút
  - Lưu trong memory (không lưu localStorage)

Sử dụng:
  GET /api/v1/users/me
  Headers:
    Authorization: Bearer <access_token>


┌─────────────────────────────────────────────────────────────┐
│  REFRESH TOKEN (Dài hạn - 7 ngày)                            │
└─────────────────────────────────────────────────────────────┘

Mục đích:
  - Lấy access token mới khi hết hạn
  - KHÔNG dùng để truy cập API

Đặc điểm:
  - Hết hạn chậm (7 ngày)
  - Lưu trong httpOnly cookie (an toàn hơn)
  - Chỉ dùng cho endpoint /refresh

Sử dụng:
  POST /api/v1/auth/refresh
  Body:
    {
      "refresh_token": "<refresh_token>"
    }
  
  Response:
    {
      "access_token": "<new_access_token>",
      "refresh_token": "<new_refresh_token>"
    }


FLOW HOÀN CHỈNH:

1. User login:
   → Server trả access_token (30 phút) + refresh_token (7 ngày)

2. User gọi API:
   → Gửi access_token
   → Server verify → OK

3. Access token hết hạn (sau 30 phút):
   → User gọi API → 401 Unauthorized
   → Client tự động gọi /refresh với refresh_token
   → Server trả access_token mới
   → Client retry request với token mới

4. Refresh token hết hạn (sau 7 ngày):
   → User phải login lại
"""