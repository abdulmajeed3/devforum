from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=60, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tags_tag'
        ordering = ['name']
        indexes = [models.Index(fields=['slug'])]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def question_count(self):
        return self.questions.filter(status__in=['open', 'solved']).count()


class TagWatch(models.Model):
    """A user following a tag: drives the watched feed and new-question notifications."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tag_watches',
    )
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, related_name='watches')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tags_tagwatch'
        ordering = ['tag__name']
        constraints = [
            models.UniqueConstraint(fields=['user', 'tag'], name='unique_tag_watch'),
        ]

    def __str__(self):
        return f'{self.user.username} watches {self.tag.name}'
