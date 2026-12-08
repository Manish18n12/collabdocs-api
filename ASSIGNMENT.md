# CollabDocs API reference

[Airtribe project brief](https://www.airtribe.live/dashboard/backend-python/courses/TWBIYMTV6CQN/assignments/63Q6P5QO71RF) · [Local setup](README.md) · [Postman collection](CollabDocs.postman_collection.json)

The local API runs at `http://127.0.0.1:8000/api/`. Create a user first, then use that account's email and password for Basic Auth. Replace `{id}` with the resource UUID.

## Routes

| Method | Path | Operation |
| --- | --- | --- |
| POST | `users/` | Register a user. |
| GET | `users/{id}/` | Fetch the current user's profile. Staff can also retrieve other profiles. |
| POST | `workspaces/` | Create a workspace and add the owner as an admin. |
| GET | `workspaces/{id}/` | Fetch workspace details and the member count. |
| POST | `workspaces/{id}/members/` | Add a member with `user_id` and `role`. |
| GET | `workspaces/{id}/members/` | List members and their roles. |
| GET | `workspaces/{id}/summary/` | Count documents, members and comments. |
| POST | `documents/` | Create a document and its first version. |
| PUT | `documents/{id}/` | Update the document and save a new version. |
| GET | `documents/` | Filter by `workspace`, `status` or `tag`. Use `search` for titles or `q` for titles and content. |
| GET | `documents/{id}/versions/` | List snapshots in version order. |
| GET | `documents/{id}/stats/` | Count versions, comments and distinct contributors. |
| POST | `documents/{id}/tags/` | Attach existing tags using `tag_ids`. |
| POST | `comments/` | Add a comment or set `parent` to reply on the same document. |
| GET | `comments/?document={id}` | List comments with parent and reply IDs. |
| POST | `tags/` | Create a tag with a unique name. |
| GET | `audit-logs/` | Filter by `actor`, `from` and `to`. Use ISO 8601 timestamps. |

## Data model

All eight models use UUID primary keys.

- `User` has a unique email and phone number. `Workspace` belongs to one owner. A `WorkspaceMember` links a user to a workspace as an admin, editor or viewer. The database enforces one membership per user per workspace.
- `Document` supports draft, published and archived states. Each save creates a `DocumentVersion` with a snapshot of the content and the next version number for that document.
- `Comment` can reference a parent comment. `Tag` has a many-to-many relationship with documents.
- The document save signal writes an `AuditLog` row with the creator, action, model name and document ID. The document, version and audit entry share a transaction.

## Submission checklist

- Publish the source, migrations, pinned dependencies, `.env.example` and setup instructions in the public repository. Keep `.env` local.
- Apply migrations to a fresh PostgreSQL database and run the Django tests.
- Test all 17 operations in Postman. Include the collection JSON at the repository root with sample bodies for every POST and PUT.
- Link the narrated [team demo](TEAM_PLAN.md#demo) in the README. Show rollback, request logs, an aggregation and an audit entry after a document update.
