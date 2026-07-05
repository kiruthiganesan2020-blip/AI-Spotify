# AI Spotify Discovery

AI Spotify Discovery is a full-stack conversational music discovery app. Users describe a mood, activity, genre, artist, or listening goal, and the app returns tailored recommendations, playlist creation, synced lyrics, and locally generated demo preview audio.

The local demo mode is designed to work even without Spotify, database, Redis, or LLM credentials, so the product can be reviewed quickly. With credentials configured, the backend is structured for Spotify OAuth, Spotify recommendation data, and LLM-powered intent analysis.

## Highlights

- Natural-language music discovery through a chat interface.
- FastAPI backend with JWT auth, Spotify OAuth endpoints, recommendation endpoints, playlist endpoints, and analytics endpoints.
- React + Tailwind frontend with demo login, chat, recommendation cards, playlist creation, audio playback, and synced lyrics.
- Local demo recommendation engine with mood/activity profiles.
- Backend-generated mixed WAV previews that combine an instrumental bed and melodic vocal guide into one audio file.
- Production-oriented structure: config validation, API versioning, service modules, Docker Compose, and health checks.

## Screenshots

Add screenshots here before submitting or deploying:

```text
docs/screenshots/login.png
docs/screenshots/chat-demo.png
docs/screenshots/recommendations.png
docs/screenshots/lyrics-player.png
```

Suggested captures:

- Login screen with Spotify/demo mode.
- Chat prompt and AI response.
- Recommendation sidebar with lyric badges.
- Audio player with synced lyrics.
- Created playlist confirmation.

## Demo Video

Add a short demo video here:

```text
docs/demo/ai-spotify-discovery-demo.mp4
```

Recommended flow:

1. Open `http://localhost:3000/`.
2. Continue in demo mode.
3. Ask: `Create relaxing music with lyrics audio`.
4. Play a recommended track.
5. Show synced lyrics and playlist creation.

## Architecture

```text
React UI
  -> Axios API client
  -> FastAPI /api/v1
      -> Auth endpoints
      -> Chat orchestration
      -> Demo recommendation profiles
      -> Spotify services, when configured
      -> LLM intent analyzer, when configured
      -> Playlist and analytics services
```

### Backend Flow

1. User sends a chat message.
2. Backend authenticates the JWT.
3. In demo mode, the message is mapped to a profile such as `study`, `workout`, `relax`, `sad`, `happy`, `party`, `indie`, or `default`.
4. The backend returns track metadata, synced lyric lines, and a mixed WAV preview.
5. In non-demo mode, the service path is structured to analyze intent with an LLM, map music entities to Spotify-compatible seeds, fetch recommendations, and refine results from feedback.

### Frontend Flow

1. User logs in through Spotify OAuth or demo mode.
2. Chat sends messages to `/api/v1/chat/`.
3. Recommendation cards render track metadata and lyric badges.
4. The player uses a single audio source per track.
5. Synced lyric lines highlight based on the audio element time.
6. Playlist creation posts selected track URIs and demo track metadata to `/api/v1/playlists/`.

## Tech Stack

### Backend

- Python
- FastAPI
- Uvicorn
- Pydantic settings
- SQLAlchemy async support
- JWT auth with `python-jose`
- Optional Redis cache
- Optional Spotify API integration
- Optional Gemini, OpenAI, or Anthropic LLM integration

### Frontend

- React 18
- React Router
- Axios
- Tailwind CSS
- Create React App

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/
│   │   ├── core/
│   │   ├── llm/
│   │   ├── models/
│   │   └── services/
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── contexts/
│   │   └── services/
│   ├── package.json
│   ├── postcss.config.js
│   └── tailwind.config.js
├── Architecture.md
├── Implementation.md
├── Problem Statement.md
├── docker-compose.yml
└── README.md
```

## Environment Variables

Copy the example file:

```powershell
copy .env.example .env
```

Core settings:

```env
SECRET_KEY=change_me
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ENVIRONMENT=development
DEBUG=true
FRONTEND_URL=http://localhost:3000
```

Spotify settings:

```env
SPOTIFY_CLIENT_ID=your_spotify_client_id
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret
SPOTIFY_REDIRECT_URI=http://localhost:3000/callback
SPOTIFY_API_BASE_URL=https://api.spotify.com/v1
SPOTIFY_ACCOUNTS_URL=https://accounts.spotify.com
```

LLM settings:

```env
GEMINI_API_KEY=your_gemini_api_key
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
LLM_MODEL=gemini-1.5-pro
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=500
```

Infrastructure settings:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ai_spotify
REDIS_URL=redis://localhost:6379/0
RATE_LIMIT_PER_MINUTE=60
```

In development, missing database, Redis, Spotify, or LLM credentials are tolerated so demo mode can still run.

## Spotify OAuth Setup

1. Go to the Spotify Developer Dashboard.
2. Create an app.
3. Add this redirect URI:

```text
http://localhost:3000/callback
```

4. Copy the Client ID and Client Secret into `.env`.
5. Restart the backend.
6. Use **Continue with Spotify** from the login screen.

If credentials are missing, use **Continue in demo mode**.

## Local Setup

### Backend

```powershell
cd "C:\Users\kirut\Downloads\AI spotify\backend"
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Health check:

```text
http://localhost:8001/health
```

API docs:

```text
http://localhost:8001/docs
```

### Frontend

```powershell
cd "C:\Users\kirut\Downloads\AI spotify\frontend"
npm install
npm start
```

Open:

```text
http://localhost:3000/
```

The frontend defaults to:

```text
http://localhost:8001/api/v1
```

Override it with:

```env
REACT_APP_API_URL=http://localhost:8001
```

## Demo Mode

Demo mode exists so reviewers can use the product without external accounts or paid APIs.

It supports:

- Demo JWT auth.
- Mood/activity recommendation profiles.
- Generated track metadata.
- Synced original demo lyrics.
- Mixed WAV preview audio.
- Playlist creation response.
- Feedback actions.

Demo lyric text is original placeholder content and is not copied from real songs.

## API Endpoints

Base URL:

```text
http://localhost:8001/api/v1
```

### Auth

```http
POST /auth/dev
POST /auth/spotify
GET  /auth/me
POST /auth/refresh
```

Demo login:

```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8001/api/v1/auth/dev"
```

### Chat

```http
POST /chat/
GET  /chat/history/{session_id}
POST /chat/feedback/{session_id}
POST /chat/refine/{session_id}
```

Example chat request:

```json
{
  "message": "Create relaxing music with lyrics audio",
  "session_id": null,
  "spotify_access_token": null
}
```

Response includes:

```json
{
  "reply": "I softened the edges here...",
  "recommendations": [
    {
      "name": "Bloom",
      "artists": ["The Paper Kites"],
      "lyrics": ["Breathe it out as the evening bends"],
      "lyrics_synced": [{"time": 0, "text": "Breathe it out as the evening bends"}],
      "lyrics_audio": {"type": "mixed_wav"},
      "lyrics_audio_url": "data:audio/wav;base64,..."
    }
  ],
  "session_id": "..."
}
```

### Recommendations

```http
POST /recommendations/
```

### Playlists

```http
POST /playlists/
```

Example playlist request:

```json
{
  "name": "AI Spotify Discovery",
  "track_uris": ["spotify:track:demo-relax-1"],
  "description": "Generated by AI Spotify Discovery",
  "tracks": []
}
```

### Health

```http
GET /health/
GET /health/db
GET /health/redis
```

### Analytics

```http
GET  /analytics/discovery/{user_id}
GET  /analytics/behavior/{user_id}
GET  /analytics/recommendation-effectiveness/{user_id}
GET  /analytics/engagement/{user_id}
GET  /analytics/taste-evolution/{user_id}
POST /analytics/ab-test/create
GET  /analytics/ab-test/assign/{test_id}/{user_id}
POST /analytics/ab-test/conversion
GET  /analytics/ab-test/results/{test_id}
POST /analytics/ab-test/end/{test_id}
GET  /analytics/ab-test/context/{user_id}
```

## How Recommendations Work

### Demo Recommendation Logic

The demo path is deterministic enough for testing but varied enough to feel responsive:

1. User text is scanned for mood/activity keywords.
2. A profile is selected:
   - `study`
   - `workout`
   - `relax`
   - `sad`
   - `happy`
   - `party`
   - `indie`
   - `default`
3. A stable hash of the prompt rotates the profile track order.
4. Each track receives metadata, popularity, relevance score, original lyrics, synced lyric timestamps, and generated audio.
5. Audio is returned as a single mixed WAV data URL.

### LLM/Spotify Path

The non-demo path is structured around:

1. Prompt sanitization.
2. LLM intent extraction.
3. Mood, activity, genre, artist, energy, familiarity, and tempo parsing.
4. Entity mapping to Spotify seed genres, artists, tracks, and audio features.
5. Recommendation fetching and refinement.
6. Feedback capture for future ranking improvements.

## Generated Audio

Demo tracks use backend-generated audio because Spotify previews are not always available locally.

The current demo audio contains:

- Instrumental bed generated from the track name seed.
- Melodic vocal guide generated from the original demo lyrics.
- One mixed WAV source, so frontend playback is synchronized through a single `<audio>` element.

This is a product demo technique, not a replacement for licensed music generation or Spotify playback.

## Tests

Backend compile check:

```powershell
python -m compileall .\backend\app
```

Frontend production build:

```powershell
cd frontend
npm run build
```

Backend tests:

```powershell
cd backend
pytest
```

Frontend tests:

```powershell
cd frontend
npm test
```

## Deployment

See [PRODUCTION_READINESS.md](PRODUCTION_READINESS.md) for the launch checklist and phase status.

### Backend

Run with Uvicorn or a production ASGI process manager:

```powershell
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001
```

For production:

- Set `ENVIRONMENT=production`.
- Use a strong `SECRET_KEY`.
- Configure PostgreSQL and Redis.
- Configure Spotify OAuth credentials.
- Configure at least one LLM provider if AI intent extraction is required.
- Restrict CORS origins.
- Serve behind HTTPS.

Production Docker Compose template:

```powershell
docker compose -f docker-compose.prod.yml up --build
```

### Frontend

Build static assets:

```powershell
cd frontend
npm run build
```

Serve `frontend/build` with any static host.

For local static serving:

```powershell
cd frontend\build
python -m http.server 3000 --bind 127.0.0.1
```

## Known Limitations

- Demo audio is synthetic and intended for local product demonstration.
- Demo lyrics are original placeholders, not real song lyrics.
- Real Spotify playback requires Spotify credentials and user authorization.
- Real Spotify preview URLs are not guaranteed for every track.
- PostgreSQL and Redis are optional in development but required for a production-grade deployment.
- Analytics endpoints exist, but production analytics quality depends on persistent data and event instrumentation.
- The demo recommendation catalog is intentionally small.
- Phase 2 and Phase 3 roadmap items are not complete production features yet.

## Roadmap

- Add real screenshots and a demo video.
- Add automated backend endpoint tests.
- Add frontend component tests for login, chat, playback, and playlist creation.
- Add persistent playlist and feedback storage for demo mode.
- Add richer ranking and personalization from listening history.
- Add production deployment manifests.

## License

MIT License
