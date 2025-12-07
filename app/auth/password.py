from passlib.context import CryptContext

# ============= TẠO PASSWORD CONTEXT =============
pwd_context = CryptContext(
    schemes=["argon2"],
    # schemes = Danh sách thuật toán hash
    # bcrypt = Thuật toán hash mạnh, chậm (tốt cho password)
    
    deprecated="auto"
    # deprecated="auto" → Tự động đánh dấu thuật toán cũ là deprecated
    # Nếu sau này có thuật toán mới hơn, passlib sẽ tự động migrate
)

"""
TẠI SAO CHỌN BCRYPT?

So sánh các thuật toán:

MD5 (KHÔNG AN TOÀN):
  - Rất nhanh (1 triệu hash/giây)
  - Dễ bị brute force
  - Đã bị crack
  ✗ KHÔNG BAO GIỜ dùng cho password

SHA256 (KHÔNG AN TOÀN CHO PASSWORD):
  - Nhanh (100 nghìn hash/giây)
  - Thiết kế cho checksum, không phải password
  - Dễ bị brute force
  ✗ Không dùng cho password

BCRYPT (AN TOÀN):
  - Chậm (10-100 hash/giây) ← Đây là ưu điểm!
  - Có salt tự động
  - Có cost factor (điều chỉnh độ chậm)
  ✓ Tốt cho password

ARGON2 (AN TOÀN HƠN):
  - Mới nhất, an toàn nhất
  - Chống GPU/ASIC attack
  ✓ Tốt nhất cho password (nhưng phức tạp hơn)
"""


# ============= HASH PASSWORD =============
def hash_password(password: str) -> str:
    """
    Hash password với bcrypt
    
    Args:
        password: Plain text password từ user
        
    Returns:
        Hashed password (60 ký tự)
        
    Example:
        >>> hash_password("MyPass123!")
        '$2b$12$KIXxxx...'  # 60 ký tự
    """
    return pwd_context.hash(password)

"""
CÁCH HOẠT ĐỘNG CỦA BCRYPT:

Input: "MyPass123!"

Bước 1: Tạo salt (random string)
  salt = "$2b$12$KIXxxx..."
  
  $2b$ → Bcrypt version 2b
  $12$ → Cost factor (2^12 = 4096 rounds)
  KIXxxx... → Random salt (16 bytes)

Bước 2: Hash password với salt
  hash = bcrypt(password + salt, rounds=4096)
  
  Chạy 4096 lần hashing
  → Mất ~0.1 giây (chậm = tốt!)

Bước 3: Kết hợp salt + hash
  result = salt + hash
  
Output: "$2b$12$KIXxxx...YYYzzz..."
         ↑    ↑   ↑      ↑
         ver  cost salt  hash

Đặc điểm:
- Cùng password → Khác hash (vì salt khác)
  "MyPass123!" → "$2b$12$AAA..."
  "MyPass123!" → "$2b$12$BBB..."  ← Khác!
  
- Không thể đảo ngược
  "$2b$12$AAA..." → ??? (không biết password gốc)
  
- Chậm → Chống brute force
  Thử 1 triệu passwords → Mất 27 giờ!
"""


# ============= VERIFY PASSWORD =============
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify password với hash
    
    Args:
        plain_password: Password user nhập vào
        hashed_password: Hash từ database
        
    Returns:
        True nếu password đúng, False nếu sai
        
    Example:
        >>> hashed = hash_password("MyPass123!")
        >>> verify_password("MyPass123!", hashed)
        True
        >>> verify_password("WrongPass", hashed)
        False
    """
    return pwd_context.verify(plain_password, hashed_password)

"""
CÁCH HOẠT ĐỘNG CỦA VERIFY:

Input:
  plain_password = "MyPass123!"
  hashed_password = "$2b$12$KIXxxx...YYYzzz..."

Bước 1: Tách salt từ hash
  salt = "$2b$12$KIXxxx..."
  stored_hash = "YYYzzz..."

Bước 2: Hash plain_password với CÙNG salt
  new_hash = bcrypt("MyPass123!" + salt, rounds=4096)

Bước 3: So sánh
  if new_hash == stored_hash:
      return True  # Password đúng
  else:
      return False  # Password sai

VÍ DỤ:

# Đăng ký
password = "MyPass123!"
hashed = hash_password(password)
# hashed = "$2b$12$KIXxxx...YYYzzz..."
# Lưu vào database

# Đăng nhập
input_password = "MyPass123!"
is_valid = verify_password(input_password, hashed)
# is_valid = True

input_password = "WrongPass"
is_valid = verify_password(input_password, hashed)
# is_valid = False
"""