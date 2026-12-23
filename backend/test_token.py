from backend.security import generate_token

token, token_hash, expires_at = generate_token()

print("Token:", token)
print("Token hash:", token_hash)
print("Expires at:", expires_at)