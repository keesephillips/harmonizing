from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Count
from django.conf import settings
import os
from .models import Room, Message, SpotifyUser, SpotifyTopArtist


def register(request):
    """Redirect to Spotify login since we only use Spotify authentication"""
    messages.info(request, 'Please log in with your Spotify account to continue.')
    return redirect('chat:spotify_login')


def serve_logo(request):
    """Serve the logo image directly"""
    logo_path = os.path.join(settings.STATIC_ROOT, 'chat', 'images', 'logo.png')
    if os.path.exists(logo_path):
        with open(logo_path, 'rb') as f:
            response = HttpResponse(f.read(), content_type='image/png')
            response['Content-Disposition'] = 'inline; filename="logo.png"'
            return response
    else:
        return HttpResponse('Logo not found', status=404)


@login_required
def lobby(request):
    # Get only rooms the user is a member of
    user_rooms = Room.objects.filter(
        members=request.user
    ).distinct().order_by('-created_at')

    # Get online users
    online_users = SpotifyUser.objects.filter(is_online=True)

    # Get friends' top picks
    friends_top_picks = get_friends_top_picks(request.user)

    context = {
        'rooms': user_rooms,
        'online_users': online_users,
        'friends_top_picks': friends_top_picks,
    }
    return render(request, 'chat/lobby.html', context)


@login_required
def room(request, unique_id):
    # Get room by unique_id
    room_obj = get_object_or_404(Room, unique_id=unique_id)

    # Check if the room is private and if the user is a member
    if room_obj.is_private and not room_obj.members.filter(id=request.user.id).exists():
        messages.error(request, "You don't have permission to access this room.")
        return redirect('chat:lobby')

    # Add user to room if not already a member (consider if this is desired for private rooms)
    if not room_obj.members.filter(id=request.user.id).exists():
        room_obj.members.add(request.user)

    # Get recent messages
    messages_list = room_obj.get_last_messages(50)

    # Get room members
    members = room_obj.members.all()

    # Ensure spotify_profile_url is populated for members
    from .spotify_auth import SpotifyOAuth
    spotify_oauth = SpotifyOAuth()
    for member in members:
        if member.has_spotify_connection and not member.spotify_profile_url:
            if member.spotify_token_is_valid():
                profile_data = spotify_oauth.get_user_profile(member.spotify_access_token)
                if profile_data and 'external_urls' in profile_data:
                    member.spotify_profile_url = profile_data.get('external_urls', {}).get('spotify')
                    member.save(update_fields=['spotify_profile_url'])

    # Get dynamic music content based on room members
    music_data = get_room_music_data(room_obj, request.user)

    context = {
        'room': room_obj,
        'room_name': str(room_obj.unique_id),  # Use unique_id for WebSocket connection
        'chat_messages': reversed(messages_list),  # Show oldest first
        'members': members,
        'user_avatar_color': getattr(request.user, 'avatar_color', '#007bff'),
        'music_data': music_data
    }
    return render(request, 'chat/room.html', context)


def get_room_music_data(room, current_user):
    """
    Get dynamic music data for a room.
    If only one user (current user), show their personal top music.
    If multiple users, show shared/common music between all users.
    """
    from .spotify_auth import SpotifyTopTrack, SpotifyTopArtist, SpotifyTopGenre

    # Get all members with Spotify connections
    spotify_members = []
    for member in room.members.all():
        if hasattr(member, 'has_spotify_connection') and member.has_spotify_connection:
            spotify_members.append(member)

    if len(spotify_members) <= 1:
        # Show current user's personal music data
        return get_personal_music_data(current_user)
    else:
        # Show shared music data between all Spotify-connected members
        return get_shared_music_data(spotify_members)


def get_personal_music_data(user):
    """Get personal top tracks, artists, and genres for a single user."""
    from .spotify_auth import SpotifyTopTrack, SpotifyTopArtist, SpotifyTopGenre, fetch_and_update_top_tracks, fetch_and_update_top_artists

    if user.has_spotify_connection and user.spotify_token_is_valid():
        fetch_and_update_top_tracks(user)
        fetch_and_update_top_artists(user)

    # Get user's top tracks
    top_tracks = SpotifyTopTrack.objects.filter(user=user).order_by('rank')[:5]
    tracks_data = [
        {
            'name': track.track_name,
            'artist': track.artist_name,
            'image_url': track.image_url,
            'external_url': track.external_url,
            'popularity': track.popularity
        }
        for track in top_tracks
    ]

    # Get user's top artists
    top_artists = SpotifyTopArtist.objects.filter(user=user).order_by('rank')[:5]
    artists_data = [
        {
            'name': artist.artist_name,
            'genres': artist.genres,
            'image_url': artist.image_url,
            'external_url': artist.external_url,
            'popularity': artist.popularity
        }
        for artist in top_artists
    ]

    # Get user's top genres
    top_genres = SpotifyTopGenre.objects.filter(user=user).order_by('rank')[:5]
    genres_data = [
        {
            'name': genre.genre_name,
            'frequency': genre.frequency
        }
        for genre in top_genres
    ]

    return {
        'tracks': tracks_data,
        'artists': artists_data,
        'genres': genres_data,
        'is_personal': True,
        'context': f'Your Top Music'
    }


def get_shared_music_data(spotify_members):
    """Get shared music data between multiple Spotify-connected users."""
    from .spotify_auth import SpotifyTopTrack, SpotifyTopArtist, SpotifyTopGenre, fetch_and_update_top_tracks, fetch_and_update_top_artists

    # Ensure all members have up-to-date data
    for member in spotify_members:
        if member.spotify_token_is_valid():
            fetch_and_update_top_tracks(member, required_count=1000)
            fetch_and_update_top_artists(member, required_count=500)

    # Find shared tracks with ranking information
    track_frequency = {}
    for member in spotify_members:
        user_tracks = SpotifyTopTrack.objects.filter(user=member).order_by('rank')[:1000]
        for track in user_tracks:
            track_key = f"{track.track_name.lower()}||{track.artist_name.lower()}"

            if track_key not in track_frequency:
                track_frequency[track_key] = {
                    'count': 0,
                    'users': [],
                    'track_data': track,
                    'total_rank': 0,
                    'rank_count': 0
                }

            if member not in track_frequency[track_key]['users']:
                track_frequency[track_key]['count'] += 1
                track_frequency[track_key]['users'].append(member)
            
            # Track ranking information for scoring
            track_frequency[track_key]['total_rank'] += track.rank
            track_frequency[track_key]['rank_count'] += 1

    # Filter tracks shared by at least 2 users
    shared_tracks = []
    for track_key, data in track_frequency.items():
        if data['count'] >= 2:
            track = data['track_data']
            average_rank = data['total_rank'] / data['rank_count']
            shared_tracks.append({
                'name': track.track_name,
                'artist': track.artist_name,
                'image_url': track.image_url,
                'external_url': track.external_url,
                'shared_by_count': data['count'],
                'shared_by_users': [u.display_name for u in data['users']],
                'popularity': track.popularity,
                'average_rank': average_rank
            })

    # Sort by average rank (lower is better), then by share count, then by popularity
    shared_tracks.sort(key=lambda x: (x['average_rank'], -x['shared_by_count'], -x['popularity']))

    # Find shared artists with sophisticated scoring
    artist_frequency = {}
    for member in spotify_members:
        user_artists = SpotifyTopArtist.objects.filter(user=member).order_by('rank')[:500]
        for artist in user_artists:
            artist_key = artist.artist_name.lower()

            if artist_key not in artist_frequency:
                artist_frequency[artist_key] = {
                    'count': 0,
                    'users': [],
                    'artist_data': artist,
                    'total_rank': 0,
                    'rank_count': 0
                }

            if member not in artist_frequency[artist_key]['users']:
                artist_frequency[artist_key]['count'] += 1
                artist_frequency[artist_key]['users'].append(member)
            
            # Track ranking information for scoring
            artist_frequency[artist_key]['total_rank'] += artist.rank
            artist_frequency[artist_key]['rank_count'] += 1

    # Calculate scores for shared artists
    shared_artists = []
    total_users = len(spotify_members)
    
    for artist_key, data in artist_frequency.items():
        if data['count'] >= 2:  # At least 2 users must have this artist
            artist = data['artist_data']
            
            # Calculate sophisticated score
            user_ratio = data['count'] / total_users
            average_rank = data['total_rank'] / data['rank_count']
            
            # Popularity weight: more popular artists get a boost
            popularity_weight = 1 + (artist.popularity / 100) * 0.3
            
            # Follower weight: artists with more followers get a slight boost
            follower_weight = 1 + min(artist.followers / 1000000, 0.2)  # Cap at 20% boost
            
            # Base score from user count and ranking
            base_score = user_ratio * (1 / average_rank) * 100
            
            # Apply weights
            final_score = base_score * popularity_weight * follower_weight
            
            shared_artists.append({
                'name': artist.artist_name,
                'genres': artist.genres,
                'image_url': artist.image_url,
                'external_url': artist.external_url,
                'shared_by_count': data['count'],
                'shared_by_users': [u.display_name for u in data['users']],
                'popularity': artist.popularity,
                'followers': artist.followers,
                'average_rank': average_rank,
                'score': final_score
            })

    # Sort by score (higher is better), then by share count, then by popularity
    shared_artists.sort(key=lambda x: (x['score'], x['shared_by_count'], x['popularity']), reverse=True)
    
    # Debug logging for shared artists
    print(f"Found {len(shared_artists)} shared artists")
    for i, artist in enumerate(shared_artists[:3]):  # Log top 3 artists
        print(f"  {i+1}. {artist['name']} - Score: {artist['score']:.2f}, Users: {artist['shared_by_count']}, Avg Rank: {artist['average_rank']:.1f}")

    # Find shared genres with ranking information
    genre_frequency = {}
    for member in spotify_members:
        user_genres = SpotifyTopGenre.objects.filter(user=member).order_by('rank')[:20]
        for genre in user_genres:
            genre_key = genre.genre_name.lower()

            if genre_key not in genre_frequency:
                genre_frequency[genre_key] = {
                    'count': 0,
                    'users': [],
                    'total_frequency': 0,
                    'total_rank': 0,
                    'rank_count': 0
                }

            if member not in genre_frequency[genre_key]['users']:
                genre_frequency[genre_key]['count'] += 1
                genre_frequency[genre_key]['users'].append(member)
                genre_frequency[genre_key]['total_frequency'] += genre.frequency
            
            # Track ranking information
            genre_frequency[genre_key]['total_rank'] += genre.rank
            genre_frequency[genre_key]['rank_count'] += 1

    # Filter genres shared by at least 2 users
    shared_genres = []
    for genre_key, data in genre_frequency.items():
        if data['count'] >= 2:
            average_rank = data['total_rank'] / data['rank_count']
            shared_genres.append({
                'name': genre_key.title(),
                'frequency': data['total_frequency'],
                'shared_by_count': data['count'],
                'shared_by_users': [u.display_name for u in data['users']],
                'average_rank': average_rank
            })

    # Sort by share count then frequency
    shared_genres.sort(key=lambda x: (x['shared_by_count'], x['frequency']), reverse=True)

    return {
        'tracks': shared_tracks[:5],
        'artists': shared_artists[:5],
        'genres': shared_genres[:5],
        'is_personal': False,
        'spotify_users_count': len(spotify_members),
        'context': f'Shared Between {len(spotify_members)} Members'
    }


@login_required
def create_room(request):
    if request.method == 'POST':
        room_name = request.POST.get('room_name', '').strip()
        display_name = request.POST.get('display_name', '').strip()
        description = request.POST.get('description', '').strip()
        is_private = request.POST.get('is_private') == 'on'

        if room_name and display_name:
            # Clean room name (remove spaces, special chars)
            clean_room_name = ''.join(c for c in room_name if c.isalnum() or c in '_-').lower()

            room = Room.objects.create(
                name=clean_room_name,
                display_name=display_name,
                description=description,
                is_private=is_private,
                created_by=request.user
            )
            room.members.add(request.user)
            messages.success(request, f'Room "{display_name}" created successfully!')
            return redirect('chat:room', unique_id=room.unique_id)
        else:
            messages.error(request, 'Room name and display name are required.')

    return render(request, 'chat/create_room.html')


@login_required
def api_room_members(request, unique_id):
    """API endpoint to get room members and their online status"""
    try:
        room = get_object_or_404(Room, unique_id=unique_id)
        members = []

        for member in room.members.all():
            members.append({
                'username': member.display_name,
                'is_online': member.is_online,
                'avatar_color': member.avatar_color,
                'profile_image': member.spotify_profile_image if hasattr(member, 'spotify_profile_image') else None
            })

        return JsonResponse({'members': members})
    except Room.DoesNotExist:
        return JsonResponse({'error': 'Room not found'}, status=404)


def create_playlist(request, unique_id):
    """Create a playlist of 15 common songs among all room users"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)

    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    try:
        # Get the room
        room_obj = get_object_or_404(Room, unique_id=unique_id)
        
        # Check if user is a member of the room
        if not room_obj.members.filter(id=request.user.id).exists():
            return JsonResponse({'error': 'You are not a member of this room'}, status=403)
        
        # Get all members with Spotify connections
        spotify_members = []
        for member in room_obj.members.all():
            if hasattr(member, 'has_spotify_connection') and member.has_spotify_connection:
                spotify_members.append(member)
        
        if len(spotify_members) < 2:
            return JsonResponse({'error': 'At least 2 users with Spotify connections are needed to create a common playlist'}, status=400)
        
        # Get common songs from top 250 tracks of each user
        common_songs = get_common_songs_for_playlist(spotify_members, limit=50)
        
        # Debug logging
        if len(spotify_members) == 2:
            print(f"Found {len(common_songs)} songs for playlist (songs in both users' top 250)")
        else:
            print(f"Found {len(common_songs)} songs for playlist (from top 250 tracks per user)")
        print(f"Total Spotify members: {len(spotify_members)}")
        for i, song in enumerate(common_songs[:10]):  # Log first 10 songs
            print(f"  {i+1}. {song.track_name} by {song.artist_name} (rank: {song.rank}, popularity: {song.popularity})")
        
        if not common_songs:
            return JsonResponse({'error': 'No common songs found among room members'}, status=400)
        
        # Create Spotify playlist
        playlist_data = create_spotify_playlist(request.user, room_obj, common_songs, len(spotify_members))
        
        if playlist_data:
            return JsonResponse({
                'success': True,
                'playlist_url': playlist_data.get('external_urls', {}).get('spotify'),
                'playlist_name': playlist_data.get('name'),
                'track_count': len(common_songs)
            })
        else:
            return JsonResponse({'error': 'Failed to create playlist on Spotify'}, status=500)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def get_common_songs_for_playlist(spotify_members, limit=50):
    """Get the most common songs among all Spotify members for playlist creation"""
    from .models import SpotifyTopTrack
    
    if len(spotify_members) < 2:
        return []
    
    # Get all top tracks for all members (up to top 250 per user)
    all_tracks = {}
    for member in spotify_members:
        member_tracks = SpotifyTopTrack.objects.filter(user=member).order_by('rank')[:250]
        for track in member_tracks:
            track_key = f"{track.track_name.lower()}_{track.artist_name.lower()}"
            if track_key not in all_tracks:
                all_tracks[track_key] = {
                    'track': track,
                    'users': [],
                    'total_rank': 0,
                    'user_count': 0
                }
            all_tracks[track_key]['users'].append(member)
            all_tracks[track_key]['total_rank'] += track.rank
            all_tracks[track_key]['user_count'] += 1
    
    # Calculate scores for each track using a sophisticated scoring system
    # Score = (user_count / total_users) * (1 / average_rank) * popularity_weight * 100
    # This prioritizes songs that appear in more users' lists, have better rankings, and are more popular
    scored_tracks = []
    total_users = len(spotify_members)
    
    for track_key, track_data in all_tracks.items():
        # For 2 users: require songs to be in both users' top 250
        # For 3+ users: allow songs from individual users but prioritize shared ones
        if total_users == 2:
            min_users_required = 2  # Both users must have the song
        else:
            min_users_required = 1  # Allow any song from any user's top 250
        
        if track_data['user_count'] >= min_users_required:
            user_ratio = track_data['user_count'] / total_users
            average_rank = track_data['total_rank'] / track_data['user_count']
            
            # Popularity weight: songs with higher popularity get a boost
            popularity_weight = 1 + (track_data['track'].popularity / 100) * 0.3
            
            # Multi-user bonus: songs shared by multiple users get a significant boost
            multi_user_bonus = 1 + (track_data['user_count'] - 1) * 0.5
            
            # Base score from user count and ranking
            base_score = user_ratio * (1 / average_rank) * 100
            
            # Apply weights
            final_score = base_score * popularity_weight * multi_user_bonus
            
            scored_tracks.append({
                'track': track_data['track'],
                'score': final_score,
                'user_count': track_data['user_count'],
                'average_rank': average_rank,
                'user_ratio': user_ratio,
                'popularity': track_data['track'].popularity
            })
    
    # Sort by score (higher is better)
    scored_tracks.sort(key=lambda x: x['score'], reverse=True)
    
    # Return the top tracks
    return [item['track'] for item in scored_tracks[:limit]]


def create_spotify_playlist(user, room, tracks, user_count):
    """Create a Spotify playlist with the given tracks"""
    from .spotify_auth import SpotifyOAuth
    
    try:
        if not user.has_spotify_connection:
            return None

        spotify_oauth = SpotifyOAuth()
        
        # Check if token is valid, refresh if needed
        if not user.spotify_token_is_valid():
            if not user.spotify_refresh_token:
                return None
            
            # Refresh the token
            token_data = spotify_oauth.refresh_access_token(user.spotify_refresh_token)
            if not token_data or 'access_token' not in token_data:
                return None
            
            # Update user's token
            from django.utils import timezone
            from datetime import timedelta
            
            user.spotify_access_token = token_data['access_token']
            if 'refresh_token' in token_data:
                user.spotify_refresh_token = token_data['refresh_token']
            
            expires_in = token_data.get('expires_in', 3600)
            user.spotify_token_expires_at = timezone.now() + timedelta(seconds=expires_in)
            user.save()
        
        # Create playlist
        playlist_name = f"{room.display_name} - Harmonized Playlist"
        if user_count == 2:
            playlist_description = f"Shared songs from both users' top 250 tracks"
        else:
            playlist_description = f"Curated playlist from top 250 tracks of {user_count} room members"
        
        playlist = spotify_oauth.create_playlist(
            access_token=user.spotify_access_token,
            user_id=user.spotify_id,
            name=playlist_name,
            description=playlist_description,
            public=False
        )
        
        if not playlist:
            return None

        # Get track URIs
        track_uris = []
        for track in tracks:
            if track.spotify_track_id:
                track_uris.append(f"spotify:track:{track.spotify_track_id}")
        
        # Add tracks to playlist
        if track_uris:
            spotify_oauth.add_tracks_to_playlist(user.spotify_access_token, playlist['id'], track_uris)
        
        return playlist
        
    except Exception as e:
        print(f"Error creating Spotify playlist: {e}")
        return None


def index(request):
    """Landing page"""
    if request.user.is_authenticated:
        return redirect('chat:lobby')
    return render(request, 'chat/index.html')


@login_required
def leave_room(request, unique_id):
    """Allow a user to leave a room"""
    try:
        room = get_object_or_404(Room, unique_id=unique_id)
        
        # Check if user is a member of the room
        if not room.members.filter(id=request.user.id).exists():
            messages.error(request, "You are not a member of this room.")
            return redirect('chat:lobby')
        
        # Check if user is the creator of the room
        if room.created_by == request.user:
            messages.error(request, "You cannot leave a room you created. Delete the room instead.")
            return redirect('chat:room', unique_id=unique_id)
        
        # Remove user from room
        room.members.remove(request.user)
        messages.success(request, f"You have left the room '{room.display_name}'.")
        
        return redirect('chat:lobby')
        
    except Exception as e:
        messages.error(request, "An error occurred while leaving the room.")
        return redirect('chat:lobby')


def get_friends_top_picks(user):
    """
    Get a list of users who are in the most rooms with the current user.
    """
    if not user.is_authenticated:
        return []

    # Get all rooms the user is a member of
    user_rooms = user.joined_rooms.all()

    # Get all users who are members of those rooms, excluding the user themselves
    potential_friends = SpotifyUser.objects.filter(
        joined_rooms__in=user_rooms
    ).exclude(id=user.id).distinct()

    # Annotate each user with the count of common rooms
    friends_with_common_room_count = potential_friends.annotate(
        common_room_count=Count('joined_rooms', filter=Q(joined_rooms__in=user_rooms))
    ).order_by('-common_room_count')

    # Fetch top artists for each of these friends
    top_picks = []
    for friend in friends_with_common_room_count[:5]:  # Limit to top 5 friends
        top_artists = SpotifyTopArtist.objects.filter(user=friend).order_by('rank')[:5]
        if top_artists:
            top_picks.append({
                'friend': friend,
                'top_artists': top_artists,
                'common_rooms': friend.common_room_count
            })

    return top_picks