# CollabDocs API

CollabDocs is a Django REST Framework API for shared workspaces, document versioning, comments and tags. It uses PostgreSQL for storage.

## Prerequisites

Install Python 3.11 or newer and PostgreSQL 14 or newer. Create a PostgreSQL database and user for this project. Do not commit a real `.env` file or any database credentials.

## Local setup

```powershell
# From the repository root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with a strong `DJANGO_SECRET_KEY` and your local PostgreSQL database name, user, password, host, and port. The Django settings read these values from the environment; credentials are not stored in source files.

## Database and server

```powershell
python manage.py makemigrations core
python manage.py migrate
python manage.py check
python manage.py test
python manage.py runserver
```

The API is served under `http://127.0.0.1:8000/api/`. The local admin is at `http://127.0.0.1:8000/admin/`. Use the Postman collection in the repository root and Basic Auth with a local user while testing protected endpoints.

Run **Create user** first. It stores `user_id` for later requests and the collection uses the configured `email`/`password` for Basic Auth. To test member invitation, create a second user with a distinct email and phone, then set `member_user_id` to that user's UUID. Create a tag before running **Add tags to document** and set `tag_id` to the returned UUID.

## Project links

- [API routes and submission checklist](ASSIGNMENT.md)
- [Team responsibilities and demo plan](TEAM_PLAN.md)
