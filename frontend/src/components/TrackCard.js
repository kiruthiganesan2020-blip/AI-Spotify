import React from 'react';

const TrackCard = ({ track, onFeedback, onPlay, isPlaying }) => {
  const duration = track.duration_ms
    ? `${Math.floor(track.duration_ms / 60000)}:${String(Math.floor((track.duration_ms % 60000) / 1000)).padStart(2, '0')}`
    : track.duration || '--:--';

  return (
    <div className="bg-spotify-gray rounded-lg p-4 hover:bg-spotify-hover transition-colors group cursor-pointer">
      <div className="relative mb-4">
        {track.album_art ? (
          <img
            src={track.album_art}
            alt={track.name}
            className="w-full aspect-square object-cover rounded-md shadow-lg"
          />
        ) : (
          <div className="flex aspect-square w-full items-center justify-center rounded-md bg-neutral-800 shadow-lg">
            <svg className="h-10 w-10 text-spotify-light" fill="currentColor" viewBox="0 0 24 24">
              <path d="M12 3v10.55A4 4 0 1 0 14 17V7h4V3h-6Z" />
            </svg>
          </div>
        )}
        <button
          onClick={() => onPlay && onPlay(track)}
          className={`absolute bottom-2 right-2 w-12 h-12 bg-spotify-green rounded-full flex items-center justify-center shadow-lg hover:scale-105 transform transition-all ${
            isPlaying ? 'opacity-100 ring-4 ring-spotify-green/30' : 'opacity-0 group-hover:opacity-100'
          }`}
          title={isPlaying ? 'Stop preview' : 'Play preview'}
        >
          <svg className="w-6 h-6 text-black" fill="currentColor" viewBox="0 0 24 24">
            {isPlaying ? <path d="M7 6h4v12H7V6Zm6 0h4v12h-4V6Z" /> : <path d="M8 5v14l11-7z" />}
          </svg>
        </button>
      </div>
      
      <div className="mb-1 flex items-center gap-2">
        <h3 className="min-w-0 flex-1 truncate font-semibold text-white">{track.name}</h3>
        {track.lyrics?.length > 0 && (
          <span className="shrink-0 rounded-full bg-spotify-green/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-spotify-active">
            Lyrics
          </span>
        )}
      </div>
      <p className="text-spotify-light text-sm truncate mb-3">
        {track.artists?.join(', ') || 'Unknown Artist'}
      </p>
      
      <div className="flex items-center justify-between">
        <div className="flex space-x-2">
          <button
            onClick={() => onFeedback && onFeedback(track.uri, 'positive')}
            className="text-spotify-light hover:text-spotify-green transition-colors"
            title="Like"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5" />
            </svg>
          </button>
          <button
            onClick={() => onFeedback && onFeedback(track.uri, 'negative')}
            className="text-spotify-light hover:text-red-500 transition-colors"
            title="Dislike"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 14H5.236a2 2 0 01-1.789-2.894l3.5-7A2 2 0 018.736 3h4.018c.163 0 .326.02.485.06L17 4m-7 10v5a2 2 0 002 2h.095c.5 0 .905-.405.905-.905 0-.714.211-1.412.608-2.006L17 13V4m-7 10h2m5-10h2a2 2 0 012 2v6a2 2 0 01-2 2h-2.5" />
            </svg>
          </button>
        </div>
        <span className="text-spotify-light text-xs">{duration}</span>
      </div>
    </div>
  );
};

export default TrackCard;
