from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.utils import timezone
import random
import uuid


class SpotifyUserManager(BaseUserManager):
    def create_user(self, spotify_id, display_name, email=None, **extra_fields):
        if not spotify_id:
            raise ValueError('Spotify ID is required')
        
        user = self.model(
            spotify_id=spotify_id,
            display_name=display_name,
            username=display_name,  # Use display name as username initially
            email=email,
            **extra_fields
        )
        user.save(using=self._db)
        return user

    def create_superuser(self, spotify_id, display_name, email=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(spotify_id, display_name, email, **extra_fields)


class SpotifyUser(AbstractBaseUser):
    # Core fields
    spotify_id = models.CharField(max_length=100, unique=True)
    username = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True)
    
    # Spotify profile fields
    spotify_access_token = models.TextField(blank=True, null=True)
    spotify_refresh_token = models.TextField(blank=True, null=True)
    spotify_token_expires_at = models.DateTimeField(blank=True, null=True)
    spotify_profile_image = models.URLField(blank=True, null=True)
    spotify_profile_url = models.URLField(blank=True, null=True)
    spotify_display_name = models.CharField(max_length=100, blank=True, null=True)
    spotify_country = models.CharField(max_length=10, blank=True, null=True)
    spotify_followers = models.IntegerField(default=0)
    
    # Chat app fields
    is_online = models.BooleanField(default=False)
    last_seen = models.DateTimeField(default=timezone.now)
    avatar_color = models.CharField(max_length=7, default='#007bff')  # Hex color for avatar
    
    # Django required fields
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    
    objects = SpotifyUserManager()
    
    USERNAME_FIELD = 'spotify_id'
    REQUIRED_FIELDS = ['display_name']
    
    def __str__(self):
        return self.display_name or self.username
    
    @property
    def has_spotify_connection(self):
        return bool(self.spotify_id and self.spotify_access_token)
    
    def spotify_token_is_valid(self):
        if not self.spotify_token_expires_at:
            return False
        return timezone.now() < self.spotify_token_expires_at
    
    def save(self, *args, **kwargs):
        # Set random avatar color on creation
        if not self.avatar_color:
            colors = ['#007bff', '#28a745', '#dc3545', '#ffc107', '#17a2b8', '#6f42c1', '#e83e8c', '#fd7e14']
            self.avatar_color = random.choice(colors)
        
        # Ensure username is unique
        if not self.username or self.username == self.display_name:
            base_username = self.display_name or f"user_{self.spotify_id[:8]}"
            username = base_username
            counter = 1
            while SpotifyUser.objects.filter(username=username).exclude(pk=self.pk).exists():
                username = f"{base_username}_{counter}"
                counter += 1
            self.username = username
        
        super().save(*args, **kwargs)
    
    def has_perm(self, perm, obj=None):
        return self.is_superuser
    
    def has_module_perms(self, app_label):
        return self.is_superuser


class Room(models.Model):
    name = models.CharField(max_length=100)
    unique_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey('SpotifyUser', on_delete=models.CASCADE, related_name='created_rooms')
    members = models.ManyToManyField('SpotifyUser', related_name='joined_rooms', blank=True)
    is_private = models.BooleanField(default=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return self.display_name

    def get_last_messages(self, count=50):
        return self.messages.order_by('-timestamp')[:count]


class Message(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='messages')
    user = models.ForeignKey('SpotifyUser', on_delete=models.CASCADE, related_name='messages')
    content = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)
    is_system_message = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f'{self.user.display_name}: {self.content[:50]}'


class SpotifyTopTrack(models.Model):
    user = models.ForeignKey('SpotifyUser', on_delete=models.CASCADE, related_name='spotify_top_tracks')
    spotify_track_id = models.CharField(max_length=100)
    track_name = models.CharField(max_length=200)
    artist_name = models.CharField(max_length=200)
    album_name = models.CharField(max_length=200, blank=True)
    preview_url = models.URLField(blank=True, null=True)
    external_url = models.URLField(blank=True)
    image_url = models.URLField(blank=True, null=True)
    popularity = models.IntegerField(default=0)
    rank = models.IntegerField()  # 1-5 for top 5
    last_updated = models.DateTimeField(default=timezone.now)
    
    class Meta:
        unique_together = ['user', 'rank']
        ordering = ['rank']
    
    def __str__(self):
        return f'{self.user.display_name} - #{self.rank}: {self.track_name} by {self.artist_name}'


class SpotifyTopArtist(models.Model):
    user = models.ForeignKey('SpotifyUser', on_delete=models.CASCADE, related_name='spotify_top_artists')
    spotify_artist_id = models.CharField(max_length=100)
    artist_name = models.CharField(max_length=200)
    genres = models.TextField(blank=True)  # JSON array of genres
    image_url = models.URLField(blank=True, null=True)
    external_url = models.URLField(blank=True)
    popularity = models.IntegerField(default=0)
    followers = models.IntegerField(default=0)
    rank = models.IntegerField()  # 1-5 for top 5
    last_updated = models.DateTimeField(default=timezone.now)
    
    class Meta:
        unique_together = ['user', 'rank']
        ordering = ['rank']
    
    def __str__(self):
        return f'{self.user.display_name} - #{self.rank}: {self.artist_name}'


class SpotifyTopGenre(models.Model):
    user = models.ForeignKey('SpotifyUser', on_delete=models.CASCADE, related_name='spotify_top_genres')
    genre_name = models.CharField(max_length=100)
    frequency = models.IntegerField(default=1)  # How many times this genre appears in user's top artists
    rank = models.IntegerField()  # 1-5 for top 5
    last_updated = models.DateTimeField(default=timezone.now)
    
    class Meta:
        unique_together = ['user', 'rank']
        ordering = ['rank']
    
    def __str__(self):
        return f'{self.user.display_name} - #{self.rank}: {self.genre_name} ({self.frequency} artists)'


class SharedMusic(models.Model):
    """Model to track when users share their top tracks in chat rooms"""
    user = models.ForeignKey('SpotifyUser', on_delete=models.CASCADE, related_name='shared_music')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='shared_music')
    shared_at = models.DateTimeField(default=timezone.now)
    message_content = models.TextField()  # JSON data of the shared tracks
    
    class Meta:
        ordering = ['-shared_at']
    
    def __str__(self):
        return f'{self.user.display_name} shared music in {self.room.display_name}'