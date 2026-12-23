
from backend.security import hash_password, verify_password

password = "Sai@12345"

stored_hash = hash_password(password)

print("Stored hash:", stored_hash)

print("Correct password:",
      verify_password("Sai@12345", stored_hash))

print("Wrong password:",
      verify_password("Wrong123", stored_hash))
