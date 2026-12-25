# TeamBoard

TeamBoard is a B2B knowledge-base API. Each registered user receives a company profile and an API key. Authenticated companies search a shared knowledge base, and every valid search is written to a query log. Company admins can read platform-wide usage statistics.

## Technology stack

- Python and Django
- Django REST Framework
- SimpleJWT for access tokens
- PostgreSQL 16 in Docker for the shared database
- SQLite only when `DB_HOST` is not set, so local checks can run before Docker is started
- python-dotenv for environment variables

## Architecture

Registration creates a Django user. A `post_save` signal creates the related `Company`, generates an API key with `secrets.token_urlsafe(32)`, and assigns the client role. Views never generate API keys and never trust a company id from the request body.

The company attached to `request.user` is the only tenant context. Knowledge-base search runs inside `transaction.atomic()` together with the `QueryLog` insert, including searches that match nothing. Admin statistics read `QueryLog` across every company. The admin check uses `Company.role`, not Django's `is_staff` or `is_superuser` flags.

## Folder structure

```text
TeamBoard/
├── manage.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── config/
│   ├── settings.py
│   └── urls.py
├── api/
│   ├── models.py
│   ├── signals.py
│   ├── serializers.py
│   ├── permissions.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   └── management/commands/seed_kb.py
└── postman/
    └── TeamBoard.postman_collection.json
```

## Prerequisites

- Python 3.12 or newer
- pip
- Docker Desktop, when you want the PostgreSQL service

## Virtual environment

From the `TeamBoard` directory:

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
source venv/bin/activate
```

## Install dependencies

```bash
pip install -r requirements.txt
```

## PostgreSQL with Docker

Copy the example environment file and replace the placeholder secret and database password:

```bash
copy .env.example .env
```

On macOS or Linux, use `cp .env.example .env`.

Start PostgreSQL:

```bash
docker compose up -d db
```

`docker-compose.yml` reads `DB_NAME`, `DB_USER`, and `DB_PASSWORD` from `.env`. It publishes PostgreSQL on port `5432`. The optional `web` service overrides `DB_HOST` to the Compose service name `db`.

To run Django on the host against that database, keep these values in `.env`:

```text
DB_HOST=localhost
DB_PORT=5432
```

Do not commit `.env`. It is listed in `.gitignore`.

If `DB_HOST` is absent, Django uses a local SQLite file instead. Use that only for a quick local check. The intended database is PostgreSQL.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `True` or `False` |
| `ALLOWED_HOSTS` | Comma-separated host names |
| `DB_NAME` | PostgreSQL database name |
| `DB_USER` | PostgreSQL user |
| `DB_PASSWORD` | PostgreSQL password |
| `DB_HOST` | `localhost` on the host, or `db` inside Compose |
| `DB_PORT` | PostgreSQL port, usually `5432` |

`.env.example` contains placeholders only. Put real values in `.env`.

## Migrations

```bash
python manage.py migrate
```

## Seed the knowledge base

```bash
python manage.py seed_kb
```

The command inserts 17 technical questions across API, database, cloud, framework, and general. Running it again reports those rows as existing and does not insert duplicates.

## Development server

```bash
python manage.py runserver
```

Or start the API and PostgreSQL together:

```bash
docker compose up --build
```

The API listens on `http://127.0.0.1:8000`.

## API endpoints

| Method | Path | Auth |
| --- | --- | --- |
| POST | `/api/auth/register/` | Public |
| POST | `/api/auth/login/` | Public |
| POST | `/api/kb/query/` | Bearer access token |
| GET | `/api/admin/usage-summary/` | Bearer token for a company admin |

### Register

```http
POST /api/auth/register/
Content-Type: application/json

{
  "username": "acme",
  "password": "Testpass123",
  "email": "acme@example.com",
  "company_name": "Acme Analytics"
}
```

`201 Created`:

```json
{
  "username": "acme",
  "company_name": "Acme Analytics",
  "api_key": "<generated-api-key>",
  "access": "<jwt-access-token>"
}
```

Duplicate username or missing fields return `400`.

### Login

```http
POST /api/auth/login/
Content-Type: application/json

{
  "username": "acme",
  "password": "Testpass123"
}
```

`200 OK`:

```json
{
  "access": "<jwt-access-token>",
  "company_name": "Acme Analytics",
  "api_key": "<generated-api-key>"
}
```

A wrong password returns `401`. An unknown username returns `400` because the login serializer rejects it before authentication.

### Knowledge-base query

Send the access token from register or login. The company is taken from that user. A company id in the body is ignored.

```http
POST /api/kb/query/
Authorization: Bearer <jwt-access-token>
Content-Type: application/json

{
  "search": "how to use select_related"
}
```

`200 OK`:

```json
{
  "search": "how to use select_related",
  "count": 2,
  "results": [
    {
      "id": 1,
      "question": "How to use select_related in the Django ORM?",
      "answer": "select_related performs a SQL JOIN...",
      "category": "database"
    }
  ]
}
```

A search that matches nothing still returns `200` and still writes a `QueryLog`:

```json
{
  "search": "unknown keyword",
  "count": 0,
  "results": []
}
```

Missing or blank `search` returns `400`. A missing or invalid token returns `401`.

Search uses a case-insensitive `icontains` match on both `question` and `answer`. The search, the result count, and the log insert run in one database transaction.

### Admin usage summary

```http
GET /api/admin/usage-summary/
Authorization: Bearer <admin-jwt-access-token>
```

```json
{
  "total_queries": 284,
  "active_companies": 7,
  "top_search_terms": [
    {
      "search_term": "select_related",
      "count": 42
    },
    {
      "search_term": "transaction atomic",
      "count": 31
    }
  ]
}
```

`top_search_terms` is an empty list when no queries have been logged. The stored column is `QueryLog.search_query`; the response key is `search_term`.

A client token returns `403`. A missing token returns `401`.

## Authentication

1. Register or log in.
2. Copy the `access` value.
3. Send `Authorization: Bearer <access>` on protected routes.

Access tokens last 12 hours. Registration always creates a client company. To call the usage summary, promote one company in the Django shell:

```bash
python manage.py shell
```

```python
from api.models import Company
Company.objects.filter(user__username="admin-user").update(role="admin")
```

Log in as that user and use the returned access token. The API does not accept a company id or an API key as the caller identity.

## Postman

1. Start the server and run `python manage.py seed_kb`.
2. Import `postman/TeamBoard.postman_collection.json`.
3. Confirm the collection variables `base_url`, `access_token`, and `admin_token`. `base_url` defaults to `http://127.0.0.1:8000`.
4. Run requests 1 through 10 in order. Successful registration and login store `access_token`.
5. Create a second user, set that company role to `admin`, log in, and paste the access token into `admin_token`.
6. Run request 11.

The collection covers:

1. Successful registration
2. Duplicate username registration
3. Missing registration fields
4. Successful login
5. Invalid login credentials
6. Knowledge-base query with a valid JWT
7. Knowledge-base query without a JWT
8. Knowledge-base query with a blank search
9. Knowledge-base query with no matching results
10. Usage summary with a client token
11. Usage summary with an admin token

## Tests

```bash
python manage.py check
python manage.py test
```

## GitHub

From the `TeamBoard` directory, after `git init` if this folder is not already a repository:

```bash
git status
git add .
git commit -m "Add TeamBoard knowledge-base query, admin usage, and seed data"
git branch -M main
git remote add origin <your-repository-url>
git push -u origin main
```

Confirm `.env` is untracked before you commit. Commit `.env.example` only. Do not commit `SECRET_KEY`, database passwords, API keys, or access tokens.
