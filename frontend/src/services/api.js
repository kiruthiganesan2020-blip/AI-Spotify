import axios from 'axios';

const normalizeApiBaseUrl = (url) => {
  const trimmed = (url || 'http://localhost:8001').replace(/\/$/, '');
  return trimmed.endsWith('/api/v1') ? trimmed : `${trimmed}/api/v1`;
};

const API_BASE_URL = normalizeApiBaseUrl(process.env.REACT_APP_API_URL);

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
    const response = await api.post('/auth/dev');
    return response.data;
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
    const response = await api.post('/chat/', {
      message,
      session_id: sessionId,
      spotify_access_token: spotifyToken,
    });
    return response.data;
  },
  getHistory: async (sessionId) => {
    const response = await api.get(`/chat/history/${sessionId}`);
    return response.data;
  },
  submitFeedback: async (sessionId, trackUri, feedbackType, reason) => {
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
    const response = await api.post('/playlists/', {
      name,
      track_uris: trackUris,
      description,
      tracks,
      spotify_access_token: spotifyAccessToken,
    });
    return response.data;
  },
};

export default api;
