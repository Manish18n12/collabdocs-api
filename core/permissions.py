from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import Workspace, WorkspaceMember


WRITE_ROLES = {WorkspaceMember.Role.ADMIN, WorkspaceMember.Role.EDITOR}
ADMIN_ROLES = {WorkspaceMember.Role.ADMIN}


def user_has_workspace_role(user, workspace, roles=None):
    if not user or not user.is_authenticated or not workspace:
        return False
    if workspace.owner_id == user.pk:
        return True
    membership = WorkspaceMember.objects.filter(workspace=workspace, user=user).only("role").first()
    if membership is None:
        return False
    return roles is None or membership.role in roles


def resource_workspace(obj):
    if isinstance(obj, Workspace):
        return obj
    if hasattr(obj, "workspace_id"):
        return obj.workspace
    if hasattr(obj, "document_id"):
        return obj.document.workspace
    return None


class IsWorkspaceMember(BasePermission):
    """Allow workspace members to read; require editor/admin for mutations."""

    message = "You do not have permission to access this workspace resource."

    def has_object_permission(self, request, view, obj):
        workspace = resource_workspace(obj)
        if workspace is None:
            return False
        if request.method in SAFE_METHODS:
            roles = None
        else:
            roles = ADMIN_ROLES if isinstance(obj, Workspace) else WRITE_ROLES
        return user_has_workspace_role(request.user, workspace, roles)
