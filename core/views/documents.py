from django.db import transaction
from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import AuditLog, Comment, Document, DocumentVersion, Tag
from ..permissions import IsWorkspaceMember, WRITE_ROLES, user_has_workspace_role
from ..serializers.documents import AuditLogSerializer, DocumentSerializer, DocumentVersionSerializer
from ..serializers.workspaces import TagAssignmentSerializer, TagSerializer
from ..utils import parse_datetime_filter


class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated, IsWorkspaceMember]
    search_fields = ["title"]
    ordering_fields = ["created_at", "updated_at", "title"]

    def get_queryset(self):
        user = self.request.user
        queryset = (
            Document.objects.select_related("workspace", "created_by")
            .prefetch_related("tags")
            .annotate(
                annotated_version_count=Count("versions", distinct=True),
                annotated_comment_count=Count("comments", distinct=True),
            )
            .order_by("-updated_at")
        )
        if not user.is_authenticated:
            return queryset.none()
        if not user.is_staff:
            queryset = queryset.filter(
                Q(workspace__owner=user) | Q(workspace__members__user=user)
            ).distinct()
        params = self.request.query_params
        workspace_id = params.get("workspace")
        if workspace_id:
            queryset = queryset.filter(workspace_id=workspace_id)
        workspace_ids = params.get("workspace_ids")
        if workspace_ids:
            queryset = queryset.filter(workspace_id__in=[value for value in workspace_ids.split(",") if value])
        statuses = params.get("status")
        if statuses:
            queryset = queryset.filter(status__in=[value.strip() for value in statuses.split(",") if value.strip()])
        tag_name = params.get("tag") or params.get("tag_name")
        if tag_name:
            queryset = queryset.filter(tags__name__iexact=tag_name)
        updated_after = params.get("updated_after")
        if updated_after:
            queryset = queryset.filter(updated_at__gte=parse_datetime_filter(updated_after, "updated_after"))
        updated_before = params.get("updated_before")
        if updated_before:
            queryset = queryset.filter(updated_at__lte=parse_datetime_filter(updated_before, "updated_before"))
        query = params.get("q")
        if query:
            queryset = queryset.filter(Q(title__icontains=query) | Q(content__icontains=query))
        return queryset.distinct()

    def perform_create(self, serializer):
        workspace = serializer.validated_data["workspace"]
        if not user_has_workspace_role(self.request.user, workspace, WRITE_ROLES):
            raise PermissionDenied("You need editor or admin access to create a document in this workspace.")
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        # The version records the person who made this save, not necessarily the original creator.
        serializer.instance._version_saved_by = self.request.user
        serializer.save()

    @action(detail=True, methods=["get"], url_path="versions")
    def versions(self, request, pk=None):
        document = self.get_object()
        versions = document.versions.select_related("document", "saved_by").order_by("version_number")
        return Response(DocumentVersionSerializer(versions, many=True).data)

    @action(detail=True, methods=["get"], url_path="stats")
    def stats(self, request, pk=None):
        document = self.get_object()
        version_count = DocumentVersion.objects.filter(document=document).values_list("id", flat=True).count()
        comment_count = Comment.objects.filter(document=document).values_list("id", flat=True).count()
        contributor_count = (
            DocumentVersion.objects.filter(document=document, saved_by__isnull=False)
            .values_list("saved_by_id", flat=True)
            .distinct()
            .count()
        )
        return Response(
            {
                "document_id": str(document.pk),
                "version_count": version_count,
                "comment_count": comment_count,
                "contributor_count": contributor_count,
            }
        )

    @action(detail=True, methods=["post"], url_path="tags")
    def tags(self, request, pk=None):
        document = self.get_object()
        tag_input = TagAssignmentSerializer(data=request.data)
        tag_input.is_valid(raise_exception=True)
        tag_ids = tag_input.validated_data["tag_ids"]
        tags = list(Tag.objects.filter(pk__in=tag_ids))
        found_ids = {str(tag.pk) for tag in tags}
        requested_ids = {str(tag_id) for tag_id in tag_ids}
        if found_ids != requested_ids:
            raise NotFound("One or more requested tags do not exist.")
        with transaction.atomic():
            document.tags.add(*tags)
            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.UPDATED,
                model_name="Document",
                object_id=str(document.pk),
            )
        return Response(
            {"document_id": str(document.pk), "tags": TagSerializer(document.tags.all(), many=True).data},
            status=status.HTTP_200_OK,
        )


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["action", "model_name"]
    ordering_fields = ["timestamp"]

    def get_queryset(self):
        user = self.request.user
        queryset = AuditLog.objects.select_related("actor").order_by("-timestamp")
        if not user.is_authenticated:
            return queryset.none()
        if not user.is_staff:
            queryset = queryset.filter(actor=user)
        actor_id = self.request.query_params.get("actor")
        if actor_id:
            queryset = queryset.filter(actor_id=actor_id)
        start = self.request.query_params.get("from")
        if start:
            queryset = queryset.filter(timestamp__gte=parse_datetime_filter(start, "from"))
        end = self.request.query_params.get("to")
        if end:
            queryset = queryset.filter(timestamp__lte=parse_datetime_filter(end, "to"))
        actions = self.request.query_params.get("actions")
        if actions:
            queryset = queryset.filter(action__in=[value for value in actions.split(",") if value])
        return queryset
