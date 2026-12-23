from django.db.models import Count
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Tag, TagWatch
from .serializers import TagMinimalSerializer, TagSerializer


def _watched_tag_ids(request) -> set[int]:
    if not request.user.is_authenticated:
        return set()
    return set(TagWatch.objects.filter(user=request.user).values_list('tag_id', flat=True))


class TagListView(generics.ListCreateAPIView):
    serializer_class = TagSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        return Tag.objects.annotate(num_questions=Count('questions')).order_by('-num_questions', 'name')

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if self.request.method == 'GET':
            context['watched_tag_ids'] = _watched_tag_ids(self.request)
        return context


class TagDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Tag.objects.annotate(num_questions=Count('questions'))
    serializer_class = TagSerializer
    lookup_field = 'slug'

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]


class WatchedTagsView(generics.ListAPIView):
    """Tags the current user watches. Unpaginated: a user watches a handful of tags."""

    serializer_class = TagMinimalSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None
    filter_backends: list = []

    def get_queryset(self):
        return Tag.objects.filter(watches__user=self.request.user).order_by('name')


class TagWatchToggleView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=None,
        responses=inline_serializer('TagWatchToggle', {'watched': serializers.BooleanField()}),
    )
    def post(self, request, slug):
        tag = get_object_or_404(Tag, slug=slug)
        watch, created = TagWatch.objects.get_or_create(user=request.user, tag=tag)
        if not created:
            watch.delete()
            return Response({'watched': False})
        return Response({'watched': True}, status=status.HTTP_201_CREATED)
