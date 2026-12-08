from rest_framework import serializers

from ..models import AuditLog, Document, DocumentVersion, Tag
from .users import UserSummarySerializer
from .workspaces import TagSerializer


class DocumentSerializer(serializers.ModelSerializer):
    created_by = UserSummarySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
        required=False,
        write_only=True,
        source="tags",
    )
    version_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = (
            "id",
            "title",
            "content",
            "workspace",
            "created_by",
            "status",
            "created_at",
            "updated_at",
            "tags",
            "tag_ids",
            "version_count",
            "comment_count",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at", "version_count", "comment_count")

    def get_version_count(self, obj):
        count = getattr(obj, "annotated_version_count", None)
        return count if count is not None else obj.versions.count()

    def get_comment_count(self, obj):
        count = getattr(obj, "annotated_comment_count", None)
        return count if count is not None else obj.comments.count()

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Document title cannot be blank.")
        return value

    def validate_content(self, value):
        if len(value) > 1_000_000:
            raise serializers.ValidationError("Document content must be 1,000,000 characters or fewer.")
        return value

    def validate(self, attrs):
        workspace = attrs.get("workspace")
        if self.instance and workspace and workspace.pk != self.instance.workspace_id:
            raise serializers.ValidationError({"workspace": "A document cannot be moved to another workspace."})
        return attrs


class DocumentVersionSerializer(serializers.ModelSerializer):
    saved_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = DocumentVersion
        fields = ("id", "document", "content", "version_number", "saved_by", "saved_at")
        read_only_fields = fields


class AuditLogSerializer(serializers.ModelSerializer):
    actor = UserSummarySerializer(read_only=True)

    class Meta:
        model = AuditLog
        fields = ("id", "actor", "action", "model_name", "object_id", "timestamp")
        read_only_fields = fields
