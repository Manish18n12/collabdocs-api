from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import AuditLog, Comment, Document, Tag, User, Workspace, WorkspaceMember
from ..permissions import ADMIN_ROLES, IsWorkspaceMember, user_has_workspace_role
from ..serializers.workspaces import (
    AddWorkspaceMemberSerializer,
    CommentSerializer,
    TagSerializer,
    WorkspaceMemberSerializer,
    WorkspaceSerializer,
)
from ..utils import parse_datetime_filter


class WorkspaceViewSet(viewsets.ModelViewSet):
    serializer_class = WorkspaceSerializer
    permission_classes = [IsAuthenticated, IsWorkspaceMember]

    def get_queryset(self):
        user = self.request.user
        queryset = (
            Workspace.objects.select_related("owner")
            .annotate(
                annotated_member_count=Count("members", distinct=True),
                annotated_document_count=Count("documents", distinct=True),
            )
            .order_by("-created_at")
        )
        if not user.is_authenticated:
            return queryset.none()
        if not user.is_staff:
            queryset = queryset.filter(Q(owner=user) | Q(members__user=user)).distinct()
        active = self.request.query_params.get("is_active")
        if active is not None:
            queryset = queryset.filter(is_active=active.strip().lower() in {"1", "true", "yes"})
        owner_ids = self.request.query_params.get("owner_ids")
        if owner_ids:
            queryset = queryset.filter(owner_id__in=[value for value in owner_ids.split(",") if value])
        return queryset

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                workspace = serializer.save(owner=self.request.user)
                WorkspaceMember.objects.create(
                    workspace=workspace,
                    user=self.request.user,
                    role=WorkspaceMember.Role.ADMIN,
                )
        except IntegrityError as exc:
            raise ValidationError("Could not create the workspace membership.") from exc

    @action(detail=True, methods=["get", "post"], url_path="members")
    def members(self, request, pk=None):
        workspace = self.get_object()
        if request.method == "GET":
            members = (
                WorkspaceMember.objects.filter(workspace=workspace)
                .select_related("workspace", "user")
                .order_by("joined_at")
            )
            return Response(WorkspaceMemberSerializer(members, many=True).data)

        if not user_has_workspace_role(request.user, workspace, ADMIN_ROLES):
            raise PermissionDenied("Only a workspace admin can add members.")
        input_serializer = AddWorkspaceMemberSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        try:
            invited_user = User.objects.get(pk=input_serializer.validated_data["user_id"])
        except User.DoesNotExist as exc:
            raise NotFound("The requested user does not exist.") from exc
        try:
            with transaction.atomic():
                member = WorkspaceMember.objects.create(
                    workspace=workspace,
                    user=invited_user,
                    role=input_serializer.validated_data["role"],
                )
                AuditLog.objects.create(
                    actor=request.user,
                    action=AuditLog.Action.MEMBER_ADDED,
                    model_name="WorkspaceMember",
                    object_id=str(member.pk),
                )
        except IntegrityError:
            return Response(
                {"error": "This user is already a member of the workspace."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(WorkspaceMemberSerializer(member).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="summary")
    def summary(self, request, pk=None):
        workspace = self.get_object()
        documents = Document.objects.filter(workspace=workspace)
        document_count = documents.aggregate(total=Count("id"))["total"] or 0
        document_ids = documents.values_list("id", flat=True)
        total_comments = Comment.objects.filter(document_id__in=document_ids).values_list("id", flat=True).count()
        member_count = workspace.members.aggregate(total=Count("id"))["total"] or 0
        return Response(
            {
                "workspace_id": str(workspace.pk),
                "document_count": document_count,
                "member_count": member_count,
                "total_comments": total_comments,
            }
        )


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        queryset = (
            Comment.objects.select_related("document", "document__workspace", "author", "parent")
            .prefetch_related("replies")
            .order_by("created_at")
        )
        if not user.is_authenticated:
            return queryset.none()
        if not user.is_staff:
            queryset = queryset.filter(
                Q(document__workspace__owner=user) | Q(document__workspace__members__user=user)
            ).distinct()
        document_id = self.request.query_params.get("document")
        if document_id:
            queryset = queryset.filter(document_id=document_id)
        created_after = self.request.query_params.get("created_after")
        if created_after:
            queryset = queryset.filter(created_at__gte=parse_datetime_filter(created_after, "created_after"))
        created_before = self.request.query_params.get("created_before")
        if created_before:
            queryset = queryset.filter(created_at__lte=parse_datetime_filter(created_before, "created_before"))
        return queryset

    def perform_create(self, serializer):
        document = serializer.validated_data["document"]
        if not user_has_workspace_role(self.request.user, document.workspace):
            raise PermissionDenied("You must be a member of the document's workspace to comment.")
        with transaction.atomic():
            comment = serializer.save(author=self.request.user)
            AuditLog.objects.create(
                actor=self.request.user,
                action=AuditLog.Action.COMMENT_CREATED,
                model_name="Comment",
                object_id=str(comment.pk),
            )


class TagViewSet(viewsets.ModelViewSet):
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = Tag.objects.all().order_by("name")
        name = self.request.query_params.get("name")
        if name:
            queryset = queryset.filter(name__icontains=name)
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            if "name" in serializer.errors and "already exists" in str(serializer.errors["name"]).lower():
                return Response(
                    {"error": "A tag with this name already exists."},
                    status=status.HTTP_409_CONFLICT,
                )
            error_text = "; ".join(
                f"{field}: {', '.join(str(item) for item in messages)}"
                for field, messages in serializer.errors.items()
            )
            return Response({"error": error_text or "Invalid tag data."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                tag = serializer.save()
                AuditLog.objects.create(
                    actor=request.user,
                    action=AuditLog.Action.TAG_CREATED,
                    model_name="Tag",
                    object_id=str(tag.pk),
                )
        except IntegrityError as exc:
            return Response(
                {"error": "A tag with this name already exists."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(serializer.data, status=status.HTTP_201_CREATED)
