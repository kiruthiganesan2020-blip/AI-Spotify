import React, { useEffect, useRef, useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { chatAPI, playlistsAPI } from '../services/api';
import TrackCard from './TrackCard';

const quickActions = [
  { label: 'Studying', message: "I'm studying and need calm focus music" },
  { label: 'Working out', message: 'I need energetic music for working out' },
  { label: 'Relaxing', message: 'I want relaxing music to unwind' },
  { label: 'Discover new', message: 'Show me new artists similar to my taste' },
];

const Chat = () => {
  const { user, logout, spotifyToken } = useAuth();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [playlistStatus, setPlaylistStatus] = useState(null);
  const [nowPlaying, setNowPlaying] = useState(null);
  const [playerStatus, setPlayerStatus] = useState(null);
  const [audioSource, setAudioSource] = useState(null);
  const [currentTime, setCurrentTime] = useState(0);
  const messagesEndRef = useRef(null);
  const audioRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, recommendations]);

  useEffect(() => {
    return () => {
      stopPlayback();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!audioSource || !audioRef.current) return;

    audioRef.current.volume = 0.9;
    audioRef.current.play().catch(() => {
      setPlayerStatus('Tap play on the audio control to start playback.');
    });
  }, [audioSource]);

  const addMessage = (message) => {
    setMessages((prev) => [...prev, message]);
  };

  const handleSendMessage = async (event) => {
    event.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = input.trim();
    setInput('');
    addMessage({ role: 'user', content: userMessage });
    setLoading(true);

    try {
      const response = await chatAPI.sendMessage(userMessage, sessionId, spotifyToken);

      setSessionId(response.session_id);
      addMessage({ role: 'assistant', content: response.reply });

      if (response.recommendations?.length) {
        setRecommendations(response.recommendations);
        setPlaylistStatus(null);
      }

      if (response.clarification_needed) {
        addMessage({
          role: 'system',
          content: 'Add a little more detail so I can tune the recommendations.',
        });
      }
    } catch (error) {
      console.error('Error sending message:', error);
      addMessage({
        role: 'system',
        content: error.response?.data?.detail || 'Sorry, something went wrong. Please try again.',
      });
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (trackUri, feedbackType) => {
    if (!sessionId || !trackUri) return;

    try {
      await chatAPI.submitFeedback(sessionId, trackUri, feedbackType);
    } catch (error) {
      console.error('Error submitting feedback:', error);
    }
  };

  const clearLyricVoice = () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  };

  const stopPlayback = () => {
    clearLyricVoice();

    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }

    setNowPlaying(null);
    setAudioSource(null);
    setCurrentTime(0);
  };

  const getActiveLyricIndex = (lyrics = []) => {
    if (!lyrics.length) return -1;

    return lyrics.reduce((activeIndex, lyric, index) => (
      currentTime >= lyric.time ? index : activeIndex
    ), 0);
  };

  const createDemoPreviewUrl = (track) => {
    const sampleRate = 22050;
    const seconds = 8;
    const sampleCount = sampleRate * seconds;
    const channels = 1;
    const bitsPerSample = 16;
    const bytesPerSample = bitsPerSample / 8;
    const dataSize = sampleCount * channels * bytesPerSample;
    const buffer = new ArrayBuffer(44 + dataSize);
    const view = new DataView(buffer);
    const titleSeed = (track.name || 'demo preview')
      .split('')
      .reduce((sum, char) => sum + char.charCodeAt(0), 0);
    const base = 180 + (titleSeed % 160);
    const notes = [base, base * 1.25, base * 1.5, base * 1.12, base * 1.33, base * 1.68, base * 1.5, base * 1.25];

    const writeString = (offset, value) => {
      for (let index = 0; index < value.length; index += 1) {
        view.setUint8(offset + index, value.charCodeAt(index));
      }
    };

    writeString(0, 'RIFF');
    view.setUint32(4, 36 + dataSize, true);
    writeString(8, 'WAVE');
    writeString(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, channels, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * channels * bytesPerSample, true);
    view.setUint16(32, channels * bytesPerSample, true);
    view.setUint16(34, bitsPerSample, true);
    writeString(36, 'data');
    view.setUint32(40, dataSize, true);

    for (let sample = 0; sample < sampleCount; sample += 1) {
      const t = sample / sampleRate;
      const note = notes[Math.floor((t / seconds) * notes.length)];
      const beat = Math.sin(2 * Math.PI * 2.2 * t) > 0 ? 1 : 0.68;
      const envelope = Math.min(1, t * 8) * Math.min(1, (seconds - t) * 4);
      const tone =
        Math.sin(2 * Math.PI * note * t) * 0.48 +
        Math.sin(2 * Math.PI * note * 2 * t) * 0.18 +
        Math.sin(2 * Math.PI * (note / 2) * t) * 0.22;
      const value = Math.max(-1, Math.min(1, tone * envelope * beat * 0.55));
      view.setInt16(44 + sample * 2, value * 32767, true);
    }

    const bytes = new Uint8Array(buffer);
    let binary = '';
    for (let index = 0; index < bytes.length; index += 1) {
      binary += String.fromCharCode(bytes[index]);
    }

    return `data:audio/wav;base64,${window.btoa(binary)}`;
  };

  const handlePlay = async (track) => {
    if (nowPlaying?.id === track.id) {
      stopPlayback();
      setPlayerStatus(`Stopped: ${track.name}`);
      return;
    }

    stopPlayback();
    setNowPlaying(track);
    setCurrentTime(0);

    const source = track.preview_url || track.lyrics_audio_url || createDemoPreviewUrl(track);
    const isMixedLyricAudio = !track.preview_url && Boolean(track.lyrics_audio_url);
    setAudioSource(source);
    setPlayerStatus(`${isMixedLyricAudio ? 'Playing synced lyric mix' : track.preview_url ? 'Playing preview' : 'Playing demo audio'}: ${track.name}`);

    if (audioRef.current) {
      audioRef.current.src = source;
      audioRef.current.currentTime = 0;
      audioRef.current.volume = 0.9;
      audioRef.current.play().catch(() => {
        setPlayerStatus('Tap play on the audio control to start playback.');
      });
    }
  };

  const handleCreatePlaylist = async () => {
    const trackUris = recommendations.map((track) => track.uri).filter(Boolean);

    if (!trackUris.length) {
      setPlaylistStatus({ type: 'error', message: 'No Spotify track URIs are available yet.' });
      return;
    }

    try {
      setPlaylistStatus({ type: 'loading', message: 'Creating playlist...' });
      const playlist = await playlistsAPI.createPlaylist(
        'AI Spotify Discovery',
        trackUris,
        'Generated by AI Spotify Discovery',
        recommendations,
        spotifyToken
      );
      setPlaylistStatus({
        type: 'success',
        message: playlist.demo
          ? `Created demo playlist "${playlist.name}" with ${playlist.track_count} tracks.`
          : `Created "${playlist.name}".`,
        url: playlist.url,
        tracks: playlist.tracks || [],
      });
    } catch (error) {
      console.error('Error creating playlist:', error);
      setPlaylistStatus({
        type: 'error',
        message: error.response?.data?.detail || 'Could not create the playlist yet.',
      });
    }
  };

  return (
    <main className="min-h-screen w-full bg-spotify-dark lg:ml-64">
      <header className="sticky top-0 z-10 border-b border-spotify-gray bg-spotify-dark/95 px-4 py-4 backdrop-blur-sm sm:px-8">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-spotify-green lg:hidden">
              <span className="text-sm font-bold text-black">AI</span>
            </div>
            <span className="font-semibold text-white lg:hidden">Spotify AI</span>
          </div>
          <div className="flex items-center space-x-4">
            <button className="hidden font-semibold text-spotify-light hover:text-white sm:inline">
              Music Discovery
            </button>
            <button
              onClick={logout}
              className="flex h-9 w-9 items-center justify-center rounded-full bg-spotify-gray transition-colors hover:bg-spotify-hover"
              aria-label="Log out"
            >
              <span className="text-sm font-bold text-white">{user?.display_name?.[0] || 'U'}</span>
            </button>
          </div>
        </div>
      </header>

      <div className="flex flex-col xl:flex-row">
        <section className="flex-1 p-4 sm:p-8">
          <div className="mx-auto max-w-3xl">
            <h1 className="mb-2 text-3xl font-bold text-white">AI Music Discovery</h1>
            <p className="mb-8 text-spotify-light">
              Ask for music by mood, activity, genre, artist, or the feeling you want.
            </p>

            <div className="mb-6 min-h-[420px] max-h-[620px] overflow-y-auto rounded-lg bg-spotify-gray p-4 shadow-player sm:p-6">
              {messages.length === 0 && (
                <div className="flex h-full flex-col items-center justify-center py-12 text-center">
                  <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-spotify-green">
                    <svg className="h-8 w-8 text-black" fill="currentColor" viewBox="0 0 24 24">
                      <path d="M12 3v10.55A4 4 0 1 0 14 17V7h4V3h-6Z" />
                    </svg>
                  </div>
                  <h2 className="mb-4 text-2xl font-bold text-white">Discover Music Through Conversation</h2>
                  <p className="mb-8 max-w-md text-spotify-light">
                    Tell me what you are doing, how you feel, or what sound you want, and I will shape a set of tracks around it.
                  </p>
                  <div className="grid w-full max-w-lg grid-cols-1 gap-3 sm:grid-cols-2">
                    {quickActions.map((action) => (
                      <button
                        key={action.label}
                        onClick={() => setInput(action.message)}
                        className="rounded-full bg-spotify-hover px-6 py-4 font-semibold text-white transition-colors hover:bg-neutral-700"
                      >
                        {action.label}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {messages.map((message, index) => (
                <div key={`${message.role}-${index}`} className={`mb-4 ${message.role === 'user' ? 'text-right' : 'text-left'}`}>
                  <div
                    className={`inline-block max-w-[85%] rounded-lg px-4 py-3 ${
                      message.role === 'user'
                        ? 'bg-spotify-green text-black'
                        : message.role === 'system'
                        ? 'bg-yellow-500/15 text-yellow-100'
                        : 'bg-spotify-hover text-white'
                    }`}
                  >
                    {message.content}
                  </div>
                </div>
              ))}

              {loading && (
                <div className="mb-4 text-left">
                  <div className="inline-block rounded-lg bg-spotify-hover px-4 py-3">
                    <div className="flex space-x-2">
                      <div className="h-2 w-2 animate-bounce rounded-full bg-spotify-green" />
                      <div className="h-2 w-2 animate-bounce rounded-full bg-spotify-green [animation-delay:120ms]" />
                      <div className="h-2 w-2 animate-bounce rounded-full bg-spotify-green [animation-delay:240ms]" />
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            <form onSubmit={handleSendMessage} className="flex flex-col gap-3 sm:flex-row">
              <input
                type="text"
                value={input}
                onChange={(event) => setInput(event.target.value)}
                placeholder="Tell me what kind of music you are looking for..."
                className="min-w-0 flex-1 rounded-full bg-spotify-gray px-6 py-4 text-white placeholder-spotify-light focus:outline-none focus:ring-2 focus:ring-spotify-green"
                disabled={loading}
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="rounded-full bg-spotify-green px-8 py-4 font-semibold text-black transition-colors hover:bg-spotify-active disabled:cursor-not-allowed disabled:bg-spotify-gray disabled:text-spotify-light"
              >
                Send
              </button>
            </form>

            <audio
              ref={audioRef}
              src={audioSource || undefined}
              controls
              className={audioSource ? 'mt-4 w-full' : 'hidden'}
              onTimeUpdate={(event) => setCurrentTime(event.currentTarget.currentTime)}
              onPause={() => {
                if (!audioRef.current?.ended) {
                  clearLyricVoice();
                }
              }}
              onEnded={() => {
                clearLyricVoice();
                setPlayerStatus(nowPlaying ? `Finished preview: ${nowPlaying.name}` : 'Finished preview');
                setNowPlaying(null);
                setAudioSource(null);
                setCurrentTime(0);
              }}
            />

            {playerStatus && (
              <div className="mt-4 rounded-lg bg-spotify-gray px-4 py-3 text-sm text-spotify-light">
                <div className="mb-3 flex items-center justify-between gap-4">
                  <span className="truncate">{playerStatus}</span>
                  {nowPlaying && (
                    <button
                      onClick={stopPlayback}
                      className="rounded-full bg-spotify-hover px-3 py-1 font-semibold text-white hover:bg-neutral-700"
                    >
                      Stop
                    </button>
                  )}
                </div>
                {nowPlaying && (
                  <div className="mt-4 rounded-md bg-black/20 p-3">
                    <div className="mb-2 flex items-center justify-between gap-3">
                      <h3 className="text-sm font-semibold text-white">Lyrics</h3>
                      {nowPlaying.lyrics_notice && (
                        <span className="text-right text-[11px] text-spotify-light">{nowPlaying.lyrics_notice}</span>
                      )}
                    </div>
                    {nowPlaying.lyrics_synced?.length ? (
                      <div className="space-y-1">
                        {nowPlaying.lyrics_synced.map((lyric, index) => {
                          const activeLyricIndex = getActiveLyricIndex(nowPlaying.lyrics_synced);

                          return (
                            <p
                              key={`${lyric.time}-${lyric.text}`}
                              className={`rounded px-2 py-1 transition-colors ${
                                index === activeLyricIndex
                                  ? 'bg-spotify-green/20 text-spotify-active'
                                  : 'text-spotify-light'
                              }`}
                            >
                              {lyric.text}
                            </p>
                          );
                        })}
                      </div>
                    ) : nowPlaying.lyrics?.length ? (
                      <div className="space-y-1 text-spotify-light">
                        {nowPlaying.lyrics.map((line) => (
                          <p key={line}>{line}</p>
                        ))}
                      </div>
                    ) : (
                      <p className="text-spotify-light">Lyrics unavailable for this track.</p>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </section>

        {recommendations.length > 0 && (
          <aside className="border-t border-spotify-gray bg-spotify-dark p-4 sm:p-6 xl:h-[calc(100vh-73px)] xl:w-[28rem] xl:overflow-y-auto xl:border-l xl:border-t-0">
            <div className="mb-6 flex items-center justify-between gap-4">
              <h2 className="text-2xl font-bold text-white">Recommendations</h2>
              <button
                onClick={handleCreatePlaylist}
                disabled={playlistStatus?.type === 'loading'}
                className="rounded-full bg-spotify-green px-4 py-2 text-sm font-semibold text-black transition-colors hover:bg-spotify-active disabled:cursor-not-allowed disabled:bg-spotify-gray disabled:text-spotify-light"
              >
                Create Playlist
              </button>
            </div>

            {playlistStatus && (
              <div
                className={`mb-4 rounded-md px-4 py-3 text-sm ${
                  playlistStatus.type === 'success'
                    ? 'bg-spotify-green/15 text-spotify-active'
                    : playlistStatus.type === 'error'
                    ? 'bg-red-500/15 text-red-200'
                    : 'bg-white/10 text-spotify-light'
                }`}
              >
                {playlistStatus.url ? (
                  <a className="underline" href={playlistStatus.url} target="_blank" rel="noreferrer">
                    {playlistStatus.message}
                  </a>
                ) : (
                  playlistStatus.message
                )}
                {playlistStatus.tracks?.length > 0 && (
                  <div className="mt-3 space-y-1 text-xs text-spotify-light">
                    {playlistStatus.tracks.slice(0, 4).map((track) => (
                      <div key={track.id || track.uri || track.name}>
                        {track.name} - {track.artists?.join(', ') || 'Unknown Artist'}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {recommendations.map((track) => (
                <TrackCard
                  key={track.id || track.uri || track.name}
                  track={track}
                  onFeedback={handleFeedback}
                  onPlay={handlePlay}
                  isPlaying={nowPlaying?.id === track.id}
                />
              ))}
            </div>
          </aside>
        )}
      </div>
    </main>
  );
};

export default Chat;
