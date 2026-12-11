# CollabDocs API

CollabDocs is a Django REST Framework API for shared workspaces, document versioning, comments and tags. It uses PostgreSQL for storage.

## Team setup

| Developer | Branch | Work |
| --- | --- | --- |
| Manish | `feat/documents` | Documents, versions, tags on documents, signals and audit logs |
| Shreya | `feat/workspaces` | Workspaces, members, comments and tag creation |
| Hari | `feat/users-core` | Users, middleware, models and migrations |

If your clone predates the repository history change, keep it until you've copied any uncommitted work into a fresh clone. Use a new directory for the commands below. Each developer needs a separate local database and a private `.env`.

```sh
git clone https://github.com/ghk5230/collabdocs-api.git
cd collabdocs-api
```

Switch to your branch before editing. Manish runs `git switch feat/documents` and Shreya runs `git switch feat/workspaces`. For a current clone, run `git fetch origin` first. If you already have a local branch with that name, check `git branch -vv` before reconciling local changes.

## Python environment

Use Python 3.12 and either Docker Compose or a local installation of PostgreSQL 14 or later. On macOS and Linux, use `python3` if needed and activate with `source .venv/bin/activate`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

For a new checkout, this command creates `.env` from the template with a random Django key and database password. It leaves an existing file untouched.

```sh
python -c "from pathlib import Path; import secrets; text = Path('.env.example').read_text(); open('.env', 'x').write(text.replace('replace-with-a-long-random-secret', secrets.token_hex(32)).replace('replace-me', secrets.token_hex(24)))"
```

## PostgreSQL

**Docker Compose.** Start Docker and run the command below. If port 5432 is busy, set `DB_PORT=55432` in `.env` first. Keep `DB_HOST=127.0.0.1`.

```sh
docker compose up -d --wait db
```

Use `docker compose stop db` when finished. The database volume keeps your data, so keep your original `.env` for subsequent runs.

**Existing PostgreSQL server.** Skip Compose. Create a database owned by your local development role and set the five `DB_*` values in `.env` to match. The role needs `CREATEDB` for Django's separate test database.

## Database and server

Apply the shared migration. Coordinate model changes and new migration files with Hari.

```sh
python manage.py migrate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py runserver
```

The API runs at `http://127.0.0.1:8000/api/`. To use the [local admin](http://127.0.0.1:8000/admin/), run `python manage.py createsuperuser`.

## Test the API

Import [CollabDocs.postman_collection.json](CollabDocs.postman_collection.json) into Postman. Run **Create user** first. It saves `user_id` and the collection uses `email` and `password` for Basic Auth. Keep the sample credentials local.

- For **Add workspace member**, create a second user with a different email and phone in a separate request. Set `member_user_id` to the second user's UUID.
- Run **Create tag** before **Add tags to document**, then run **List and filter documents** to see the tagged document.

## Contributing

Run the checks above, push your feature branch with `git push -u origin HEAD` and open a pull request into `main`. Get a teammate's review before merging. Keep `.env` and local database files out of Git.

- [API routes and submission checklist](ASSIGNMENT.md)
- [Team responsibilities and demo plan](TEAM_PLAN.md)
