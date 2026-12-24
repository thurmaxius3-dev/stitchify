# Pattern CRUD, Ownership, Admin Auth & Pagination Verification

All requests verified locally against `http://127.0.0.1:5000` with Windows PowerShell (`curl.exe`). Tokens are redacted.

## 1. Happy-Path CRUD (User A, `user_id: 5`)

### Create (`POST /patterns/`)
```powershell
curl.exe -i -s -X POST "[http://127.0.0.1:5000/patterns/](http://127.0.0.1:5000/patterns/)" -H "Content-Type: application/json" -H "Authorization: Bearer <USER1_TOKEN>" --data-binary "@pattern-create.json"
# 1. Ensure the docs directory exists
New-Item -ItemType Directory -Force -Path docs | Out-Null

# 2. Save the redacted curl verification walkthrough
@'
# Pattern CRUD, Ownership, Admin Auth & Pagination Verification

All requests verified locally against `http://127.0.0.1:5000` with Windows PowerShell (`curl.exe`). Tokens are redacted.

## 1. Happy-Path CRUD (User A, `user_id: 5`)

### Create (`POST /patterns/`)
```powershell
curl.exe -i -s -X POST "[http://127.0.0.1:5000/patterns/](http://127.0.0.1:5000/patterns/)" -H "Content-Type: application/json" -H "Authorization: Bearer <USER1_TOKEN>" --data-binary "@pattern-create.json"
```
**Status:** `HTTP/1.1 201 CREATED`
```json
{
  "completed_stitches": 0,
  "created_at": "2026-12-22T22:13:39.371191",
  "height": 10,
  "id": 30,
  "status": "in_progress",
  "title": "First CRUD pattern",
  "total_stitches": 120,
  "user_id": 5,
  "width": 12
}
```

### Read (`GET /patterns/30`)
```powershell
curl.exe -i -X GET "[http://127.0.0.1:5000/patterns/30](http://127.0.0.1:5000/patterns/30)" -H "Authorization: Bearer <USER1_TOKEN>"
```
**Status:** `HTTP/1.1 200 OK`
```json
{
  "completed_stitches": 0,
  "created_at": "2026-12-22T22:13:39.371191",
  "height": 10,
  "id": 30,
  "status": "in_progress",
  "title": "First CRUD pattern",
  "total_stitches": 120,
  "user_id": 5,
  "width": 12
}
```

### Update (`PATCH /patterns/30`)
```powershell
curl.exe -i -X PATCH "[http://127.0.0.1:5000/patterns/30](http://127.0.0.1:5000/patterns/30)" -H "Content-Type: application/json" -H "Authorization: Bearer <USER1_TOKEN>" --data-binary "@pattern-update.json"
```
**Status:** `HTTP/1.1 200 OK`
```json
{
  "completed_stitches": 20,
  "created_at": "2026-12-22T22:13:39.371191",
  "height": 10,
  "id": 30,
  "status": "in_progress",
  "title": "First CRUD pattern - updated",
  "total_stitches": 120,
  "user_id": 5,
  "width": 12
}
```

### Read After Update (`GET /patterns/30`)
**Status:** `HTTP/1.1 200 OK` — Confirmed `title` and `completed_stitches: 20` persisted.

### Delete (`DELETE /patterns/30`)
```powershell
curl.exe -i -X DELETE "[http://127.0.0.1:5000/patterns/30](http://127.0.0.1:5000/patterns/30)" -H "Authorization: Bearer <USER1_TOKEN>"
```
**Status:** `HTTP/1.1 204 NO CONTENT` (empty body)

### Read After Delete (`GET /patterns/30`)
```powershell
curl.exe -i -X GET "[http://127.0.0.1:5000/patterns/30](http://127.0.0.1:5000/patterns/30)" -H "Authorization: Bearer <USER1_TOKEN>"
```
**Status:** `HTTP/1.1 404 NOT FOUND`
```json
{
  "code": "not_found",
  "message": "Pattern not found."
}
```

## 2. Ownership & Authorization (Non-Enumerating Policy)

Created Pattern `id: 30` (`"Ownership test pattern"`, `user_id: 5`) as User A, then attempted access as User B (`userb@example.com`):

- `GET /patterns/30` (`Bearer <USER2_TOKEN>`) → `HTTP/1.1 404 NOT FOUND` (`{"code": "not_found", "message": "Pattern not found."}`)
- `PATCH /patterns/30` (`Bearer <USER2_TOKEN>`) → `HTTP/1.1 404 NOT FOUND` (`{"code": "not_found", "message": "Pattern not found."}`)
- `DELETE /patterns/30` (`Bearer <USER2_TOKEN>`) → `HTTP/1.1 404 NOT FOUND` (`{"code": "not_found", "message": "Pattern not found."}`)

## 3. Unauthenticated & Expired Token Checks

- `GET /patterns/30` (no header) → `HTTP/1.1 401 UNAUTHORIZED` (`{"code": "missing_token", "message": "Authorization header with Bearer token is required."}`)
- `PATCH /patterns/30` (no header) → `HTTP/1.1 401 UNAUTHORIZED` (`{"code": "missing_token", "message": "Authorization header with Bearer token is required."}`)
- `DELETE /patterns/30` (no header) → `HTTP/1.1 401 UNAUTHORIZED` (`{"code": "missing_token", "message": "Authorization header with Bearer token is required."}`)
- `GET /patterns/999999` (expired token) → `HTTP/1.1 401 UNAUTHORIZED` (`{"code": "token_expired", "message": "Token has expired."}`)

## 4. Nonexistent Resource (Authenticated)

- `GET /patterns/999999` (`Bearer <USER1_TOKEN>`) → `HTTP/1.1 404 NOT FOUND` (`{"code": "not_found", "message": "Pattern not found."}`)

## 5. Admin-Only Route (`GET /auth/admin/users`)

- Non-admin (`usera@example.com`, `role: "user"`) → `HTTP/1.1 403 FORBIDDEN` (`{"code": "forbidden", "message": "You do not have permission to access this resource."}`)
- Admin (`admin@example.com`, `role: "admin"`) → `HTTP/1.1 200 OK` (returned array of 6 users)

## 6. Paginated List (`GET /patterns/?page=1&per_page=5`)

**Status:** `HTTP/1.1 200 OK`
- Bounded `items` array returned **5** records (`id: 30` down to `26`), all scoped to `user_id: 5`.
- Pagination metadata: `page: 1`, `per_page: 5`, `pages: 6`, `total: 26`.
