# Harmonizing - Real-time Music Chat Application

A modern Django web application for real-time chat with a focus on harmonizing users' music tastes. Built with Django Channels for WebSocket support, allowing users to communicate and share music in real-time.

## Features

- 🚀 **Real-time messaging** with WebSockets
- 🏠 **Shared chat rooms** for group conversations
- 📱 **Multi-device support** - access from anywhere
- 👥 **Online user status** and presence indicators
- ✍️ **Typing indicators** to see when someone is typing
- 🎨 **Modern, responsive UI** with Bootstrap 5
- 🔐 **User authentication** and registration
- 🏆 **Room management** (create, join, private rooms)
- 💬 **Message history** persistence
- 👤 **User profiles** with customizable avatar colors

## Technology Stack

- **Backend**: Django 5.2.6 with Django Channels
- **Real-time**: WebSockets with Redis channel layer
- **Frontend**: Bootstrap 5, vanilla JavaScript
- **Database**: SQLite (easily configurable to PostgreSQL/MySQL)
- **Deployment**: ASGI-ready for production

## Quick Start

### Prerequisites

- Python 3.8+
- Redis server (for WebSocket channel layer)

### Installation

1. **Clone or navigate to the project directory**:
   ```bash
   cd /home/keesephillips/harmonizing
   ```

2. **Install dependencies**:
   ```bash
   pip3 install -r requirements.txt
   ```

3. **Start Redis server** (required for WebSocket functionality):
   ```bash
   # On Ubuntu/Debian:
   sudo apt install redis-server
   sudo systemctl start redis-server
   
   # Or using Docker:
   docker run -d -p 6379:6379 redis:alpine
   ```

4. **Run migrations** (already done):
   ```bash
   python3 manage.py migrate
   ```

5. **Create a superuser** (optional, for admin access):
   ```bash
   python3 manage.py createsuperuser
   ```

6. **Start the development server**:
   ```bash
   python3 manage.py runserver
   ```

7. **Access the application**:
   - Open http://127.0.0.1:8000 in your browser
   - Register a new account or login
   - Start chatting in real-time!

## Usage

### For Users

1. **Home Page**: Visit the landing page to see features and get started
2. **Registration**: Create a new account with username and password
3. **Lobby**: Browse available chat rooms and see online users
4. **Chat Rooms**: 
   - Join existing rooms or create new ones
   - Send real-time messages
   - See typing indicators and online status
   - View message history
5. **Room Management**: Create public or private rooms with descriptions

### For Developers

#### Project Structure

```
harmonizing/
├── chat/                   # Main chat application
│   ├── models.py          # Database models (Room, Message, UserProfile)
│   ├── views.py           # Django views for HTTP requests
│   ├── consumers.py       # WebSocket consumers for real-time messaging
│   ├── routing.py         # WebSocket URL routing
│   ├── admin.py           # Django admin configuration
│   └── templates/         # HTML templates
├── harmonizing/       # Django project settings
│   ├── settings.py        # Main configuration
│   ├── asgi.py           # ASGI configuration for WebSockets
│   └── urls.py           # URL routing
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

#### Key Models

- **Room**: Chat rooms with members, privacy settings, and metadata
- **Message**: Individual chat messages linked to rooms and users
- **UserProfile**: Extended user information with online status and avatar colors

#### WebSocket Architecture

- Uses Django Channels for WebSocket support
- Redis as the channel layer for message passing
- Real-time features: messaging, typing indicators, user presence
- Automatic room joining and message persistence

## Spotify OAuth Setup

### 1. Create a Spotify App

1. Go to [Spotify for Developers](https://developer.spotify.com/dashboard/)
2. Log in with your Spotify account
3. Click "Create an App"
4. Fill in the details:
   - **App name**: Harmonizing Chat
   - **App description**: Real-time chat application with Spotify integration
   - **Redirect URI**: `https://harmonizing.net/callback/`
5. Save your app and note down the **Client ID** and **Client Secret**

### 2. Configure Spotify Credentials

#### Easy Setup (Recommended):
```bash
# Run the interactive setup script
./scripts/setup_spotify.sh

# Follow the prompts to enter your Spotify app credentials
# This will create a .env file with your credentials
# Then start the HTTPS server:
./scripts/start-daphne.sh
```

#### Manual Setup:
```bash
# Create a .env file from the example
cp env.example .env

# Edit .env file and add your Spotify credentials:
# SPOTIFY_CLIENT_ID=your_actual_client_id_here
# SPOTIFY_CLIENT_SECRET=your_actual_client_secret_here

# Start the HTTPS server
./scripts/start-daphne.sh
```

### 3. Start with HTTPS Support

Since Spotify requires HTTPS for OAuth callbacks, you MUST run the server with SSL:

#### Easy Start (Recommended):
```bash
# Use the provided startup script
./scripts/start-daphne.sh
```

#### Manual Start:
```bash
# Install required packages first
pip3 install Werkzeug pyOpenSSL

# Start with HTTPS
python3 manage.py runserver_plus --cert-file ssl/cert.pem --key-file ssl/key.pem 0.0.0.0:8000
```

**Access your site at**: `https://harmonizing.net`

**Important**: 
- Browsers will show a security warning for self-signed certificates
- Click "Advanced" → "Proceed to harmonizing.net (unsafe)" to continue
- Spotify OAuth will ONLY work with HTTPS, not HTTP

## Configuration

### Database

The application uses SQLite by default. To use PostgreSQL or MySQL:

1. Install the appropriate database adapter:
   ```bash
   pip install psycopg2-binary  # PostgreSQL
   # or
   pip install mysqlclient      # MySQL
   ```

2. Update `DATABASES` in `settings.py`:
   ```python
   DATABASES = {
       'default': {
           'ENGINE': 'django.db.backends.postgresql',
           'NAME': 'harmonizing',
           'USER': 'your_user',
           'PASSWORD': 'your_password',
           'HOST': 'localhost',
           'PORT': '5432',
       }
   }
   ```

### Redis Configuration

Update the Redis configuration in `settings.py` if needed:

```python
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            "hosts": [('your_redis_host', 6379)],
        },
    },
}
```

### Production Deployment

For production deployment:

1. Set `DEBUG = False` in settings.py
2. Configure `ALLOWED_HOSTS`
3. Use a production ASGI server like Daphne or Uvicorn
4. Set up a reverse proxy (nginx) for static files
5. Use a production database (PostgreSQL recommended)
6. Configure Redis for production use

Example with Daphne:
```bash
pip install daphne
daphne -b 0.0.0.0 -p 8000 harmonizing.asgi:application
```

## API Endpoints

- `/` - Landing page
- `/lobby/` - Chat room lobby
- `/room/<room_name>/` - Individual chat room
- `/create-room/` - Create new room
- `/register/` - User registration
- `/login/` - User login
- `/logout/` - User logout
- `/api/room/<room_name>/members/` - Get room members (JSON)

## WebSocket Endpoints

- `/ws/chat/<room_name>/` - WebSocket connection for real-time chat

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is open source and available under the MIT License.

## Support

For questions or issues:
- Check the Django and Django Channels documentation
- Ensure Redis is running for WebSocket functionality
- Verify all dependencies are installed correctly

## Demo

Try these quick actions:
1. Visit the home page
2. Register a new account
3. Go to the lobby and click "Join General Chat"
4. Open another browser/tab and register another user
5. See real-time messaging in action!

Enjoy real-time chatting with Harmonizing! 🚀
