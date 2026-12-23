from rest_framework import serializers

from .models import Tag, TagWatch


class TagSerializer(serializers.ModelSerializer):
    question_count = serializers.IntegerField(source='num_questions', read_only=True)
    is_watched = serializers.SerializerMethodField()

    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug', 'description', 'question_count', 'is_watched', 'created_at')
        read_only_fields = ('id', 'slug', 'created_at')

    def validate_name(self, value):
        return value.lower().strip()

    def get_is_watched(self, obj) -> bool:
        # The list view precomputes the user's watched tag ids to avoid one query per tag.
        watched_ids = self.context.get('watched_tag_ids')
        if watched_ids is not None:
            return obj.pk in watched_ids
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return TagWatch.objects.filter(user=request.user, tag=obj).exists()


class TagMinimalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')
