from django.urls import path

from .views import TagDetailView, TagListView, TagWatchToggleView, WatchedTagsView

urlpatterns = [
    path('', TagListView.as_view(), name='tag_list'),
    # Must precede the slug route, otherwise "watched" is looked up as a tag slug.
    path('watched/', WatchedTagsView.as_view(), name='watched_tags'),
    path('<slug:slug>/', TagDetailView.as_view(), name='tag_detail'),
    path('<slug:slug>/watch/', TagWatchToggleView.as_view(), name='tag_watch_toggle'),
]
