# Architecture
## AI-Native Music Discovery Assistant for Spotify

### System Overview

The AI Music Discovery Agent is a conversational AI system that integrates with Spotify's platform to provide context-aware, intent-driven music recommendations. The architecture leverages Large Language Models (LLMs) for natural language understanding and reasoning, combined with Spotify's Web API for music retrieval and playlist management.

```
┌─────────────────────────────────────────────────────────────────┐
│                         User Interface                           │
│                      (Spotify Integration)                        │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API Gateway Layer                           │
│                   (Authentication & Routing)                      │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Conversation Orchestrator                       │
│              (Session Management & Context Tracking)              │
└────────────────────────┬────────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│   LLM Engine │  │  Intent      │  │ Recommendation│
│              │  │  Analyzer    │  │    Engine     │
└──────────────┘  └──────────────┘  └──────────────┘
        │                │                │
        └────────────────┼────────────────┘
                         ▼
              ┌──────────────────────┐
              │   Knowledge Base     │
              │ (Music Metadata &    │
              │  User Preferences)   │
              └──────────────────────┘
                         │
                         ▼
              ┌──────────────────────┐
              │  Spotify Web API     │
              └──────────────────────┘
```

---

### Core Components

#### 1. User Interface Layer
**Responsibility:** Provides conversational interface within Spotify ecosystem

**Components:**
- **Chat Widget/Modal:** Natural language input and response display
- **Quick Actions:** Pre-built prompts for common scenarios (studying, exercising, relaxing)
- **Playlist Preview:** Real-time preview of generated recommendations
- **Feedback Controls:** Thumbs up/down, skip, refine options

**Integration Points:**
- Spotify Web Playback SDK
- Spotify Embedded Player

---

#### 2. API Gateway Layer
**Responsibility:** Handle authentication, rate limiting, and request routing

**Components:**
- **Authentication Service:** OAuth 2.0 token management with Spotify
- **Rate Limiter:** Protect against API abuse
- **Request Router:** Direct requests to appropriate services
- **Response Formatter:** Standardize API responses

**Security:**
- JWT token validation
- API key management
- Request/response logging

---

#### 3. Conversation Orchestrator
**Responsibility:** Manage conversation state, context, and flow

**Components:**
- **Session Manager:** Track user conversation history and state
- **Context Store:** Maintain current mood, activity, and preferences
- **Dialogue Manager:** Determine next action based on conversation state
- **Memory Module:** Store long-term user preferences and feedback

**Data Structures:**
```json
{
  "session_id": "uuid",
  "user_id": "spotify_user_id",
  "conversation_history": [
    {
      "role": "user",
      "content": "I want calm music for studying",
      "timestamp": "2024-01-01T10:00:00Z"
    }
  ],
  "current_context": {
    "mood": "calm",
    "activity": "studying",
    "energy_level": "low",
    "familiarity_preference": "mixed",
    "genres": ["indie", "ambient"],
    "artists": ["coldplay"]
  },
  "feedback_history": []
}
```

---

#### 4. LLM Engine
**Responsibility:** Natural language understanding and generation

**Components:**
- **Prompt Builder:** Construct context-aware prompts for LLM
- **Response Parser:** Extract structured data from LLM responses
- **Few-Shot Manager:** Manage example prompts for consistent behavior
- **Model Selector:** Choose appropriate model based on task complexity

**LLM Capabilities:**
- Intent extraction (mood, activity, genre, artist preferences)
- Context inference from natural language
- Recommendation explanation generation
- Conversational response generation

**Prompt Strategy:**
```system
You are an AI music discovery assistant for Spotify. Your role is to:
1. Understand user's current context (mood, activity, preferences)
2. Extract music preferences from natural language
3. Provide clear explanations for recommendations
4. Ask clarifying questions when needed

Current context: {context}
User message: {user_message}
```

---

#### 5. Intent Analyzer
**Responsibility:** Parse and structure user intent from LLM output

**Components:**
- **Entity Extractor:** Identify genres, artists, moods, activities
- **Preference Parser:** Parse familiarity, energy, novelty preferences
- **Constraint Validator:** Ensure preferences are valid and achievable
- **Confidence Scorer:** Assess confidence in extracted intent

**Output Schema:**
```json
{
  "intent": {
    "primary_goal": "discover_new_music",
    "mood": "calm",
    "activity": "studying",
    "genres": ["indie", "ambient"],
    "artists": ["coldplay"],
    "energy_level": "low",
    "familiarity": "novel",
    "tempo_range": [60, 90],
    "duration": null
  },
  "confidence": 0.85,
  "clarification_needed": false
}
```

---

#### 6. Recommendation Engine
**Responsibility:** Generate music recommendations based on extracted intent

**Components:**
- **Query Builder:** Translate intent to Spotify API queries
- **Spotify Client:** Interface with Spotify Web API
- **Result Ranker:** Rank and filter recommendations based on context
- **Diversity Controller:** Balance familiarity and novelty
- **Explanation Generator:** Create human-readable explanations

**Spotify API Endpoints:**
- `GET /v1/recommendations` - Generate recommendations
- `GET /v1/search` - Search for tracks, artists, albums
- `GET /v1/audio-features` - Get audio features for tracks
- `POST /v1/users/{user_id}/playlists` - Create playlists
- `POST /v1/playlists/{playlist_id}/tracks` - Add tracks to playlist

**Recommendation Algorithm:**
1. Map intent to Spotify seed parameters (genres, artists, tracks)
2. Set audio feature targets (tempo, energy, valence, danceability)
3. Fetch recommendations from Spotify API
4. Apply diversity filters (novelty vs familiarity)
5. Rank results based on context match
6. Generate explanations using LLM

---

#### 7. Knowledge Base
**Responsibility:** Store and retrieve music metadata and user preferences

**Components:**
- **Genre Mapping:** Map user-described genres to Spotify genre seeds
- **Artist Database:** Cache artist information and similarities
- **User Profile Store:** Long-term user preferences and history
- **Feedback Database:** Track user feedback on recommendations

**Data Storage:**
- PostgreSQL for user profiles and feedback
- Redis for caching Spotify API responses
- Vector database (optional) for semantic search

---

### Data Flow

#### 1. User Request Flow
```
User Input → UI Layer → API Gateway → Conversation Orchestrator
→ LLM Engine → Intent Analyzer → Recommendation Engine
→ Spotify API → Response Formatter → UI Layer → User
```

#### 2. Feedback Loop Flow
```
User Feedback → UI Layer → API Gateway → Conversation Orchestrator
→ Feedback Database → Context Update → Recommendation Engine
→ Improved Recommendations
```

#### 3. Playlist Creation Flow
```
User Approval → UI Layer → API Gateway → Recommendation Engine
→ Spotify API (Create Playlist) → Spotify API (Add Tracks)
→ Confirmation → UI Layer
```

---

### Technology Stack

#### Backend Services
- **Language:** Python 3.11+
- **Framework:** FastAPI (async web framework)
- **LLM Integration:** OpenAI API / Anthropic API / Azure OpenAI
- **Database:** PostgreSQL 15+
- **Cache:** Redis 7+
- **Message Queue:** RabbitMQ / Redis Pub/Sub

#### Frontend Integration
- **Platform:** Spotify Web SDK
- **UI Framework:** React / Vue.js (embedded in Spotify)
- **State Management:** Redux / Pinia
- **Styling:** Tailwind CSS / Spotify Design System

#### DevOps & Infrastructure
- **Containerization:** Docker
- **Orchestration:** Kubernetes
- **CI/CD:** GitHub Actions
- **Monitoring:** Prometheus + Grafana
- **Logging:** ELK Stack

#### External APIs
- **Spotify Web API:** Music data and playback
- **OpenAI API / Anthropic API:** LLM capabilities
- **OAuth 2.0:** Spotify authentication

---

### Security & Privacy

#### Authentication & Authorization
- **OAuth 2.0:** Spotify user authentication
- **Scope Limitation:** Request minimum required scopes
- **Token Management:** Secure token storage and refresh
- **Session Security:** JWT with short expiration

#### Data Privacy
- **User Consent:** Explicit consent for data collection
- **Data Minimization:** Collect only necessary data
- **Anonymization:** Anonymize usage analytics
- **Right to Deletion:** Implement user data deletion

#### API Security
- **Rate Limiting:** Prevent API abuse
- **Input Validation:** Sanitize all user inputs
- **Output Encoding:** Prevent injection attacks
- **CORS Configuration:** Restrict cross-origin requests

#### LLM Security
- **Prompt Injection Prevention:** Validate and sanitize prompts
- **PII Filtering:** Remove personal information from LLM inputs
- **Output Filtering:** Validate LLM outputs before display
- **Model Access Control:** Restrict API key access

---

### Scalability Considerations

#### Horizontal Scaling
- Stateless API services for easy scaling
- Load balancing across multiple instances
- Database connection pooling
- Caching layer to reduce API calls

#### Performance Optimization
- Async I/O for concurrent request handling
- Response caching for common queries
- Batch API calls to Spotify
- CDN for static assets

#### Monitoring & Alerting
- API response time monitoring
- Error rate tracking
- LLM token usage monitoring
- Spotify API quota monitoring

---

### Deployment Architecture

#### Development Environment
```
Local Development → Docker Compose
- FastAPI backend
- PostgreSQL
- Redis
- Mock Spotify API
```

#### Staging Environment
```
Kubernetes Cluster
- Multiple service replicas
- Spotify API integration
- LLM API integration
- Monitoring stack
```

#### Production Environment
```
Cloud Infrastructure (AWS/GCP/Azure)
- Auto-scaling Kubernetes cluster
- Managed PostgreSQL
- Managed Redis
- CDN
- Load balancer
- DDoS protection
```

---

### Integration with Spotify

#### Spotify Web SDK Integration
```javascript
// Initialize Spotify player
const player = new Spotify.Player({
  name: 'AI Music Discovery',
  getOAuthToken: callback => { callback(token); }
});

// Handle playback
player.addListener('ready', ({ device_id }) => {
  console.log('Ready with Device ID', device_id);
});

// Play recommended tracks
async function playTracks(trackUris) {
  await fetch(`https://api.spotify.com/v1/me/player/play?device_id=${deviceId}`, {
    method: 'PUT',
    body: JSON.stringify({ uris: trackUris }),
    headers: { Authorization: `Bearer ${token}` }
  });
}
```

#### Web API Integration Points
- **User Profile:** Get user data and preferences
- **Search:** Find tracks, artists, albums
- **Recommendations:** Generate personalized recommendations
- **Playlists:** Create and manage playlists
- **Player Control:** Control playback on user devices

---

### Future Enhancements

#### Phase 2 Features
- **Voice Input:** Speech-to-text for hands-free interaction
- **Multi-turn Refinement:** Complex conversational flows
- **Collaborative Playlists:** Group discovery sessions
- **Social Sharing:** Share AI-generated playlists

#### Phase 3 Features
- **Real-time Context Detection:** Detect activity from device sensors
- **Emotion Recognition:** Analyze facial expression or voice tone
- **Cross-platform Integration:** Apple Music, YouTube Music
- **Advanced Analytics:** Detailed discovery insights

---

### Appendix: API Endpoints

#### Internal API Endpoints

**POST /api/v1/chat**
- Send user message to AI assistant
- Request: `{ "message": "string", "session_id": "uuid" }`
- Response: `{ "reply": "string", "recommendations": [], "context": {} }`

**GET /api/v1/session/{session_id}**
- Retrieve conversation session
- Response: `{ "session_id": "uuid", "history": [], "context": {} }`

**POST /api/v1/recommendations**
- Generate recommendations from intent
- Request: `{ "intent": {}, "limit": 20 }`
- Response: `{ "tracks": [], "explanations": [] }`

**POST /api/v1/playlists**
- Create playlist from recommendations
- Request: `{ "name": "string", "track_uris": [], "description": "string" }`
- Response: `{ "playlist_id": "string", "url": "string" }`

**POST /api/v1/feedback**
- Submit feedback on recommendations
- Request: `{ "track_uri": "string", "feedback": "positive|negative", "reason": "string" }`
- Response: `{ "success": true }`
