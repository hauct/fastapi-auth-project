# Test trong Python shell
from app.auth.password import hash_password, verify_password

# Hash password
hashed = hash_password("MyPassword123")
print(hashed)
# $2b$12$...

# Verify đúng
print(verify_password("MyPassword123", hashed))  # True

# Verify sai
print(verify_password("WrongPassword", hashed))  # False