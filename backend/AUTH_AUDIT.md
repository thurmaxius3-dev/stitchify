# Auth Attack Evidence

- DB path: instance/dev.db
- Password storage: `password_hash` (scrypt/one-way hash, no plaintext password column)
- Correct login (`POST /auth/login`): 200 OK, issues HS256 JWT
- Wrong password (`POST /auth/login`): 401 UNAUTHORIZED (`invalid_credentials`: "Invalid email or password.")
