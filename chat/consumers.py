import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Room, Message, SpotifyUser


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        print(f"WebSocket connection attempt for room: {self.scope['url_route']['kwargs']}")
        self.room_id = self.scope['url_route']['kwargs']['unique_id']
        self.room_group_name = f'chat_{self.room_id}'
        self.user = self.scope["user"]
        print(f"User: {self.user}, Room ID: {self.room_id}")
        print(f"User authenticated: {self.user.is_authenticated}")

        # Check if user is authenticated before proceeding
        if not self.user.is_authenticated:
            print("User not authenticated, closing WebSocket connection")
            await self.close(code=4003)  # 4003 = Forbidden
            return

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        # Update user status to online
        await self.update_user_status(True)
        
        # Send user joined notification
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_status',
                'user': self.user.display_name,
                'status': 'joined',
                'is_online': True
            }
        )
        
        # Send updated shared content to all room members
        await self.broadcast_shared_content()

    async def disconnect(self, close_code):
        # Update user status to offline
        if self.user.is_authenticated:
            await self.update_user_status(False)
            
            # Send user left notification
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'user_status',
                    'user': self.user.display_name,
                    'status': 'left',
                    'is_online': False
                }
            )
            
            # Send updated shared content to remaining room members
            await self.broadcast_shared_content()

        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        try:
            text_data_json = json.loads(text_data)
            message_type = text_data_json.get('type', 'message')
            
            if message_type == 'message':
                message = text_data_json['message']
                
                if message.strip() and self.user.is_authenticated:
                    # Save message to database
                    saved_message = await self.save_message(message)
                    
                    # Send message to room group
                    await self.channel_layer.group_send(
                        self.room_group_name,
                        {
                            'type': 'chat_message',
                            'message': message,
                            'user': self.user.display_name,
                            'timestamp': saved_message['timestamp'],
                            'user_avatar_color': saved_message['avatar_color'],
                            'user_profile_image': saved_message['user_profile_image']
                        }
                    )
            elif message_type == 'typing':
                # Send typing indicator
                is_typing = text_data_json.get('is_typing', False)
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'typing_indicator',
                        'user': self.user.display_name,
                        'is_typing': is_typing
                    }
                )
            elif message_type == 'music_share':
                # Send music share message
                tracks = text_data_json.get('tracks', [])
                user_avatar_color = text_data_json.get('user_avatar_color', '#6f42c1')
                
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'music_share',
                        'tracks': tracks,
                        'user': self.user.display_name,
                        'user_avatar_color': user_avatar_color
                    }
                )
                
                # Broadcast updated shared content after a short delay
                await self.broadcast_shared_content(delay=2)
            elif message_type == 'artists_share':
                # Send artists share message
                artists = text_data_json.get('artists', [])
                user_avatar_color = text_data_json.get('user_avatar_color', '#6f42c1')
                
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'artists_share',
                        'artists': artists,
                        'user': self.user.display_name,
                        'user_avatar_color': user_avatar_color
                    }
                )
                
                # Broadcast updated shared content after a short delay
                await self.broadcast_shared_content(delay=2)
            elif message_type == 'genres_share':
                # Send genres share message
                genres = text_data_json.get('genres', [])
                user_avatar_color = text_data_json.get('user_avatar_color', '#6f42c1')
                
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'genres_share',
                        'genres': genres,
                        'user': self.user.display_name,
                        'user_avatar_color': user_avatar_color
                    }
                )
                
                # Broadcast updated shared content after a short delay
                await self.broadcast_shared_content(delay=2)
            elif message_type == 'request_shared_content':
                # Send shared content to requesting user
                await self.broadcast_shared_content()
        except json.JSONDecodeError:
            pass

    async def chat_message(self, event):
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': event['message'],
            'user': event['user'],
            'timestamp': event['timestamp'],
            'user_avatar_color': event['user_avatar_color'],
            'user_profile_image': event['user_profile_image']
        }))

    async def user_status(self, event):
        # Send user status update to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'user_status',
            'user': event['user'],
            'status': event['status'],
            'is_online': event['is_online']
        }))

    async def typing_indicator(self, event):
        # Send typing indicator to WebSocket (don't send to the sender)
        if event['user'] != self.user.display_name:
            await self.send(text_data=json.dumps({
                'type': 'typing',
                'user': event['user'],
                'is_typing': event['is_typing']
            }))

    async def music_share(self, event):
        # Send music share to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'music_share',
            'tracks': event['tracks'],
            'user': event['user'],
            'user_avatar_color': event['user_avatar_color']
        }))

    async def artists_share(self, event):
        # Send artists share to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'artists_share',
            'artists': event['artists'],
            'user': event['user'],
            'user_avatar_color': event['user_avatar_color']
        }))

    async def genres_share(self, event):
        # Send genres share to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'genres_share',
            'genres': event['genres'],
            'user': event['user'],
            'user_avatar_color': event['user_avatar_color']
        }))

    async def shared_content_update(self, event):
        # Send shared content update to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'shared_content_update',
            'shared_tracks': event['shared_tracks'],
            'shared_artists': event['shared_artists'],
            'shared_genres': event['shared_genres']
        }))

    @database_sync_to_async
    def save_message(self, message):
        room = Room.objects.get(unique_id=self.room_id)
        
        # Add user to room if not already a member
        if not room.members.filter(id=self.user.id).exists():
            room.members.add(self.user)
        
        # Save message
        message_obj = Message.objects.create(
            room=room,
            user=self.user,
            content=message
        )
        
        return {
            'timestamp': message_obj.timestamp.isoformat(),
            'avatar_color': self.user.avatar_color,
            'user_profile_image': self.user.spotify_profile_image or ''
        }

    @database_sync_to_async
    def update_user_status(self, is_online):
        self.user.is_online = is_online
        self.user.save()

    async def broadcast_shared_content(self, delay=0):
        """Broadcast shared content to all room members"""
        import asyncio
        if delay > 0:
            await asyncio.sleep(delay)
            
        shared_data = await self.get_shared_content()
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'shared_content_update',
                'shared_tracks': shared_data['tracks'],
                'shared_artists': shared_data['artists'],
                'shared_genres': shared_data['genres']
            }
        )

    @database_sync_to_async
    def get_shared_content(self):
        """Get shared tracks, artists, and genres for the room"""
        from .spotify_auth import SpotifyTopTrack, SpotifyTopArtist, SpotifyTopGenre
        import json
        
        try:
            # Get the room
            room = Room.objects.get(unique_id=self.room_id)
            
            # Get shared tracks
            shared_tracks = self._get_shared_tracks(room)
            
            # Get shared artists  
            shared_artists = self._get_shared_artists(room)
            
            # Get shared genres
            shared_genres = self._get_shared_genres(room)
            
            return {
                'tracks': shared_tracks,
                'artists': shared_artists,
                'genres': shared_genres
            }
        except Exception as e:
            print(f"Error getting shared content: {e}")
            return {'tracks': [], 'artists': [], 'genres': []}

    def _get_shared_tracks(self, room):
        """Get tracks shared between room members"""
        from .spotify_auth import SpotifyTopTrack
        
        # Get all room members who have Spotify connected
        spotify_users = []
        track_frequency = {}
        
        for member in room.members.all():
            if member.has_spotify_connection:
                spotify_users.append(member)
                
                # Get this user's top tracks
                user_tracks = SpotifyTopTrack.objects.filter(user=member)[:1000]
                for track in user_tracks:
                    track_key = f"{track.track_name.lower()}||{track.artist_name.lower()}"
                    
                    if track_key not in track_frequency:
                        track_frequency[track_key] = {
                            'count': 0,
                            'users': [],
                            'track_data': track
                        }
                    
                    if member.username not in [u.username for u in track_frequency[track_key]['users']]:
                        track_frequency[track_key]['count'] += 1
                        track_frequency[track_key]['users'].append(member)
        
        # Filter tracks shared by at least 2 users
        shared_tracks = []
        for track_key, data in track_frequency.items():
            if data['count'] >= 2:
                track = data['track_data']
                shared_tracks.append({
                    'track_name': track.track_name,
                    'artist_name': track.artist_name,
                    'image_url': track.image_url,
                    'external_url': track.external_url,
                    'shared_by_count': data['count'],
                    'shared_by_users': [u.username for u in data['users']],
                    'popularity': track.popularity
                })
        
        # Sort by share count then popularity
        shared_tracks.sort(key=lambda x: (x['shared_by_count'], x['popularity']), reverse=True)
        return shared_tracks[:3]  # Top 3 shared tracks

    def _get_shared_artists(self, room):
        """Get artists shared between room members"""
        from .spotify_auth import SpotifyTopArtist
        import json
        
        # Get all room members with Spotify connections
        all_artists = {}
        
        for member in room.members.all():
            if member.has_spotify_connection:
                # Get this user's top artists
                user_artists = SpotifyTopArtist.objects.filter(user=member)[:500]
                for artist in user_artists:
                    artist_key = artist.artist_name.lower()
                    if artist_key not in all_artists:
                        all_artists[artist_key] = {
                            'name': artist.artist_name,
                            'users': [],
                            'image_url': artist.image_url,
                            'external_url': artist.external_url,
                            'followers': artist.followers
                        }
                    if member.username not in all_artists[artist_key]['users']:
                        all_artists[artist_key]['users'].append(member.username)

        # Find artists shared by multiple users
        shared_artists = []
        for artist_key, artist_data in all_artists.items():
            if len(artist_data['users']) >= 2:
                shared_artists.append({
                    'name': artist_data['name'],
                    'shared_by': artist_data['users'],
                    'share_count': len(artist_data['users']),
                    'image_url': artist_data['image_url'],
                    'external_url': artist_data['external_url'],
                    'followers': artist_data['followers']
                })

        # Sort by share count, then by followers
        shared_artists.sort(key=lambda x: (x['share_count'], x['followers']), reverse=True)
        return shared_artists[:3]  # Top 3 shared artists

    def _get_shared_genres(self, room):
        """Get genres shared between room members"""
        from .spotify_auth import SpotifyTopGenre
        
        # Get all room members with Spotify connections
        all_genres = {}
        
        for member in room.members.all():
            if member.has_spotify_connection:
                # Get this user's top genres
                user_genres = SpotifyTopGenre.objects.filter(user=member)[:5]
                for genre in user_genres:
                    genre_key = genre.genre_name.lower()
                    if genre_key not in all_genres:
                        all_genres[genre_key] = {
                            'name': genre.genre_name,
                            'users': [],
                            'total_frequency': 0
                        }
                    if member.username not in all_genres[genre_key]['users']:
                        all_genres[genre_key]['users'].append(member.username)
                        all_genres[genre_key]['total_frequency'] += genre.frequency

        # Find genres shared by multiple users
        shared_genres = []
        for genre_key, genre_data in all_genres.items():
            if len(genre_data['users']) >= 2:
                shared_genres.append({
                    'name': genre_data['name'],
                    'shared_by': genre_data['users'],
                    'share_count': len(genre_data['users']),
                    'total_frequency': genre_data['total_frequency']
                })

        # Sort by share count, then by total frequency
        shared_genres.sort(key=lambda x: (x['share_count'], x['total_frequency']), reverse=True)
        return shared_genres[:3]  # Top 3 shared genres
