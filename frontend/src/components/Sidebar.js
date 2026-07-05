import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

const Icon = ({ type }) => {
  const paths = {
    home: 'M3 11.5 12 4l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1v-8.5Z',
    search: 'm21 21-4.35-4.35M10.5 18a7.5 7.5 0 1 1 0-15 7.5 7.5 0 0 1 0 15Z',
    library: 'M4 5a2 2 0 0 1 2-2h2v18H6a2 2 0 0 1-2-2V5Zm6-2h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-8V3Z',
    playlist: 'M4 6h16M4 12h10M4 18h8m7-3v6m-3-3h6',
    artist: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7 9a7 7 0 0 1 14 0',
    album: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0-6a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z',
  };

  return (
    <svg className="h-5 w-5 shrink-0" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" d={paths[type]} />
    </svg>
  );
};

const Sidebar = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAuth();

  const menuItems = [
    { id: 'home', label: 'Home', icon: 'home', path: '/' },
    { id: 'search', label: 'Search', icon: 'search', path: '/search' },
    { id: 'library', label: 'Your Library', icon: 'library', path: '/library' },
  ];

  const libraryItems = [
    { id: 'playlists', label: 'Playlists', icon: 'playlist' },
    { id: 'artists', label: 'Artists', icon: 'artist' },
    { id: 'albums', label: 'Albums', icon: 'album' },
  ];

  return (
    <aside className="hidden h-screen w-64 flex-col bg-spotify-black p-2 lg:fixed lg:left-0 lg:top-0 lg:flex">
      <div className="mb-2 rounded-lg bg-spotify-gray p-4">
        <div className="flex items-center space-x-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-spotify-green">
            <span className="text-sm font-bold text-white">AI</span>
          </div>
          <span className="font-bold text-white">Spotify AI</span>
        </div>
      </div>

      <nav className="mb-2 rounded-lg bg-spotify-gray p-2">
        {menuItems.map((item) => (
          <button
            key={item.id}
            onClick={() => navigate(item.path)}
            className={`flex w-full items-center space-x-3 rounded-md px-4 py-3 text-left transition-colors ${
              location.pathname === item.path
                ? 'bg-spotify-hover text-white'
                : 'text-spotify-light hover:bg-spotify-hover hover:text-white'
            }`}
          >
            <Icon type={item.icon} />
            <span className="font-semibold">{item.label}</span>
          </button>
        ))}
      </nav>

      <div className="flex-1 overflow-y-auto rounded-lg bg-spotify-gray p-2">
        <div className="mb-2 flex items-center justify-between px-4 py-3">
          <div className="flex items-center space-x-2 text-white">
            <Icon type="library" />
            <span className="font-semibold">Your Library</span>
          </div>
          <button className="text-xl leading-none text-spotify-light hover:text-white" aria-label="Add library item">
            +
          </button>
        </div>

        {libraryItems.map((item) => (
          <button
            key={item.id}
            className="flex w-full items-center space-x-3 rounded-md px-4 py-2 text-left text-spotify-light transition-colors hover:bg-spotify-hover hover:text-white"
          >
            <Icon type={item.icon} />
            <span>{item.label}</span>
          </button>
        ))}
      </div>

      {user && (
        <div className="mt-2 rounded-lg bg-spotify-gray p-4">
          <div className="flex items-center space-x-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-spotify-green">
              <span className="text-sm font-bold text-white">{user.display_name?.[0] || 'U'}</span>
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-white">{user.display_name || 'User'}</p>
              <p className="truncate text-xs text-spotify-light">Connected listener</p>
            </div>
          </div>
        </div>
      )}
    </aside>
  );
};

export default Sidebar;
