from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
from datetime import datetime
from uuid import UUID
import re

# ============= BASE USER SCHEMA =============
class UserBase(BaseModel):
    """
    Base schema chứa các fields chung
    
    Tại sao tách ra UserBase?
    - DRY (Don't Repeat Yourself)
    - UserCreate, UserUpdate, UserResponse đều dùng chung
    - Dễ maintain: Thay đổi 1 chỗ → Áp dụng cho tất cả
    """
    
    email: EmailStr
    # EmailStr là gì?
    # - Kiểu dữ liệu đặc biệt của Pydantic
    # - Tự động validate format email
    # - "john@company.com" ✓
    # - "invalid-email" ✗ → Raise ValidationError
    
    full_name: str = Field(..., min_length=1, max_length=100)
    # Field(...) là gì?
    # - ... = Required (bắt buộc phải có)
    # - min_length=1 → Không cho phép string rỗng
    # - max_length=100 → Tối đa 100 ký tự
    
    age: Optional[int] = Field(None, ge=18, le=65)
    # Optional[int] = int hoặc None
    # None = Giá trị mặc định (không bắt buộc)
    # ge=18 → Greater or Equal (≥ 18)
    # le=65 → Less or Equal (≤ 65)
    
    # ============= CUSTOM VALIDATORS =============
    
    @field_validator('email')
    @classmethod
    def validate_company_email(cls, v: str) -> str:
        """
        Custom validator cho email
        
        Cách hoạt động:
        1. Pydantic validate EmailStr format trước
        2. Sau đó chạy custom validator này
        3. Nếu pass → Trả về giá trị
        4. Nếu fail → Raise ValueError
        
        Tại sao cần @classmethod?
        - Validator là method của class, không phải instance
        - cls = class itself (UserBase)
        - v = giá trị cần validate
        """
        if not v.endswith('@company.com'):
            raise ValueError('Email must be @company.com')
        return v
    
    """
    FLOW VALIDATION:
    
    Input: "john@gmail.com"
      ↓
    EmailStr validation → ✓ (format đúng)
      ↓
    validate_company_email → ✗ (không phải @company.com)
      ↓
    Raise: ValueError('Email must be @company.com')
      ↓
    FastAPI trả về: 422 Unprocessable Entity
    {
      "detail": [
        {
          "loc": ["body", "email"],
          "msg": "Email must be @company.com",
          "type": "value_error"
        }
      ]
    }
    """
    
    @field_validator('full_name')
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        """
        Validate full name không chứa số
        
        any() là gì?
        - any(iterable) → True nếu có ít nhất 1 phần tử True
        - any([False, False, True]) → True
        - any([False, False, False]) → False
        
        char.isdigit() là gì?
        - Kiểm tra ký tự có phải số không
        - '5'.isdigit() → True
        - 'a'.isdigit() → False
        """
        if any(char.isdigit() for char in v):
            # Generator expression: (char.isdigit() for char in v)
            # Duyệt qua từng ký tự, check có số không
            raise ValueError('Full name cannot contain numbers')
        
        return v.strip()
        # strip() → Xóa khoảng trắng đầu/cuối
        # "  John Doe  " → "John Doe"
    
    """
    VÍ DỤ VALIDATION:
    
    ✓ "John Doe" → Pass
    ✓ "Nguyễn Văn A" → Pass
    ✗ "John123" → Fail (có số)
    ✗ "User 1" → Fail (có số)
    """


# ============= USER CREATE SCHEMA =============
class UserCreate(UserBase):
    """
    Schema cho việc tạo user mới
    
    Kế thừa từ UserBase → Có tất cả fields của UserBase
    Thêm field password
    """
    
    password: str = Field(..., min_length=8)
    # Password tối thiểu 8 ký tự
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        """
        Validate password phức tạp
        
        Yêu cầu:
        - Ít nhất 1 chữ HOA
        - Ít nhất 1 số
        - Ít nhất 1 ký tự đặc biệt
        
        re.search() là gì?
        - Regular Expression (Regex) search
        - Tìm pattern trong string
        - Trả về Match object nếu tìm thấy, None nếu không
        """
        
        # Check chữ HOA
        if not re.search(r'[A-Z]', v):
            # r'[A-Z]' → Pattern: Bất kỳ ký tự từ A-Z
            # r = raw string (không escape \)
            raise ValueError('Password must contain at least one uppercase letter')
        
        # Check số
        if not re.search(r'\d', v):
            # \d → Bất kỳ chữ số nào (0-9)
            raise ValueError('Password must contain at least one number')
        
        # Check ký tự đặc biệt
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            # [!@#$...] → Bất kỳ ký tự nào trong dấu []
            raise ValueError('Password must contain at least one special character')
        
        return v
    
    """
    VÍ DỤ VALIDATION:
    
    ✓ "MyPass123!" → Pass (có HOA, số, đặc biệt)
    ✓ "Secure@2024" → Pass
    ✗ "password123" → Fail (không có HOA)
    ✗ "Password" → Fail (không có số)
    ✗ "Password123" → Fail (không có ký tự đặc biệt)
    ✗ "Pass1!" → Fail (< 8 ký tự)
    """

"""
CÁCH SỬ DỤNG UserCreate:

from fastapi import FastAPI
from app.schemas import UserCreate

app = FastAPI()

@app.post("/register")
def register(user: UserCreate):
    # FastAPI tự động:
    # 1. Parse JSON body
    # 2. Validate với UserCreate schema
    # 3. Nếu pass → Truyền vào parameter user
    # 4. Nếu fail → Trả về 422 với error details
    
    print(user.email)      # john@company.com
    print(user.password)   # MyPass123!
    print(user.full_name)  # John Doe
    print(user.age)        # 30
    
    # Hash password trước khi lưu DB
    # (sẽ giải thích ở phần sau)
    return {"message": "User created"}

# Request:
POST /register
{
  "email": "john@company.com",
  "full_name": "John Doe",
  "age": 30,
  "password": "MyPass123!"
}

# Response nếu thành công:
200 OK
{
  "message": "User created"
}

# Response nếu validation fail:
422 Unprocessable Entity
{
  "detail": [
    {
      "loc": ["body", "password"],
      "msg": "Password must contain at least one uppercase letter",
      "type": "value_error"
    }
  ]
}
"""


# ============= USER UPDATE SCHEMA =============
class UserUpdate(BaseModel):
    """
    Schema cho việc update user
    
    Khác với UserCreate:
    - TẤT CẢ fields đều Optional
    - Không kế thừa UserBase (vì UserBase có required fields)
    - Chỉ update những fields được provide
    """
    
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=100)
    age: Optional[int] = Field(None, ge=18, le=65)
    is_active: Optional[bool] = None
    
    # Validators giống UserBase nhưng check None trước
    
    @field_validator('email')
    @classmethod
    def validate_company_email(cls, v: Optional[str]) -> Optional[str]:
        if v and not v.endswith('@company.com'):
            # v and ... → Chỉ check khi v không phải None
            raise ValueError('Email must be @company.com')
        return v
    
    @field_validator('full_name')
    @classmethod
    def validate_full_name(cls, v: Optional[str]) -> Optional[str]:
        if v and any(char.isdigit() for char in v):
            raise ValueError('Full name cannot contain numbers')
        return v.strip() if v else v
        # v.strip() if v else v → Ternary operator
        # Nếu v có giá trị → strip()
        # Nếu v là None → giữ nguyên None

"""
CÁCH SỬ DỤNG UserUpdate:

@app.patch("/users/{user_id}")
def update_user(user_id: UUID, user_update: UserUpdate):
    # Chỉ update những fields được provide
    
    update_data = user_update.model_dump(exclude_unset=True)
    # model_dump() → Convert Pydantic model thành dict
    # exclude_unset=True → Chỉ lấy fields được set
    
    # Ví dụ:
    # Request: {"full_name": "John Smith"}
    # update_data = {"full_name": "John Smith"}
    # (không có email, age, is_active)
    
    for field, value in update_data.items():
        setattr(existing_user, field, value)
        # setattr(obj, 'field', value) → obj.field = value
    
    db.commit()
    return existing_user

# Request (chỉ update tên):
PATCH /users/550e8400-...
{
  "full_name": "John Smith"
}

# Request (update nhiều fields):
PATCH /users/550e8400-...
{
  "full_name": "John Smith",
  "age": 35,
  "is_active": false
}
"""


# ============= USER RESPONSE SCHEMA =============
class UserResponse(UserBase):
    """
    Schema cho response trả về client
    
    Kế thừa UserBase + Thêm các fields từ database
    KHÔNG BAO GIỜ trả về password/hashed_password!
    """
    
    id: UUID
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
        # from_attributes = True là gì?
        # - Cho phép tạo Pydantic model từ SQLAlchemy model
        # - Pydantic sẽ đọc attributes từ object thay vì dict
        
        """
        VÍ DỤ:
        
        # SQLAlchemy model
        user = User(
            id=uuid.uuid4(),
            email="john@company.com",
            full_name="John Doe",
            ...
        )
        
        # Convert sang Pydantic model
        user_response = UserResponse.from_orm(user)
        # Hoặc (Pydantic v2):
        user_response = UserResponse.model_validate(user)
        
        # Serialize thành JSON
        return user_response
        # FastAPI tự động convert thành:
        {
          "id": "550e8400-...",
          "email": "john@company.com",
          "full_name": "John Doe",
          "age": 30,
          "is_active": true,
          "is_superuser": false,
          "created_at": "2024-01-01T10:00:00",
          "updated_at": "2024-01-01T10:00:00",
          "deleted_at": null
        }
        """

"""
TẠI SAO KHÔNG TRẢ VỀ PASSWORD?

Sai (BẢO MẬT YẾU):
  class UserResponse(BaseModel):
      password: str  # ← NGUY HIỂM!
  
  Response:
  {
    "email": "john@company.com",
    "password": "MyPass123!"  ← Lộ password!
  }

Đúng:
  class UserResponse(BaseModel):
      # Không có password field
      pass
  
  Response:
  {
    "email": "john@company.com",
    "full_name": "John Doe"
    # Không có password
  }
"""


# ============= AUTH SCHEMAS =============

class Token(BaseModel):
    """
    Schema cho JWT token response
    
    Trả về sau khi login/register thành công
    """
    access_token: str
    # Access token: Token ngắn hạn (30 phút)
    # Dùng để truy cập API
    
    refresh_token: str
    # Refresh token: Token dài hạn (7 ngày)
    # Dùng để lấy access token mới khi hết hạn
    
    token_type: str = "bearer"
    # Token type: Luôn là "bearer"
    # Bearer token = Token được gửi trong Authorization header
    # Authorization: Bearer eyJhbGc...

"""
CÁCH SỬ DỤNG Token:

@app.post("/login", response_model=Token)
def login(credentials: LoginRequest):
    # Verify credentials
    # ...
    
    # Tạo tokens
    access_token = create_access_token({"sub": str(user.id)})
    refresh_token = create_refresh_token({"sub": str(user.id)})
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token
    )

# Response:
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}

# Client sử dụng:
GET /api/v1/users/me
Headers:
  Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
"""


class TokenData(BaseModel):
    """
    Schema cho dữ liệu bên trong JWT token
    
    Sau khi decode token, ta có TokenData
    """
    user_id: Optional[UUID] = None
    email: Optional[str] = None

"""
JWT TOKEN STRUCTURE:

Token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1NTBlODQwMC0uLi4iLCJlbWFpbCI6ImpvaG5AY29tcGFueS5jb20iLCJleHAiOjE3MDk4MjAwMDB9.signature

Decode thành:
{
  "sub": "550e8400-...",      ← user_id
  "email": "john@company.com",
  "exp": 1709820000           ← expiration timestamp
}

TokenData:
  user_id = UUID("550e8400-...")
  email = "john@company.com"
"""


class LoginRequest(BaseModel):
    """Schema cho login request"""
    email: EmailStr
    password: str
    # Không validate password ở đây
    # Vì user có thể nhập sai → Không cần validate format

"""
CÁCH SỬ DỤNG:

@app.post("/login")
def login(credentials: LoginRequest):
    # credentials.email → "john@company.com"
    # credentials.password → "MyPass123!"
    
    # Tìm user trong DB
    user = db.query(User).filter(User.email == credentials.email).first()
    
    # Verify password
    if not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(401, "Invalid credentials")
    
    # Tạo tokens
    # ...
"""


class RegisterRequest(UserCreate):
    """
    Schema cho register request
    
    Giống hệt UserCreate
    Tách ra để rõ ràng về mục đích sử dụng
    """
    pass


class PasswordChange(BaseModel):
    """Schema cho đổi password"""
    old_password: str
    new_password: str = Field(..., min_length=8)
    
    @field_validator('new_password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate giống UserCreate"""
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain uppercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain number')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain special character')
        return v

"""
CÁCH SỬ DỤNG:

@app.put("/users/me/password")
def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user)
):
    # Verify old password
    if not verify_password(password_data.old_password, current_user.hashed_password):
        raise HTTPException(400, "Old password is incorrect")
    
    # Hash new password
    new_hashed = hash_password(password_data.new_password)
    
    # Update
    current_user.hashed_password = new_hashed
    db.commit()
    
    return {"message": "Password changed successfully"}
"""