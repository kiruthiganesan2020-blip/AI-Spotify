import axios from 'axios';

const normalizeApiBaseUrl = (url) => {
  const trimmed = (url || 'http://localhost:8001').replace(/\/$/, '');
  return trimmed.endsWith('/api/v1') ? trimmed : `${trimmed}/api/v1`;
};

const API_BASE_URL = normalizeApiBaseUrl(process.env.REACT_APP_API_URL);
const STATIC_DEMO_ENABLED = process.env.REACT_APP_STATIC_DEMO === 'true';

const demoTracks = {
  study: [
    ['Midnight Focus', ['Luna Archive'], 'A calm instrumental pick for deep work and low-distraction flow.'],
    ['Soft Circuit', ['Northline'], 'Recommended because your prompt asks for steady energy without sharp edges.'],
    ['Page Light', ['Mira Vale'], 'A warm, minimal track for concentration and quiet momentum.'],
  ],
  workout: [
    ['Pulse Runner', ['Kinetic Room'], 'High-energy rhythm matched to movement, pace, and motivation.'],
    ['No Skip Set', ['Volt Avenue'], 'Built for a workout request with punchy tempo and bright intensity.'],
    ['Last Rep Lift', ['The Motion Lab'], 'Recommended to keep momentum up near the end of a session.'],
  ],
  relax: [
    ['Rain Window', ['Harbor Echo'], 'A softer recommendation for unwinding and lowering stimulation.'],
    ['Afterglow Drift', ['Nia Sol'], 'Recommended because your prompt suggests calm, breath, and emotional ease.'],
    ['Quiet Blue', ['Aster Field'], 'A spacious track for decompression and late-night listening.'],
  ],
  discovery: [
    ['Unknown Roads', ['Signal Bloom'], 'A discovery pick that balances familiar pop structure with new textures.'],
    ['New Weather', ['Glass Orchard'], 'Recommended to broaden taste without jumping too far from accessible sounds.'],
    ['Side B Feeling', ['Noon Static'], 'A slightly left-field track for exploratory listening.'],
  ],
};

const detectDemoProfile = (message = '') => {
  const text = message.toLowerCase();
  if (/(workout|gym|run|running|energy|energetic|pump)/.test(text)) return 'workout';
  if (/(relax|calm|sleep|unwind|sad|chill|peace)/.test(text)) return 'relax';
  if (/(discover|new|similar|taste|artist|indie)/.test(text)) return 'discovery';
  return 'study';
};

const buildStaticDemoResponse = (message, sessionId) => {
  const profile = detectDemoProfile(message);
  const tracks = demoTracks[profile].map(([name, artists, reason], index) => ({
    id: `static-${profile}-${index + 1}`,
    uri: `spotify:track:static-${profile}-${index + 1}`,
    name,
    artists,
    duration_ms: 180000 + index * 14000,
    reason,
    lyrics_notice: 'Static GitHub Pages demo lyrics',
    lyrics: [
      'Tell me the mood and I will tune the room',
      'A little signal through the static bloom',
      'We shape the sound around what you mean',
    ],
    lyrics_synced: [
      { time: 0, text: 'Tell me the mood and I will tune the room' },
      { time: 3, text: 'A little signal through the static bloom' },
      { time: 6, text: 'We shape the sound around what you mean' },
    ],
  }));

  return {
    session_id: sessionId || `static-session-${Date.now()}`,
    reply: `I matched your request to a ${profile} listening profile. This static demo shows what AI unlocks: it interprets intent, mood, and context instead of forcing you through genre filters.`,
    recommendations: tracks,
    clarification_needed: false,
    context: { mode: 'github-pages-static-demo', profile },
  };
};

const buildStaticDemoAuth = () => ({
  access_token: 'static-demo-token',
  token_type: 'bearer',
  user: {
    id: 'static-demo-user',
    display_name: 'Demo Listener',
    email: 'demo@example.local',
    country: 'IN',
    product: 'github-pages-demo',
  },
});

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle response errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('auth_token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  authenticateWithSpotify: async (code, redirectUri) => {
    const response = await api.post('/auth/spotify', { code, redirect_uri: redirectUri });
    return response.data;
  },
  authenticateForDevelopment: async () => {
    if (STATIC_DEMO_ENABLED) {
      return buildStaticDemoAuth();
    }

    try {
      const response = await api.post('/auth/dev');
      return response.data;
    } catch (error) {
      if (!error.response) {
        return buildStaticDemoAuth();
      }
      throw error;
    }
  },
  getCurrentUser: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  },
  refreshSpotifyToken: async (refreshToken) => {
    const response = await api.post('/auth/refresh', { refresh_token: refreshToken });
    return response.data;
  },
};

export const chatAPI = {
  sendMessage: async (message, sessionId, spotifyToken) => {
    if (STATIC_DEMO_ENABLED) {
      return buildStaticDemoResponse(message, sessionId);
    }

    try {
      const response = await api.post('/chat/', {
        message,
        session_id: sessionId,
        spotify_access_token: spotifyToken,
      });
      return response.data;
    } catch (error) {
      if (!error.response) {
        return buildStaticDemoResponse(message, sessionId);
      }
      throw error;
    }
  },
  getHistory: async (sessionId) => {
    const response = await api.get(`/chat/history/${sessionId}`);
    return response.data;
  },
  submitFeedback: async (sessionId, trackUri, feedbackType, reason) => {
    if (STATIC_DEMO_ENABLED) {
      return { status: 'recorded', session_id: sessionId, track_uri: trackUri, feedback_type: feedbackType };
    }

    const response = await api.post(`/chat/feedback/${sessionId}`, {
      track_uri: trackUri,
      feedback_type: feedbackType,
      reason,
    });
    return response.data;
  },
  refineRecommendations: async (sessionId, refinementRequest, spotifyToken) => {
    const response = await api.post(`/chat/refine/${sessionId}`, {
      refinement_request: refinementRequest,
      spotify_access_token: spotifyToken,
    });
    return response.data;
  },
};

export const recommendationsAPI = {
  getRecommendations: async (intent, limit = 20, spotifyToken) => {
    const response = await api.post('/recommendations/', {
      intent,
      limit,
      spotify_access_token: spotifyToken,
    });
    return response.data;
  },
};

export const playlistsAPI = {
  createPlaylist: async (name, trackUris, description, tracks = [], spotifyAccessToken) => {
    if (STATIC_DEMO_ENABLED) {
      return {
        playlist_id: `static-${Date.now()}`,
        name,
        description,
        track_count: trackUris.length,
        tracks,
        demo: true,
      };
    }

    try {
      const response = await api.post('/playlists/', {
        name,
        track_uris: trackUris,
        description,
        tracks,
        spotify_access_token: spotifyAccessToken,
      });
      return response.data;
    } catch (error) {
      if (!error.response) {
        return {
          playlist_id: `static-${Date.now()}`,
          name,
          description,
          track_count: trackUris.length,
          tracks,
          demo: true,
        };
      }
      throw error;
    }
  },
};

export default api;
