from django.contrib import admin
from .models import Room, Message, SpotifyUser, SpotifyTopTrack, SharedMusic


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'name', 'created_by', 'created_at', 'is_private', 'member_count']
    list_filter = ['is_private', 'created_at']
    search_fields = ['name', 'display_name', 'description']
    filter_horizontal = ['members']
    readonly_fields = ['created_at']
    
    def member_count(self, obj):
        return obj.members.count()
    member_count.short_description = 'Members'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['user', 'room', 'content_preview', 'timestamp', 'is_system_message']
    list_filter = ['is_system_message', 'timestamp', 'room']
    search_fields = ['content', 'user__display_name', 'room__name']
    readonly_fields = ['timestamp']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content'


@admin.register(SpotifyUser)
class SpotifyUserAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'username', 'spotify_id', 'is_online', 'last_seen', 'has_spotify_connection']
    list_filter = ['is_online', 'last_seen', 'is_active', 'date_joined']
    search_fields = ['display_name', 'username', 'spotify_id', 'email']
    readonly_fields = ['last_seen', 'date_joined', 'spotify_id']
    
    def has_spotify_connection(self, obj):
        return obj.has_spotify_connection
    has_spotify_connection.boolean = True
    has_spotify_connection.short_description = 'Spotify Connected'


@admin.register(SpotifyTopTrack)
class SpotifyTopTrackAdmin(admin.ModelAdmin):
    list_display = ['user', 'rank', 'track_name', 'artist_name', 'popularity', 'last_updated']
    list_filter = ['rank', 'last_updated', 'popularity']
    search_fields = ['user__display_name', 'track_name', 'artist_name', 'album_name']
    readonly_fields = ['last_updated']
    ordering = ['user', 'rank']


@admin.register(SharedMusic)
class SharedMusicAdmin(admin.ModelAdmin):
    list_display = ['user', 'room', 'shared_at']
    list_filter = ['shared_at', 'room']
    search_fields = ['user__display_name', 'room__name']
    readonly_fields = ['shared_at']