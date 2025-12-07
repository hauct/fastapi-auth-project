from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

# ============= TẠO DATABASE ENGINE =============
engine = create_engine(
    settings.database_url,
    # URL kết nối database từ config
    
    echo=settings.debug,
    # echo=True → In tất cả SQL queries ra console (hữu ích khi debug)
    # echo=False → Không in (dùng trong production)
    
    pool_pre_ping=True,
    # Kiểm tra connection trước khi dùng
    # Nếu connection bị đứt → Tự động tạo connection mới
    
    pool_size=10,
    # Số lượng connection giữ sẵn trong pool
    # Pool là gì? Tập hợp các connection sẵn sàng để dùng
    # Tại sao cần pool? Tạo connection mới rất chậm (100-200ms)
    
    max_overflow=20
    # Số connection tối đa có thể tạo thêm khi pool đầy
    # Tổng connection tối đa = pool_size + max_overflow = 30
)

"""
GIẢI THÍCH CONNECTION POOL:

Không có pool:
  Request 1 → Tạo connection → Query → Đóng connection (chậm!)
  Request 2 → Tạo connection → Query → Đóng connection (chậm!)
  Request 3 → Tạo connection → Query → Đóng connection (chậm!)

Có pool:
  Khởi tạo: Tạo sẵn 10 connections
  Request 1 → Lấy connection từ pool → Query → Trả lại pool (nhanh!)
  Request 2 → Lấy connection từ pool → Query → Trả lại pool (nhanh!)
  Request 3 → Lấy connection từ pool → Query → Trả lại pool (nhanh!)
"""

# ============= TẠO SESSION FACTORY =============
SessionLocal = sessionmaker(
    autocommit=False,
    # autocommit=False → Phải gọi db.commit() thủ công
    # Tại sao? Để kiểm soát transaction (rollback nếu có lỗi)
    
    autoflush=False,
    # autoflush=False → Không tự động flush changes vào DB
    # Flush là gì? Gửi các thay đổi (INSERT/UPDATE) vào DB nhưng chưa commit
    
    bind=engine
    # Gắn session với engine đã tạo ở trên
)

"""
GIẢI THÍCH SESSION:

Session là gì?
- Là "cửa hàng" để tương tác với database
- Mỗi request nên có 1 session riêng
- Session quản lý transaction (begin, commit, rollback)

Ví dụ:
  db = SessionLocal()  # Mở session
  user = db.query(User).first()  # Query
  db.commit()  # Lưu thay đổi
  db.close()  # Đóng session
"""

# ============= BASE CLASS CHO MODELS =============
Base = declarative_base()

"""
Base là gì?
- Là class cha cho tất cả các models
- Khi tạo model, kế thừa từ Base
- Base chứa metadata về tables, columns, relationships

Ví dụ:
  class User(Base):
      __tablename__ = "users"
      id = Column(Integer, primary_key=True)
      ...
"""

# ============= DEPENDENCY INJECTION =============
def get_db():
    """
    Dependency để lấy database session
    
    Cách hoạt động:
    1. Tạo session mới
    2. Yield session (trả về cho endpoint)
    3. Endpoint dùng session để query
    4. Sau khi endpoint xong → Finally block chạy
    5. Đóng session
    
    Tại sao dùng yield thay vì return?
    - yield cho phép chạy code sau khi endpoint xong (cleanup)
    - return sẽ kết thúc function ngay lập tức
    """
    db = SessionLocal()  # Tạo session
    try:
        yield db  # Trả session cho endpoint
    finally:
        db.close()  # Đảm bảo luôn đóng session (dù có lỗi hay không)

"""
CÁCH SỬ DỤNG TRONG ENDPOINT:

from fastapi import Depends
from sqlalchemy.orm import Session
from app.database import get_db

@app.get("/users")
def get_users(db: Session = Depends(get_db)):
    # db là session được inject tự động
    users = db.query(User).all()
    return users
    # Sau khi return, get_db() tự động đóng session

FLOW:
1. FastAPI thấy Depends(get_db)
2. Gọi get_db() → Tạo session
3. Truyền session vào parameter db
4. Endpoint chạy xong
5. get_db() đóng session (finally block)
"""