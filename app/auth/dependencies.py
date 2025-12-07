from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models import User
from app.auth.jwt import verify_token
from app.schemas import TokenData

# ============= HTTP BEARER SCHEME =============
security = HTTPBearer()

"""
HTTPBearer là gì?

- FastAPI security scheme cho Bearer token
- Tự động extract token từ Authorization header
- Format: Authorization: Bearer <token>

Cách hoạt động:
  Request:
    GET /api/v1/users/me
    Headers:
      Authorization: Bearer eyJhbGc...
  
  HTTPBearer tự động:
    1. Lấy Authorization header
    2. Check format "Bearer <token>"
    3. Tách token ra
    4. Trả về HTTPAuthorizationCredentials object
       - credentials.scheme = "Bearer"
       - credentials.credentials = "eyJhbGc..."

Nếu không có header hoặc sai format:
  → Tự động raise 403 Forbidden
"""


# ============= GET TOKEN FROM HEADER =============
def get_token_from_header(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    """
    Dependency để lấy token từ Authorization header
    
    Args:
        credentials: HTTPAuthorizationCredentials từ HTTPBearer
        
    Returns:
        Token string
        
    Raises:
        HTTPException 403: Nếu không có token hoặc sai format
        
    Flow:
        Request → HTTPBearer → get_token_from_header → Token
    """
    
    """
    GIẢI THÍCH DEPENDS:
    
    Depends(security) là gì?
      - Báo cho FastAPI: "Gọi security() trước"
      - security() là HTTPBearer instance
      - HTTPBearer.__call__() được gọi
      - Trả về HTTPAuthorizationCredentials
      - Truyền vào parameter credentials
    
    Ví dụ:
      @app.get("/protected")
      def protected_route(token: str = Depends(get_token_from_header)):
          # FastAPI tự động:
          # 1. Gọi security() → Lấy credentials
          # 2. Gọi get_token_from_header(credentials)
          # 3. Truyền token vào parameter
          print(token)  # eyJhbGc...
    """
    
    return credentials.credentials
    # credentials.credentials = Token string
    # Ví dụ: "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

"""
TẠI SAO TÁCH RA FUNCTION RIÊNG?

Có thể viết trực tiếp:
  def get_current_user(
      credentials: HTTPAuthorizationCredentials = Depends(security),
      db: Session = Depends(get_db)
  ):
      token = credentials.credentials
      # ...

Nhưng tách ra tốt hơn:
  ✓ Dễ test (mock get_token_from_header)
  ✓ Dễ đọc (mỗi function 1 nhiệm vụ)
  ✓ Có thể reuse cho các auth schemes khác
"""


# ============= GET CURRENT USER =============
async def get_current_user(
    token: str = Depends(get_token_from_header),
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency để lấy current user từ JWT token
    
    Đây là dependency QUAN TRỌNG NHẤT!
    Dùng trong hầu hết các protected endpoints
    
    Args:
        token: JWT token từ get_token_from_header
        db: Database session từ get_db
        
    Returns:
        User object nếu authentication thành công
        
    Raises:
        HTTPException 401: Token invalid hoặc expired
        HTTPException 404: User không tồn tại
        HTTPException 403: User không active
        HTTPException 410: User đã bị xóa
        
    Example:
        @app.get("/users/me")
        async def read_users_me(
            current_user: User = Depends(get_current_user)
        ):
            return current_user
    """
    
    """
    TẠI SAO DÙNG ASYNC?
    
    async def vs def:
      - async def: Có thể await các async operations
      - def: Chỉ dùng sync operations
    
    Trong function này:
      - db.query() là sync (SQLAlchemy sync)
      - Không có await nào
      - Nhưng dùng async để consistent với FastAPI
      - FastAPI có thể optimize async functions
    
    Nếu dùng async database driver (asyncpg, aiomysql):
      user = await db.execute(query)
      ← Cần async def
    """
    
    # 1. Verify token
    token_data: Optional[TokenData] = verify_token(token)
    
    if token_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            # 401 = Unauthorized (chưa authenticate)
            
            detail="Could not validate credentials",
            # Message trả về client
            
            headers={"WWW-Authenticate": "Bearer"}
            # Header báo client cần gửi Bearer token
        )
    
    """
    HTTP STATUS CODES:
    
    401 Unauthorized:
      - Chưa authenticate (chưa đăng nhập)
      - Token invalid/expired
      - Không có token
      
      Ví dụ:
        - Token hết hạn
        - Token bị giả mạo
        - Không gửi token
    
    403 Forbidden:
      - Đã authenticate nhưng không có quyền
      - User bị khóa
      
      Ví dụ:
        - User bị ban
        - Không có permission
        - Role không đủ
    
    404 Not Found:
      - Resource không tồn tại
      
      Ví dụ:
        - User ID không tồn tại
        - Endpoint không tồn tại
    
    410 Gone:
      - Resource đã bị xóa
      
      Ví dụ:
        - User đã bị soft delete
        - Post đã bị xóa
    """
    
    # 2. Query user từ database
    user: Optional[User] = db.query(User).filter(
        User.id == token_data.user_id
    ).first()
    
    """
    GIẢI THÍCH QUERY:
    
    db.query(User):
      - Tạo query builder cho User model
      - Chưa execute query
    
    .filter(User.id == token_data.user_id):
      - Thêm WHERE clause
      - SQL: WHERE users.id = 'token_data.user_id'
      - User.id == ... → SQLAlchemy tạo comparison
    
    .first():
      - Execute query
      - Lấy row đầu tiên
      - Trả về User object hoặc None
      
    SQL tương đương:
      SELECT * FROM users 
      WHERE id = '550e8400-...' 
      LIMIT 1;
    """
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    """
    TẠI SAO USER CÓ THỂ KHÔNG TỒN TẠI?
    
    Trường hợp:
      1. User bị xóa khỏi database (hard delete)
         - Token còn hạn nhưng user đã mất
      
      2. Token từ database khác
         - Migrate database
         - User IDs không match
      
      3. Token bị giả mạo (nhưng signature đúng)
         - Hacker có secret key cũ
         - Tạo token với user_id không tồn tại
    """
    
    # 3. Check user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    """
    is_active = False có thể do:
      - Admin tạm khóa tài khoản
      - User vi phạm policy
      - User tự deactivate
      - Chờ verify email
    """
    
    # 4. Check user not deleted (soft delete)
    if user.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="User account has been deleted"
        )
    
    """
    410 Gone vs 404 Not Found:
    
    404 Not Found:
      - Resource chưa bao giờ tồn tại
      - Hoặc không biết có tồn tại không
      
    410 Gone:
      - Resource ĐÃ TỪNG tồn tại
      - Nhưng giờ đã bị xóa
      - Client nên stop retry
      
    Ví dụ:
      GET /users/invalid-id → 404 (không tồn tại)
      GET /users/deleted-user-id → 410 (đã xóa)
    """
    
    # 5. Return user
    return user
    # User object được truyền vào endpoint
    # Endpoint có thể dùng user.id, user.email, etc.

"""
FLOW HOÀN CHỈNH:

Request:
  GET /api/v1/users/me
  Headers:
    Authorization: Bearer eyJhbGc...

FastAPI:
  1. Gọi security() (HTTPBearer)
     → Lấy credentials từ header
  
  2. Gọi get_token_from_header(credentials)
     → Trả về token string
  
  3. Gọi get_db()
     → Tạo database session
  
  4. Gọi get_current_user(token, db)
     → Verify token
     → Query user
     → Check active/deleted
     → Trả về User object
  
  5. Gọi endpoint với current_user
     → Endpoint xử lý logic
     → Trả response

Response:
  200 OK
  {
    "id": "550e8400-...",
    "email": "john@company.com",
    ...
  }

Nếu có lỗi:
  401/403/404/410
  {
    "detail": "Error message"
  }
"""


# ============= GET CURRENT ACTIVE USER (Alias) =============
async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Alias cho get_current_user
    
    Tên rõ ràng hơn: "current active user"
    Nhưng logic giống hệt get_current_user
    
    Có thể thêm logic khác nếu cần:
      - Check email verified
      - Check phone verified
      - Check 2FA enabled
    """
    return current_user

"""
TẠI SAO CẦN ALIAS?

Semantic clarity:
  get_current_user:
    - Tên generic
    - Có thể hiểu nhầm: Lấy user bất kỳ?
  
  get_current_active_user:
    - Tên rõ ràng: User đang active
    - Dễ hiểu hơn khi đọc code

Extensibility:
  Sau này có thể thêm:
    - get_current_verified_user
    - get_current_premium_user
    - get_current_admin_user
"""


# ============= GET CURRENT SUPERUSER =============
async def get_current_superuser(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency để check user là superuser (admin)
    
    Dùng cho các endpoints chỉ admin mới truy cập được
    
    Args:
        current_user: User từ get_current_user
        
    Returns:
        User nếu là superuser
        
    Raises:
        HTTPException 403: Nếu không phải superuser
        
    Example:
        @app.delete("/users/{user_id}")
        async def delete_user(
            user_id: UUID,
            admin: User = Depends(get_current_superuser)
        ):
            # Chỉ admin mới gọi được endpoint này
            # ...
    """
    
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions. Superuser access required."
        )
    
    return current_user

"""
ROLE-BASED ACCESS CONTROL (RBAC):

Cấu trúc phân quyền:

1. Basic user:
   - is_active = True
   - is_superuser = False
   - Quyền: Đọc/sửa profile của mình

2. Superuser (Admin):
   - is_active = True
   - is_superuser = True
   - Quyền: Tất cả (CRUD users, settings, etc.)

Mở rộng (nếu cần):

3. Moderator:
   - is_moderator = True
   - Quyền: Xóa posts, ban users

4. Premium user:
   - is_premium = True
   - Quyền: Truy cập premium features

Tạo dependencies tương ứng:
  get_current_moderator
  get_current_premium_user
"""


# ============= OPTIONAL AUTHENTICATION =============
async def get_current_user_optional(
    token: Optional[str] = Depends(get_token_from_header),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Dependency cho optional authentication
    
    Trả về User nếu có token hợp lệ
    Trả về None nếu không có token (không raise error)
    
    Dùng cho endpoints có thể truy cập cả khi:
      - Đã login (có thêm features)
      - Chưa login (features cơ bản)
    
    Args:
        token: JWT token (optional)
        db: Database session
        
    Returns:
        User nếu có token hợp lệ
        None nếu không có token hoặc token invalid
        
    Example:
        @app.get("/posts")
        async def list_posts(
            current_user: Optional[User] = Depends(get_current_user_optional)
        ):
            if current_user:
                # User đã login → Show personalized posts
                posts = get_personalized_posts(current_user)
            else:
                # User chưa login → Show public posts
                posts = get_public_posts()
            
            return posts
    """
    
    if token is None:
        return None
        # Không có token → Trả về None (không raise error)
    
    try:
        # Verify token
        token_data = verify_token(token)
        
        if token_data is None:
            return None
        
        # Query user
        user = db.query(User).filter(
            User.id == token_data.user_id
        ).first()
        
        if user is None:
            return None
        
        # Check active và deleted
        if not user.is_active or user.deleted_at is not None:
            return None
        
        return user
        
    except Exception:
        # Bất kỳ lỗi nào → Trả về None
        return None

"""
USE CASES CHO OPTIONAL AUTH:

1. Public + Private content:
   @app.get("/posts/{post_id}")
   def get_post(
       post_id: UUID,
       current_user: Optional[User] = Depends(get_current_user_optional)
   ):
       post = db.query(Post).filter(Post.id == post_id).first()
       
       if post.is_private and current_user != post.author:
           raise HTTPException(403, "Private post")
       
       return post

2. Personalization:
   @app.get("/feed")
   def get_feed(
       current_user: Optional[User] = Depends(get_current_user_optional)
   ):
       if current_user:
           # Personalized feed based on user preferences
           return get_personalized_feed(current_user)
       else:
           # Generic trending feed
           return get_trending_feed()

3. Rate limiting:
   @app.get("/api/search")
   def search(
       q: str,
       current_user: Optional[User] = Depends(get_current_user_optional)
   ):
       if current_user:
           # Authenticated: 1000 requests/hour
           rate_limit = 1000
       else:
           # Anonymous: 100 requests/hour
           rate_limit = 100
       
       check_rate_limit(current_user, rate_limit)
       return search_results(q)
"""