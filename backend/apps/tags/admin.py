from django.contrib import admin

from .models import Tag, TagWatch


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'question_count', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at']


@admin.register(TagWatch)
class TagWatchAdmin(admin.ModelAdmin):
    list_display = ['user', 'tag', 'created_at']
    search_fields = ['user__username', 'tag__name']
    raw_id_fields = ['user', 'tag']
