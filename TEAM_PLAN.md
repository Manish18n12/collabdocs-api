# CollabDocs team plan

| Owner | Branch | Responsibilities | API operations |
| --- | --- | --- | ---: |
| Hari | `feat/users-core` | Django setup, all eight models, migrations, users, request logging, README and Postman export | 2 |
| Manish | `feat/documents` | Documents, versions, filters, statistics, tag assignment, signals and audit logs | 7 |
| Shreya | `feat/workspaces` | Workspaces, membership, workspace summaries, comments, replies and tag creation | 8 |

## Development

Each owner maintains the corresponding files in `core/serializers/` and `core/views/`, registers routes in `core/urls.py` and adds requests to the [Postman collection](CollabDocs.postman_collection.json).

Hari coordinates changes to `core/models.py` and creates migrations. Manish registers the document signals in `CoreConfig.ready()`. Each pull request needs one teammate's review.

## Schedule

- **Day 1.** Set up PostgreSQL and agree on the schema by noon. Develop and test each feature on its branch.
- **Day 2.** Review and merge the users, workspaces and documents branches in that order. Check the shared router, apply migrations to an empty database and run the full collection before recording the demo.

## Demo

Keep the server console visible beside Postman during the recording.

| Speaker | Walkthrough |
| --- | --- |
| Hari | Introduce the models and migrations. Create a user and point out the method, path, status and duration in the request log. |
| Shreya | Create a workspace, check the owner's admin role, invite a member twice and show the 409 response. Show the summary, tags and a comment thread. |
| Manish | Save and update a document, inspect its versions and statistics, demonstrate rollback and check the audit log after an update. |

Record 5–10 minutes with audio. Add the Loom or Google Drive link to the [README](README.md) before submission.
