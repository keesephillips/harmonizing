import requests
import secrets
import base64
from datetime import datetime, timedelta
from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.utils import timezone
from django.http import JsonResponse
from django.contrib.auth import login, authenticate
from .models import SpotifyUser, SpotifyTopTrack, SpotifyTopArtist, SpotifyTopGenre, Room
from requests_oauthlib import OAuth2Session
from urllib.parse import urlencode
from datetime import timedelta
import json


class SpotifyOAuth:
    """Helper class for Spotify OAuth 2.0 operations"""
    
    def __init__(self):
        self.client_id = settings.SPOTIFY_CLIENT_ID
        self.client_secret = settings.SPOTIFY_CLIENT_SECRET
        self.redirect_uri = settings.SPOTIFY_REDIRECT_URI
        self.scope = settings.SPOTIFY_SCOPE
        self.auth_url = 'https://accounts.spotify.com/authorize'
        self.token_url = 'https://accounts.spotify.com/api/token'
        self.api_base = 'https://api.spotify.com/v1'
    
    def get_auth_url(self, state):
        """Generate Spotify authorization URL"""
        params = {
            'client_id': self.client_id,
            'response_type': 'code',
            'redirect_uri': self.redirect_uri,
            'scope': self.scope,
            'state': state,
            'show_dialog': 'true'  # Force login dialog
        }
        return f"{self.auth_url}?{urlencode(params)}"
    
    def exchange_code_for_token(self, code):
        """Exchange authorization code for access token"""
        auth_header = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode()
        ).decode()
        
        headers = {
            'Authorization': f'Basic {auth_header}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': self.redirect_uri
        }
        
        response = requests.post(self.token_url, headers=headers, data=data)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Error exchanging code for token. Status: {response.status_code}, Response: {response.text}")
            return None
    
    def refresh_access_token(self, refresh_token):
        """Refresh an expired access token"""
        auth_header = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode()
        ).decode()
        
        headers = {
            'Authorization': f'Basic {auth_header}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token
        }
        
        response = requests.post(self.token_url, headers=headers, data=data)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Error refreshing access token. Status: {response.status_code}, Response: {response.text}")
            return None
    
    def get_user_profile(self, access_token):
        """Get Spotify user profile data"""
        headers = {'Authorization': f'Bearer {access_token}'}
        response = requests.get(f"{self.api_base}/me", headers=headers)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Error getting user profile. Status: {response.status_code}, Response: {response.text}")
            return None
    
    def get_top_tracks(self, access_token, limit=50, time_range='long_term', offset=0):
        """Get user's top tracks"""
        headers = {'Authorization': f'Bearer {access_token}'}
        params = {
            'limit': limit,
            'time_range': time_range,  # short_term, medium_term, long_term
            'offset': offset
        }
        response = requests.get(f"{self.api_base}/me/top/tracks", headers=headers, params=params)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Error getting top tracks. Status: {response.status_code}, Response: {response.text}")
            return None
    
    def get_top_artists(self, access_token, limit=50, time_range='long_term', offset=0):
        """Get user's top artists"""
        headers = {'Authorization': f'Bearer {access_token}'}
        params = {
            'limit': limit,
            'time_range': time_range,  # short_term, medium_term, long_term
            'offset': offset
        }
        response = requests.get(f"{self.api_base}/me/top/artists", headers=headers, params=params)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Error getting top artists. Status: {response.status_code}, Response: {response.text}")
            return None

    def create_playlist(self, access_token, user_id, name, description, public=False):
        """Create a new playlist for a user"""
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        data = {
            'name': name,
            'description': description,
            'public': public
        }
        response = requests.post(f"{self.api_base}/users/{user_id}/playlists", headers=headers, json=data)
        if response.status_code == 201:
            return response.json()
        else:
            print(f"Error creating playlist. Status: {response.status_code}, Response: {response.text}")
            return None

    def add_tracks_to_playlist(self, access_token, playlist_id, track_uris):
        """Add tracks to a playlist"""
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        data = {'uris': track_uris}
        response = requests.post(f"{self.api_base}/playlists/{playlist_id}/tracks", headers=headers, json=data)
        if response.status_code == 201:
            return response.json()
        else:
            print(f"Error adding tracks to playlist. Status: {response.status_code}, Response: {response.text}")
            return None


def spotify_login(request):
    """Initiate Spotify OAuth login"""
    state = secrets.token_urlsafe(32)
    request.session['spotify_state'] = state
    
    spotify_oauth = SpotifyOAuth()
    auth_url = spotify_oauth.get_auth_url(state)
    
    return redirect(auth_url)


def spotify_callback(request):
    """Handle Spotify OAuth callback"""
    print(f"Spotify callback received. GET params: {dict(request.GET)}")
    
    code = request.GET.get('code')
    state = request.GET.get('state')
    error = request.GET.get('error')
    
    # Check for errors
    if error:
        print(f"Spotify authentication error: {error}")
        messages.error(request, f'Spotify authentication failed: {error}')
        return redirect('chat:lobby' if request.user.is_authenticated else 'chat:index')
    
    # Verify state parameter
    if not state or state != request.session.get('spotify_state'):
        messages.error(request, 'Invalid state parameter. Please try again.')
        return redirect('chat:lobby' if request.user.is_authenticated else 'chat:index')
    
    # Clean up state from session
    request.session.pop('spotify_state', None)
    
    if not code:
        messages.error(request, 'No authorization code received from Spotify.')
        return redirect('chat:lobby' if request.user.is_authenticated else 'chat:index')
    
    spotify_oauth = SpotifyOAuth()
    
    # Exchange code for access token
    print(f"Exchanging code for token...")
    token_data = spotify_oauth.exchange_code_for_token(code)
    print(f"Token data received: {bool(token_data)}")
    
    if not token_data or 'access_token' not in token_data:
        print(f"Token exchange failed. Data: {token_data}")
        messages.error(request, 'Failed to obtain access token from Spotify.')
        return redirect('chat:lobby' if request.user.is_authenticated else 'chat:index')
    
    # Get user profile from Spotify
    user_profile = spotify_oauth.get_user_profile(token_data['access_token'])
    if not user_profile:
        messages.error(request, 'Failed to retrieve user profile from Spotify.')
        return redirect('chat:lobby' if request.user.is_authenticated else 'chat:index')
    
    # Calculate token expiration
    expires_in = token_data.get('expires_in', 3600)
    expires_at = timezone.now() + timedelta(seconds=expires_in)
    
    spotify_id = user_profile['id']
    
    try:
        # Look for existing user with this Spotify ID
        user = SpotifyUser.objects.get(spotify_id=spotify_id)
        
        # Update tokens and profile data
        user.spotify_access_token = token_data['access_token']
        user.spotify_refresh_token = token_data.get('refresh_token')
        user.spotify_token_expires_at = expires_at
        user.display_name = user_profile.get('display_name', user.display_name)
        user.email = user_profile.get('email', user.email)
        user.spotify_profile_url = user_profile.get('external_urls', {}).get('spotify')

        # Get profile image
        images = user_profile.get('images', [])
        if images:
            user.spotify_profile_image = images[0]['url']
        
        # Update additional Spotify data
        user.spotify_country = user_profile.get('country', user.spotify_country)
        if user_profile.get('followers'):
            user.spotify_followers = user_profile['followers'].get('total', 0)
        
        user.save()
        
        # Log the user in
        login(request, user)
        return redirect('chat:lobby')
        
    except SpotifyUser.DoesNotExist:
        # Create new SpotifyUser
        display_name = user_profile.get('display_name', f"User_{spotify_id[:8]}")
        
        # Get profile image
        profile_image = None
        images = user_profile.get('images', [])
        if images:
            profile_image = images[0]['url']
        
        # Get additional data
        country = user_profile.get('country')
        followers = 0
        if user_profile.get('followers'):
            followers = user_profile['followers'].get('total', 0)
        
        # Create user
        user = SpotifyUser.objects.create_user(
            spotify_id=spotify_id,
            display_name=display_name,
            email=user_profile.get('email', ''),
            spotify_access_token=token_data['access_token'],
            spotify_refresh_token=token_data.get('refresh_token'),
            spotify_token_expires_at=expires_at,
            spotify_profile_image=profile_image,
            spotify_profile_url=user_profile.get('external_urls', {}).get('spotify'),
            spotify_country=country,
            spotify_followers=followers
        )
        
        # Log the user in
        login(request, user)
        return redirect('chat:lobby')


@login_required
def disconnect_spotify(request):
    """Disconnect Spotify account from user"""
    if request.method == 'POST':
        request.user.spotify_access_token = None
        request.user.spotify_refresh_token = None
        request.user.spotify_token_expires_at = None
        request.user.save()
        
        messages.success(request, 'Spotify account disconnected successfully.')
    
    return redirect('chat:lobby')


def fetch_and_update_top_tracks(user, required_count=250):
    """
    Fetch user's top tracks from Spotify and update the database.
    Loops through different time ranges and offsets to get a comprehensive list.
    """
    try:
        if not user.has_spotify_connection or not user.spotify_token_is_valid():
            return False

        spotify_oauth = SpotifyOAuth()
        all_tracks = []
        seen_track_ids = set()
        time_ranges = ['long_term', 'medium_term', 'short_term']

        for time_range in time_ranges:
            if len(all_tracks) >= required_count:
                break
            
            offset = 0
            while len(all_tracks) < required_count:
                top_tracks_data = spotify_oauth.get_top_tracks(
                    user.spotify_access_token, 
                    limit=50, 
                    time_range=time_range, 
                    offset=offset
                )

                if not top_tracks_data or 'items' not in top_tracks_data or not top_tracks_data['items']:
                    # No more tracks in this time range, break to next time range
                    break

                for track in top_tracks_data['items']:
                    if track['id'] not in seen_track_ids:
                        all_tracks.append(track)
                        seen_track_ids.add(track['id'])
                        if len(all_tracks) >= required_count:
                            break
                
                offset += len(top_tracks_data['items'])
                # If the number of returned items is less than the limit, we've reached the end for this time range
                if len(top_tracks_data['items']) < 50:
                    break
        
        # Clear existing top tracks for this user to avoid rank conflicts before updating
        SpotifyTopTrack.objects.filter(user=user).delete()

        # Save new top tracks
        for idx, track in enumerate(all_tracks, 1):
            image_url = ''
            if track.get('album', {}).get('images'):
                image_url = track['album']['images'][0]['url']
            
            artist_names = ', '.join([artist['name'] for artist in track.get('artists', [])])
            
            SpotifyTopTrack.objects.update_or_create(
                user=user,
                rank=idx,
                defaults={
                    'spotify_track_id': track['id'],
                    'track_name': track['name'],
                    'artist_name': artist_names,
                    'album_name': track.get('album', {}).get('name', ''),
                    'preview_url': track.get('preview_url'),
                    'external_url': track.get('external_urls', {}).get('spotify', ''),
                    'image_url': image_url,
                    'popularity': track.get('popularity', 0),
                }
            )
        
        return True
    except Exception as e:
        print(f"Error fetching top tracks: {e}")
        return False


@login_required
def get_top_tracks(request):
    """API endpoint to get user's top tracks"""
    # Fetch fresh data from Spotify
    success = fetch_and_update_top_tracks(request.user)
    
    if not success:
        return JsonResponse({'error': 'Failed to fetch top tracks from Spotify'}, status=400)
    
    # Get top tracks from database
    top_tracks = SpotifyTopTrack.objects.filter(user=request.user)[:5]
    
    tracks_data = []
    for track in top_tracks:
        tracks_data.append({
            'rank': track.rank,
            'track_name': track.track_name,
            'artist_name': track.artist_name,
            'album_name': track.album_name,
            'image_url': track.image_url,
            'external_url': track.external_url,
            'preview_url': track.preview_url,
            'popularity': track.popularity
        })
    
    return JsonResponse({'tracks': tracks_data})


@login_required
def share_top_tracks(request):
    """Share user's top tracks in a chat room"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    # Handle both JSON and FormData
    room_name = None
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
            room_name = data.get('room_name')
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
    else:
        # Handle FormData from frontend
        room_name = request.POST.get('room_name')

    if not room_name:
        return JsonResponse({'error': 'Room name required'}, status=400)
    
    # Check if user has Spotify connection
    if not request.user.has_spotify_connection:
        return JsonResponse({
            'error': 'Spotify not connected', 
            'redirect': '/spotify/login/',
            'message': 'Please connect your Spotify account first'
        }, status=400)
    
    if not request.user.spotify_token_is_valid():
        return JsonResponse({
            'error': 'Spotify token expired', 
            'redirect': '/spotify/login/',
            'message': 'Your Spotify connection has expired. Please reconnect.'
        }, status=400)
    
    # Ensure user has fresh top tracks
    success = fetch_and_update_top_tracks(request.user)
    if not success:
        return JsonResponse({
            'error': 'Failed to fetch top tracks', 
            'redirect': '/spotify/login/',
            'message': 'Could not access your Spotify data. Please reconnect your account.'
        }, status=400)
    
    # Get top tracks
    top_tracks = SpotifyTopTrack.objects.filter(user=request.user)[:5]
    if not top_tracks:
        return JsonResponse({'error': 'No top tracks found'}, status=400)
    
    # Prepare tracks data for sharing
    tracks_data = []
    for track in top_tracks:
        tracks_data.append({
            'rank': track.rank,
            'track_name': track.track_name,
            'artist_name': track.artist_name,
            'image_url': track.image_url,
            'external_url': track.external_url
        })
    
    return JsonResponse({
        'success': True,
        'tracks': tracks_data,
        'user': request.user.username,
        'user_avatar_color': getattr(request.user, 'avatar_color', '#007bff')
    })


@login_required
def get_common_tracks(request, room_name):
    """API endpoint to find common tracks between all Spotify users in a room"""
    try:
        # Get the room
        room = Room.objects.get(name=room_name)
        
        # Get all room members who have Spotify connected
        spotify_users = []
        for member in room.members.all():
            try:
                profile = member.profile
                if profile.has_spotify_connection and profile.spotify_token_is_valid():
                    # Update tracks if needed
                    tracks = SpotifyTopTrack.objects.filter(user=member)
                    if not tracks or tracks[0].last_updated < timezone.now() - timedelta(hours=1):
                        fetch_and_update_top_tracks(member)
                    
                    # Get fresh tracks
                    tracks = SpotifyTopTrack.objects.filter(user=member)
                    if tracks:
                        spotify_users.append({
                            'user': member,
                            'tracks': tracks
                        })
            except:
                continue
        
        if len(spotify_users) < 2:
            return JsonResponse({
                'common_tracks': [],
                'message': 'Need at least 2 Spotify users in the room to find common tracks',
                'spotify_users_count': len(spotify_users)
            })
        
        # Find common tracks (tracks that appear in multiple users' top lists)
        track_frequency = {}
        user_track_map = {}
        
        for user_data in spotify_users:
            user = user_data['user']
            for track in user_data['tracks']:
                track_key = f"{track.track_name.lower()}||{track.artist_name.lower()}"
                
                if track_key not in track_frequency:
                    track_frequency[track_key] = {
                        'count': 0,
                        'users': [],
                        'track_data': track
                    }
                
                if user.username not in [u.username for u in track_frequency[track_key]['users']]:
                    track_frequency[track_key]['count'] += 1
                    track_frequency[track_key]['users'].append(user)
        
        # Filter tracks that appear in at least 2 users' lists
        common_tracks = []
        for track_key, data in track_frequency.items():
            if data['count'] >= 2:
                track = data['track_data']
                common_tracks.append({
                    'track_name': track.track_name,
                    'artist_name': track.artist_name,
                    'image_url': track.image_url,
                    'external_url': track.external_url,
                    'shared_by_count': data['count'],
                    'shared_by_users': [u.username for u in data['users']],
                    'popularity': track.popularity
                })
        
        # Sort by number of users who have it, then by popularity
        common_tracks.sort(key=lambda x: (x['shared_by_count'], x['popularity']), reverse=True)
        
        return JsonResponse({
            'common_tracks': common_tracks,
            'spotify_users_count': len(spotify_users),
            'spotify_users': [u['user'].username for u in spotify_users],
            'total_room_members': room.members.count()
        })
        
    except Room.DoesNotExist:
        return JsonResponse({'error': 'Room not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': f'Failed to analyze common tracks: {str(e)}'}, status=500)


def fetch_and_update_top_artists(user, required_count=250):
    """
    Fetch user's top artists from Spotify and update the database.
    Loops through different time ranges and offsets to get a comprehensive list.
    """
    try:
        if not user.has_spotify_connection or not user.spotify_token_is_valid():
            return False

        spotify_oauth = SpotifyOAuth()
        all_artists = []
        seen_artist_ids = set()
        time_ranges = ['long_term', 'medium_term', 'short_term']
        genre_count = {}

        for time_range in time_ranges:
            if len(all_artists) >= required_count:
                break
            
            offset = 0
            while len(all_artists) < required_count:
                top_artists_data = spotify_oauth.get_top_artists(
                    user.spotify_access_token, 
                    limit=50, 
                    time_range=time_range, 
                    offset=offset
                )

                if not top_artists_data or 'items' not in top_artists_data or not top_artists_data['items']:
                    # No more artists in this time range, break to next time range
                    break

                for artist in top_artists_data['items']:
                    if artist['id'] not in seen_artist_ids:
                        all_artists.append(artist)
                        seen_artist_ids.add(artist['id'])
                        
                        # Process genres
                        for genre in artist.get('genres', []):
                            genre_count[genre] = genre_count.get(genre, 0) + 1
                            
                        if len(all_artists) >= required_count:
                            break
                
                offset += len(top_artists_data['items'])
                # If the number of returned items is less than the limit, we've reached the end for this time range
                if len(top_artists_data['items']) < 50:
                    break

        # Clear existing top artists for this user
        SpotifyTopArtist.objects.filter(user=user).delete()

        # Save new top artists
        for idx, artist in enumerate(all_artists, 1):
            image_url = ''
            if artist.get('images'):
                image_url = artist['images'][0]['url']
            
            SpotifyTopArtist.objects.update_or_create(
                user=user,
                rank=idx,
                defaults={
                    'spotify_artist_id': artist['id'],
                    'artist_name': artist['name'],
                    'genres': json.dumps(artist.get('genres', [])),
                    'image_url': image_url,
                    'external_url': artist.get('external_urls', {}).get('spotify', ''),
                    'popularity': artist.get('popularity', 0),
                    'followers': artist.get('followers', {}).get('total', 0),
                }
            )
        
        # Update top genres
        fetch_and_update_top_genres(user, genre_count)
        
        return True
    except Exception as e:
        print(f"Error fetching top artists: {e}")
        return False


def fetch_and_update_top_genres(user, genre_count=None):
    """Update user's top genres based on their top artists"""
    try:
        if genre_count is None:
            # Build genre count from existing artists
            genre_count = {}
            top_artists = SpotifyTopArtist.objects.filter(user=user)
            for artist in top_artists:
                if artist.genres:
                    artist_genres = json.loads(artist.genres)
                    for genre in artist_genres:
                        genre_count[genre] = genre_count.get(genre, 0) + 1
        
        # Clear existing top genres
        SpotifyTopGenre.objects.filter(user=user).delete()
        
        # Sort genres by frequency and take top 5
        sorted_genres = sorted(genre_count.items(), key=lambda x: x[1], reverse=True)[:5]
        
        # Save top genres
        for idx, (genre_name, frequency) in enumerate(sorted_genres, 1):
            SpotifyTopGenre.objects.update_or_create(
                user=user,
                rank=idx,
                defaults={
                    'genre_name': genre_name,
                    'frequency': frequency,
                }
            )
        
        return True
    except Exception as e:
        print(f"Error updating top genres: {e}")
        return False


@login_required
def get_top_artists(request):
    """API endpoint to get user's top artists"""
    # Fetch fresh data from Spotify
    success = fetch_and_update_top_artists(request.user)
    
    if not success:
        return JsonResponse({'error': 'Failed to fetch top artists from Spotify'}, status=400)
    
    # Get top artists from database
    top_artists = SpotifyTopArtist.objects.filter(user=request.user)[:5]
    
    artists_data = []
    for artist in top_artists:
        genres = json.loads(artist.genres) if artist.genres else []
        artists_data.append({
            'rank': artist.rank,
            'artist_name': artist.artist_name,
            'genres': genres,
            'image_url': artist.image_url,
            'external_url': artist.external_url,
            'popularity': artist.popularity,
            'followers': artist.followers
        })
    
    return JsonResponse({'artists': artists_data})


@login_required
def get_top_genres(request):
    """API endpoint to get user's top genres"""
    # Ensure we have fresh artist data first
    fetch_and_update_top_artists(request.user)
    
    # Get top genres from database
    top_genres = SpotifyTopGenre.objects.filter(user=request.user)[:5]
    
    genres_data = []
    for genre in top_genres:
        genres_data.append({
            'rank': genre.rank,
            'genre_name': genre.genre_name,
            'frequency': genre.frequency
        })
    
    return JsonResponse({'genres': genres_data})


@login_required
def share_top_artists(request):
    """Share user's top artists in a chat room"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    # Handle both JSON and FormData
    room_name = None
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
            room_name = data.get('room_name')
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
    else:
        # Handle FormData from frontend
        room_name = request.POST.get('room_name')

    if not room_name:
        return JsonResponse({'error': 'Room name required'}, status=400)
    
    # Check if user has Spotify connection
    if not request.user.has_spotify_connection:
        return JsonResponse({
            'error': 'Spotify not connected', 
            'redirect': '/spotify/login/',
            'message': 'Please connect your Spotify account first'
        }, status=400)
    
    if not request.user.spotify_token_is_valid():
        return JsonResponse({
            'error': 'Spotify token expired', 
            'redirect': '/spotify/login/',
            'message': 'Your Spotify connection has expired. Please reconnect.'
        }, status=400)
    
    # Ensure we have fresh artist data
    success = fetch_and_update_top_artists(request.user)
    if not success:
        return JsonResponse({
            'error': 'Failed to fetch top artists', 
            'redirect': '/spotify/login/',
            'message': 'Could not access your Spotify data. Please reconnect your account.'
        }, status=400)
    
    # Get top artists from database
    top_artists = SpotifyTopArtist.objects.filter(user=request.user)[:5]
    if not top_artists:
        return JsonResponse({'error': 'No top artists found'}, status=400)
    
    # Prepare artists data for sharing
    artists_data = []
    for artist in top_artists:
        genres = json.loads(artist.genres) if artist.genres else []
        artists_data.append({
            'rank': artist.rank,
            'artist_name': artist.artist_name,
            'genres': genres[:3],  # Show top 3 genres
            'image_url': artist.image_url,
            'external_url': artist.external_url,
            'followers': artist.followers
        })
    
    return JsonResponse({
        'success': True,
        'artists': artists_data,
        'user': request.user.username,
        'user_avatar_color': getattr(request.user, 'avatar_color', '#007bff')
    })


@login_required
def share_top_genres(request):
    """Share user's top genres in a chat room"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    # Handle both JSON and FormData
    room_name = None
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
            room_name = data.get('room_name')
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
    else:
        # Handle FormData from frontend
        room_name = request.POST.get('room_name')

    if not room_name:
        return JsonResponse({'error': 'Room name required'}, status=400)
    
    # Check if user has Spotify connection
    if not request.user.has_spotify_connection:
        return JsonResponse({
            'error': 'Spotify not connected', 
            'redirect': '/spotify/login/',
            'message': 'Please connect your Spotify account first'
        }, status=400)
    
    if not request.user.spotify_token_is_valid():
        return JsonResponse({
            'error': 'Spotify token expired', 
            'redirect': '/spotify/login/',
            'message': 'Your Spotify connection has expired. Please reconnect.'
        }, status=400)
    
    # Ensure we have fresh artist data (which generates genres)
    success = fetch_and_update_top_artists(request.user)
    if not success:
        return JsonResponse({
            'error': 'Failed to fetch top genres', 
            'redirect': '/spotify/login/',
            'message': 'Could not access your Spotify data. Please reconnect your account.'
        }, status=400)
    
    # Get top genres from database
    top_genres = SpotifyTopGenre.objects.filter(user=request.user)[:5]
    if not top_genres:
        return JsonResponse({'error': 'No top genres found'}, status=400)
    
    # Prepare genres data for sharing
    genres_data = []
    for genre in top_genres:
        genres_data.append({
            'rank': genre.rank,
            'genre_name': genre.genre_name,
            'frequency': genre.frequency
        })
    
    return JsonResponse({
        'success': True,
        'genres': genres_data,
        'user': request.user.username,
        'user_avatar_color': getattr(request.user, 'avatar_color', '#007bff')
    })


@login_required
def get_common_artists(request, room_name):
    """Find common artists between room members"""
    try:
        room = Room.objects.get(name=room_name)
        
        # Get all room members with Spotify connections
        spotify_users = []
        all_artists = {}
        
        for member in room.members.all():
            if member.has_spotify_connection:
                spotify_users.append(member.username)
                
                # Get this user's top artists
                user_artists = SpotifyTopArtist.objects.filter(user=member)
                for artist in user_artists:
                    artist_key = artist.artist_name.lower()
                    if artist_key not in all_artists:
                        all_artists[artist_key] = {
                            'name': artist.artist_name,
                            'users': [],
                            'image_url': artist.image_url,
                            'external_url': artist.external_url,
                            'followers': artist.followers,
                            'genres': json.loads(artist.genres) if artist.genres else []
                        }
                    all_artists[artist_key]['users'].append(member.username)
        
        if len(spotify_users) < 2:
            return JsonResponse({
                'common_artists': [],
                'spotify_users': spotify_users,
                'spotify_users_count': len(spotify_users),
                'message': 'Need at least 2 Spotify users to find common artists'
            })
        
        # Find artists shared by multiple users
        common_artists = []
        for artist_key, artist_data in all_artists.items():
            if len(artist_data['users']) >= 2:  # Shared by at least 2 users
                common_artists.append({
                    'name': artist_data['name'],
                    'shared_by': artist_data['users'],
                    'share_count': len(artist_data['users']),
                    'image_url': artist_data['image_url'],
                    'external_url': artist_data['external_url'],
                    'followers': artist_data['followers'],
                    'genres': artist_data['genres'][:3]  # Top 3 genres
                })
        
        # Sort by share count, then by followers
        common_artists.sort(key=lambda x: (x['share_count'], x['followers']), reverse=True)
        
        return JsonResponse({
            'common_artists': common_artists[:5],  # Top 5
            'spotify_users': spotify_users,
            'spotify_users_count': len(spotify_users),
            'total_room_members': room.members.count()
        })
        
    except Room.DoesNotExist:
        return JsonResponse({'error': 'Room not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': f'Failed to analyze common artists: {str(e)}'}, status=500)


@login_required
def get_common_genres(request, room_name):
    """Find common genres between room members"""
    try:
        room = Room.objects.get(name=room_name)
        
        # Get all room members with Spotify connections
        spotify_users = []
        all_genres = {}
        
        for member in room.members.all():
            if member.has_spotify_connection:
                spotify_users.append(member.username)
                
                # Get this user's top genres
                user_genres = SpotifyTopGenre.objects.filter(user=member)
                for genre in user_genres:
                    genre_key = genre.genre_name.lower()
                    if genre_key not in all_genres:
                        all_genres[genre_key] = {
                            'name': genre.genre_name,
                            'users': [],
                            'total_frequency': 0
                        }
                    all_genres[genre_key]['users'].append(member.username)
                    all_genres[genre_key]['total_frequency'] += genre.frequency
        
        if len(spotify_users) < 2:
            return JsonResponse({
                'common_genres': [],
                'spotify_users': spotify_users,
                'spotify_users_count': len(spotify_users),
                'message': 'Need at least 2 Spotify users to find common genres'
            })
        
        # Find genres shared by multiple users
        common_genres = []
        for genre_key, genre_data in all_genres.items():
            if len(genre_data['users']) >= 2:  # Shared by at least 2 users
                common_genres.append({
                    'name': genre_data['name'],
                    'shared_by': genre_data['users'],
                    'share_count': len(genre_data['users']),
                    'total_frequency': genre_data['total_frequency']
                })
        
        # Sort by share count, then by total frequency
        common_genres.sort(key=lambda x: (x['share_count'], x['total_frequency']), reverse=True)
        
        return JsonResponse({
            'common_genres': common_genres[:5],  # Top 5
            'spotify_users': spotify_users,
            'spotify_users_count': len(spotify_users),
            'total_room_members': room.members.count()
        })
        
    except Room.DoesNotExist:
        return JsonResponse({'error': 'Room not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': f'Failed to analyze common genres: {str(e)}'}, status=500)


@login_required
def spotify_profile(request):
    """Display current user's Spotify profile information"""
    # Get user's top tracks if they have Spotify connected
    top_tracks = []
    if request.user.has_spotify_connection:
        top_tracks = SpotifyTopTrack.objects.filter(user=request.user)[:5]
        
        # If no tracks or tracks are old, try to fetch fresh ones
        if not top_tracks or (top_tracks and top_tracks[0].last_updated < timezone.now() - timedelta(hours=1)):
            fetch_and_update_top_tracks(request.user)
            top_tracks = SpotifyTopTrack.objects.filter(user=request.user)[:5]
    
    context = {
        'profile': request.user,
        'has_spotify': request.user.has_spotify_connection,
        'spotify_valid': request.user.spotify_token_is_valid() if request.user.has_spotify_connection else False,
        'top_tracks': top_tracks
    }
    
    return render(request, 'chat/spotify_profile.html', context)
