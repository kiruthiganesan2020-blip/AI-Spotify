import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { authAPI } from '../services/api';

const Login = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const showDemoLogin = process.env.NODE_ENV !== 'production' || process.env.REACT_APP_STATIC_DEMO === 'true';

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get('code');

    if (code) {
      handleSpotifyCallback(code);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSpotifyLogin = () => {
    const clientId = process.env.REACT_APP_SPOTIFY_CLIENT_ID;
    if (!clientId) {
      setError('Spotify login is not configured locally. Use demo mode or set REACT_APP_SPOTIFY_CLIENT_ID.');
      return;
    }

    const redirectUri = `${window.location.origin}/login`;
    const scopes = [
      'user-read-private',
      'user-read-email',
      'playlist-modify-public',
      'playlist-modify-private',
      'user-library-read',
    ].join(' ');

    const authUrl = `https://accounts.spotify.com/authorize?client_id=${clientId}&response_type=code&redirect_uri=${encodeURIComponent(redirectUri)}&scope=${encodeURIComponent(scopes)}`;
    
    window.location.href = authUrl;
  };

  const handleSpotifyCallback = async (code) => {
    setLoading(true);
    setError(null);

    try {
      const redirectUri = `${window.location.origin}/login`;
      const data = await authAPI.authenticateWithSpotify(code, redirectUri);
      
      login(data.access_token, data.user, data.spotify_access_token, data.spotify_refresh_token);
      navigate('/');
    } catch (err) {
      setError('Failed to authenticate with Spotify. Please try again.');
      console.error('Authentication error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setLoading(true);
    setError(null);

    try {
      const data = await authAPI.authenticateForDevelopment();
      login(data.access_token, data.user, null);
      navigate('/');
    } catch (err) {
      setError('Demo login is available only when the backend is running in development mode.');
      console.error('Demo authentication error:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-spotify-black flex items-center justify-center p-8">
      <div className="max-w-md w-full">
        <div className="text-center mb-8">
          <div className="w-20 h-20 bg-spotify-green rounded-full flex items-center justify-center mx-auto mb-6">
            <span className="text-white font-bold text-3xl">AI</span>
          </div>
          <h1 className="text-5xl font-bold text-white mb-4">Music that listens back.</h1>
          <h2 className="text-2xl font-semibold text-spotify-light mb-6">
            Connect Spotify and discover tracks through conversation.
          </h2>
        </div>

        <div className="space-y-4">
          {error && (
            <div className="bg-red-500 bg-opacity-20 border border-red-500 text-red-500 px-4 py-3 rounded-lg">
              {error}
            </div>
          )}

          {loading ? (
            <div className="text-center py-8">
              <div className="inline-block animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-spotify-green"></div>
              <p className="mt-4 text-spotify-light">Authenticating with Spotify...</p>
            </div>
          ) : (
            <>
              <button
                onClick={handleSpotifyLogin}
                className="w-full flex items-center justify-center px-8 py-4 bg-spotify-green hover:bg-spotify-active text-black font-bold rounded-full transition-colors text-lg"
              >
                Continue with Spotify
              </button>
              {showDemoLogin && (
                <button
                  onClick={handleDemoLogin}
                  className="w-full flex items-center justify-center px-8 py-4 bg-spotify-gray hover:bg-spotify-hover text-white font-bold rounded-full transition-colors text-lg"
                >
                  Continue in demo mode
                </button>
              )}
            </>
          )}
        </div>

        <div className="text-center mt-8 text-spotify-light text-sm">
          <p>By continuing, you agree to our Terms of Service and Privacy Policy.</p>
        </div>
      </div>
    </div>
  );
};

export default Login;
