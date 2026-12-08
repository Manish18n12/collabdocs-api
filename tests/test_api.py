from rest_framework.test import APITestCase

from core.models import AuditLog, Comment, Document, DocumentVersion, User, Workspace, WorkspaceMember


class CollabDocsApiTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@example.test",
            phone="+15555550101",
            password="Strong-Owner-Passphrase-2026!",
            first_name="Project",
            last_name="Owner",
        )
        self.member = User.objects.create_user(
            email="member@example.test",
            phone="+15555550102",
            password="Strong-Member-Passphrase-2026!",
            first_name="Project",
            last_name="Member",
        )
        self.client.force_authenticate(user=self.owner)

    def test_workspace_creation_adds_owner_as_admin(self):
        response = self.client.post("/api/workspaces/", {"name": "Alpha"}, format="json")
        self.assertEqual(response.status_code, 201)
        workspace = Workspace.objects.get(pk=response.data["id"])
        membership = WorkspaceMember.objects.get(workspace=workspace, user=self.owner)
        self.assertEqual(membership.role, WorkspaceMember.Role.ADMIN)

    def test_document_create_and_update_each_create_version_and_audit(self):
        workspace = Workspace.objects.create(name="Alpha", owner=self.owner)
        WorkspaceMember.objects.create(workspace=workspace, user=self.owner, role=WorkspaceMember.Role.ADMIN)
        create_response = self.client.post(
            "/api/documents/",
            {"title": "Notes", "content": "First", "workspace": str(workspace.pk), "status": "draft"},
            format="json",
        )
        self.assertEqual(create_response.status_code, 201)
        document = Document.objects.get(pk=create_response.data["id"])
        self.assertEqual(document.versions.count(), 1)
        self.assertTrue(AuditLog.objects.filter(model_name="Document", object_id=str(document.pk), action=AuditLog.Action.CREATED).exists())

        update_response = self.client.put(
            f"/api/documents/{document.pk}/",
            {"title": "Notes", "content": "Second", "workspace": str(workspace.pk), "status": "published"},
            format="json",
        )
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(document.versions.count(), 2)
        self.assertEqual(list(document.versions.values_list("version_number", flat=True)), [1, 2])
        self.assertTrue(AuditLog.objects.filter(model_name="Document", object_id=str(document.pk), action=AuditLog.Action.UPDATED).exists())

    def test_duplicate_workspace_member_returns_conflict_without_extra_row(self):
        workspace = Workspace.objects.create(name="Alpha", owner=self.owner)
        WorkspaceMember.objects.create(workspace=workspace, user=self.owner, role=WorkspaceMember.Role.ADMIN)
        response = self.client.post(
            f"/api/workspaces/{workspace.pk}/members/",
            {"user_id": str(self.owner.pk), "role": "viewer"},
            format="json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(WorkspaceMember.objects.filter(workspace=workspace, user=self.owner).count(), 1)

    def test_member_can_comment_and_comment_is_audited_atomically(self):
        workspace = Workspace.objects.create(name="Alpha", owner=self.owner)
        WorkspaceMember.objects.create(workspace=workspace, user=self.owner, role=WorkspaceMember.Role.ADMIN)
        document = Document.objects.create(title="Notes", content="Body", workspace=workspace, created_by=self.owner)
        before = AuditLog.objects.count()
        response = self.client.post(
            "/api/comments/",
            {"document": str(document.pk), "content": "Review this", "parent": None},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Comment.objects.filter(document=document).count(), 1)
        self.assertEqual(AuditLog.objects.count(), before + 1)
        self.assertEqual(DocumentVersion.objects.filter(document=document).count(), 1)

    def test_duplicate_workspace_member_uses_standard_error_envelope(self):
        workspace = Workspace.objects.create(name="Alpha", owner=self.owner)
        WorkspaceMember.objects.create(workspace=workspace, user=self.owner, role=WorkspaceMember.Role.ADMIN)
        response = self.client.post(
            f"/api/workspaces/{workspace.pk}/members/",
            {"user_id": str(self.owner.pk), "role": "viewer"},
            format="json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(set(response.data), {"error"})

    def test_invalid_and_missing_resource_errors_use_standard_envelope(self):
        invalid = self.client.post("/api/workspaces/", {"name": "   "}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(set(invalid.data), {"error"})

        missing = self.client.get("/api/workspaces/00000000-0000-0000-0000-000000000000/")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(set(missing.data), {"error"})

    def test_document_stats_count_distinct_version_savers(self):
        workspace = Workspace.objects.create(name="Alpha", owner=self.owner)
        WorkspaceMember.objects.create(workspace=workspace, user=self.owner, role=WorkspaceMember.Role.ADMIN)
        WorkspaceMember.objects.create(workspace=workspace, user=self.member, role=WorkspaceMember.Role.EDITOR)
        created = self.client.post(
            "/api/documents/",
            {"title": "Notes", "content": "First", "workspace": str(workspace.pk), "status": "draft"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        document_id = created.data["id"]

        self.client.force_authenticate(user=self.member)
        updated = self.client.put(
            f"/api/documents/{document_id}/",
            {"title": "Notes", "content": "Second", "workspace": str(workspace.pk), "status": "draft"},
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        stats = self.client.get(f"/api/documents/{document_id}/stats/")
        self.assertEqual(stats.status_code, 200)
        self.assertEqual(stats.data["version_count"], 2)
        self.assertEqual(stats.data["contributor_count"], 2)
