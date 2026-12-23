from django.contrib.auth import get_user_model

from .models import Notification


def create_notification(recipient, sender, notification_type, question=None, answer=None):
    if recipient == sender:
        return None
    return Notification.objects.create(
        recipient=recipient,
        sender=sender,
        notification_type=notification_type,
        question=question,
        answer=answer,
    )


def notify_tag_watchers(question):
    """Tell everyone watching one of the question's tags that it was posted.

    Each watcher gets one notification even when they watch several of its tags,
    and the author is never notified about their own question.
    """
    watchers = (
        get_user_model().objects
        .filter(tag_watches__tag__in=question.tags.all(), is_active=True)
        .exclude(pk=question.author_id)
        .distinct()
    )
    return Notification.objects.bulk_create([
        Notification(
            recipient=watcher,
            sender=question.author,
            notification_type=Notification.TYPE_WATCHED_TAG,
            question=question,
        )
        for watcher in watchers
    ])
