import React, { createContext, useContext, useState, useEffect } from 'react';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [spotifyToken, setSpotifyToken] = useState(null);
  const [spotifyRefreshToken, setSpotifyRefreshToken] = useState(null);

  useEffect(() => {
    // Check for stored tokens on mount
    const storedToken = localStorage.getItem('auth_token');
    const storedUser = localStorage.getItem('user');
    const storedSpotifyToken = localStorage.getItem('spotify_token');
    const storedSpotifyRefreshToken = localStorage.getItem('spotify_refresh_token');

    if (storedToken && storedUser) {
      try {
        setToken(storedToken);
        setUser(JSON.parse(storedUser));
        setIsAuthenticated(true);
      } catch {
        localStorage.removeItem('auth_token');
        localStorage.removeItem('user');
        localStorage.removeItem('spotify_token');
      }
    }
    if (storedSpotifyToken) {
      setSpotifyToken(storedSpotifyToken);
    }
    if (storedSpotifyRefreshToken) {
      setSpotifyRefreshToken(storedSpotifyRefreshToken);
    }
  }, []);

  const login = (authToken, userData, spotifyAccessToken, refreshToken) => {
    localStorage.setItem('auth_token', authToken);
    localStorage.setItem('user', JSON.stringify(userData));
    if (spotifyAccessToken) {
      localStorage.setItem('spotify_token', spotifyAccessToken);
      setSpotifyToken(spotifyAccessToken);
    }
    if (refreshToken) {
      localStorage.setItem('spotify_refresh_token', refreshToken);
      setSpotifyRefreshToken(refreshToken);
    }
    setToken(authToken);
    setUser(userData);
    setIsAuthenticated(true);
  };

  const logout = () => {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('user');
    localStorage.removeItem('spotify_token');
    localStorage.removeItem('spotify_refresh_token');
    setToken(null);
    setUser(null);
    setSpotifyToken(null);
    setSpotifyRefreshToken(null);
    setIsAuthenticated(false);
  };

  const updateSpotifyToken = (newToken) => {
    localStorage.setItem('spotify_token', newToken);
    setSpotifyToken(newToken);
  };

  return (
    <AuthContext.Provider
      value={{
        isAuthenticated,
        user,
        token,
        spotifyToken,
        spotifyRefreshToken,
        login,
        logout,
        updateSpotifyToken
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
