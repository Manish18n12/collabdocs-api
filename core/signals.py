from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import AuditLog, Document


@receiver(pre_save, sender=Document)
def remember_document_creation_state(sender, instance, **kwargs):
    # Django flips _state.adding to False before post_save runs. Capture it here
    # so the post_save receiver can faithfully distinguish create from update.
    instance._collabdocs_was_adding = instance._state.adding


@receiver(post_save, sender=Document)
def write_document_audit_log(sender, instance, created, **kwargs):
    was_adding = getattr(instance, "_collabdocs_was_adding", created)
    action = AuditLog.Action.CREATED if was_adding else AuditLog.Action.UPDATED
    AuditLog.objects.create(
        actor=instance.created_by,
        action=action,
        model_name="Document",
        object_id=str(instance.pk),
    )
    if hasattr(instance, "_collabdocs_was_adding"):
        del instance._collabdocs_was_adding
