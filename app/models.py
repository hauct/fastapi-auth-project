from sqlalchemy import Column, String, Integer, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
from app.database import Base

class User(Base):
    """
    User model - Đại diện cho bảng 'users' trong database
    
    SQLAlchemy ORM:
    - ORM = Object-Relational Mapping
    - Biến bảng database thành Python class
    - Biến row thành Python object
    
    Ví dụ:
      Database:
        users table
        ├─ id (UUID)
        ├─ email (VARCHAR)
        └─ full_name (VARCHAR)
      
      Python:
        user = User(email="john@company.com", full_name="John")
        db.add(user)
        db.commit()
        
        → SQLAlchemy tự động tạo SQL:
        INSERT INTO users (id, email, full_name) 
        VALUES ('uuid...', 'john@company.com', 'John')
    """
    
    __tablename__ = "users"
    # Tên bảng trong database
    # SQLAlchemy sẽ tạo/query bảng này
    
    # ============= PRIMARY KEY =============
    id = Column(
        UUID(as_uuid=True),
        # UUID = Universally Unique Identifier
        # Ví dụ: 550e8400-e29b-41d4-a716-446655440000
        # as_uuid=True → Lưu dạng UUID thay vì string
        
        primary_key=True,
        # Primary key = Khóa chính (unique, not null)
        
        default=uuid.uuid4
        # Tự động tạo UUID mới khi insert
        # uuid.uuid4 → Hàm tạo UUID random
    )
    
    """
    TẠI SAO DÙNG UUID THAY VÌ INTEGER?
    
    Integer ID:
      ✓ Đơn giản, dễ đọc (1, 2, 3, ...)
      ✗ Dễ đoán (hacker có thể thử /users/1, /users/2, ...)
      ✗ Khó merge database từ nhiều nguồn
      ✗ Lộ thông tin (user_id=1000 → có 1000 users)
    
    UUID:
      ✓ Không đoán được
      ✓ Unique toàn cầu (có thể merge DB)
      ✓ Không lộ thông tin
      ✗ Dài hơn (128 bit vs 32/64 bit)
    """
    
    # ============= USER INFORMATION =============
    email = Column(
        String(255),
        # VARCHAR(255) trong SQL
        # Giới hạn 255 ký tự
        
        unique=True,
        # Không cho phép 2 users có cùng email
        # Database sẽ tạo UNIQUE constraint
        
        index=True,
        # Tạo index cho column này
        # Index là gì? Giống như mục lục sách
        # Giúp tìm kiếm nhanh hơn
        # SELECT * FROM users WHERE email = '...' → Nhanh!
        
        nullable=False
        # NOT NULL trong SQL
        # Bắt buộc phải có giá trị
    )
    
    full_name = Column(
        String(100),
        nullable=False
    )
    
    age = Column(
        Integer,
        nullable=True
        # Cho phép NULL (không bắt buộc)
    )
    
    # ============= AUTHENTICATION =============
    hashed_password = Column(
        String(255),
        nullable=False
    )
    
    """
    TẠI SAO LƯU HASHED_PASSWORD THAY VÌ PASSWORD?
    
    KHÔNG BAO GIỜ lưu plain password!
    
    Sai:
      password = "MyPass123!"  ← Nếu database bị hack → Mất hết!
    
    Đúng:
      hashed_password = "$2b$12$KIXxxx..."  ← Không thể đảo ngược
      
    Bcrypt hashing:
      Input: "MyPass123!"
      Output: "$2b$12$KIXxxx..." (60 ký tự)
      
      Đặc điểm:
      - Một chiều (không thể decrypt)
      - Cùng password → Khác hash (có salt)
      - Chậm (0.1s) → Chống brute force
    """
    
    # ============= STATUS FLAGS =============
    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )
    # User có đang active không?
    # False = Tạm khóa tài khoản
    
    is_superuser = Column(
        Boolean,
        default=False,
        nullable=False
    )
    # User có phải admin không?
    # True = Có quyền admin
    
    # ============= TIMESTAMPS =============
    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        # Tự động set thời gian hiện tại khi tạo
        # utcnow = UTC time (chuẩn quốc tế)
        
        nullable=False
    )
    
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        # onupdate → Tự động update khi có thay đổi
        # UPDATE users SET ... → updated_at tự động cập nhật
        
        nullable=False
    )
    
    deleted_at = Column(
        DateTime,
        nullable=True
        # NULL = Chưa xóa
        # Có giá trị = Đã xóa (soft delete)
    )
    
    """
    SOFT DELETE:
    
    Hard delete (xóa hẳn):
      DELETE FROM users WHERE id = '...'
      ✗ Mất dữ liệu vĩnh viễn
      ✗ Không thể khôi phục
      ✗ Mất lịch sử
    
    Soft delete (đánh dấu xóa):
      UPDATE users SET deleted_at = NOW() WHERE id = '...'
      ✓ Giữ dữ liệu
      ✓ Có thể khôi phục
      ✓ Giữ lịch sử
      
    Query users chưa xóa:
      SELECT * FROM users WHERE deleted_at IS NULL
    """
    
    def __repr__(self):
        """
        Representation string - Hiển thị khi print(user)
        
        Ví dụ:
          user = User(id=uuid.uuid4(), email="john@company.com")
          print(user)
          # Output: <User(id=550e8400-..., email=john@company.com)>
        """
        return f"<User(id={self.id}, email={self.email})>"