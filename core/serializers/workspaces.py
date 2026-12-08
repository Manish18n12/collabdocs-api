from rest_framework import serializers

from ..models import Comment, Tag, Workspace, WorkspaceMember
from .users import UserSummarySerializer


class WorkspaceSerializer(serializers.ModelSerializer):
    owner = UserSummarySerializer(read_only=True)
    member_count = serializers.SerializerMethodField()
    document_count = serializers.SerializerMethodField()

    class Meta:
        model = Workspace
        fields = ("id", "name", "owner", "is_active", "created_at", "member_count", "document_count")
        read_only_fields = ("id", "owner", "created_at", "member_count", "document_count")

    def get_member_count(self, obj):
        count = getattr(obj, "annotated_member_count", None)
        return count if count is not None else obj.members.count()

    def get_document_count(self, obj):
        count = getattr(obj, "annotated_document_count", None)
        return count if count is not None else obj.documents.count()

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Workspace name cannot be blank.")
        return value


class WorkspaceMemberSerializer(serializers.ModelSerializer):
    user = UserSummarySerializer(read_only=True)

    class Meta:
        model = WorkspaceMember
        fields = ("id", "workspace", "user", "role", "joined_at")
        read_only_fields = ("id", "workspace", "user", "joined_at")


class AddWorkspaceMemberSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    role = serializers.ChoiceField(choices=WorkspaceMember.Role.choices)


class TagAssignmentSerializer(serializers.Serializer):
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False,
    )


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ("id", "name")
        read_only_fields = ("id",)

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Tag name cannot be blank.")
        return value


class CommentSerializer(serializers.ModelSerializer):
    author = UserSummarySerializer(read_only=True)
    author_name = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ("id", "document", "author", "author_name", "content", "parent", "replies", "created_at")
        read_only_fields = ("id", "author", "author_name", "replies", "created_at")

    def get_author_name(self, obj):
        return obj.author.get_full_name() if obj.author else None

    def get_replies(self, obj):
        return list(obj.replies.order_by("created_at").values_list("id", flat=True))

    def validate_content(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Comment content cannot be blank.")
        return value

    def validate(self, attrs):
        parent = attrs.get("parent")
        document = attrs.get("document") or getattr(self.instance, "document", None)
        if parent and document and parent.document_id != document.id:
            raise serializers.ValidationError({"parent": "A reply must belong to the same document as its parent comment."})
        if self.instance and parent and parent.pk == self.instance.pk:
            raise serializers.ValidationError({"parent": "A comment cannot be a reply to itself."})
        return attrs
