from django.urls import path
from django.shortcuts import render
from . import views
from . import spotify_auth

app_name = 'chat'

urlpatterns = [
    path('', views.index, name='index'),
    path('lobby/', views.lobby, name='lobby'),
    path('room/<uuid:unique_id>/', views.room, name='room'),
    path('room/<uuid:unique_id>/leave/', views.leave_room, name='leave_room'),
    path('create-room/', views.create_room, name='create_room'),
    path('register/', views.register, name='register'),
    path('api/room/<uuid:unique_id>/members/', views.api_room_members, name='api_room_members'),
    path('room/<uuid:unique_id>/create-playlist/', views.create_playlist, name='create_playlist'),
    path('websocket-test/', lambda request: render(request, 'chat/websocket_test.html'), name='websocket_test'),
    path('logo/', views.serve_logo, name='serve_logo'),
    
    # Spotify OAuth URLs
    path('spotify/login/', spotify_auth.spotify_login, name='spotify_login'),
    path('spotify/disconnect/', spotify_auth.disconnect_spotify, name='spotify_disconnect'),
    path('spotify/profile/', spotify_auth.spotify_profile, name='spotify_profile'),
    path('api/spotify/top-tracks/', spotify_auth.get_top_tracks, name='get_top_tracks'),
    path('api/spotify/top-artists/', spotify_auth.get_top_artists, name='get_top_artists'),
    path('api/spotify/top-genres/', spotify_auth.get_top_genres, name='get_top_genres'),
    path('api/spotify/share-tracks/', spotify_auth.share_top_tracks, name='share_top_tracks'),
    path('api/spotify/share-artists/', spotify_auth.share_top_artists, name='share_top_artists'),
    path('api/spotify/share-genres/', spotify_auth.share_top_genres, name='share_top_genres'),
    path('api/spotify/common-tracks/<uuid:unique_id>/', spotify_auth.get_common_tracks, name='get_common_tracks'),
    path('api/spotify/common-artists/<uuid:unique_id>/', spotify_auth.get_common_artists, name='get_common_artists'),
    path('api/spotify/common-genres/<uuid:unique_id>/', spotify_auth.get_common_genres, name='get_common_genres'),
]
