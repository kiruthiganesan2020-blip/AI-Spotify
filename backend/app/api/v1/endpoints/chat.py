from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from loguru import logger
from typing import Optional, List, Dict
from functools import lru_cache
import base64
import hashlib
import io
import math
import struct
import wave

from app.core.security import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.services.conversation_orchestrator import conversation_orchestrator
from app.services.session_manager import session_manager
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()


class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None
    spotify_access_token: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    recommendations: Optional[List[dict]] = None
    context: dict
    session_id: str
    clarification_needed: bool = False


DEMO_SESSIONS: Dict[str, List[dict]] = {}

DEMO_CATALOG = {
    "study": {
        "label": "calm focus",
        "reply": "I tuned this toward calm focus: soft textures, steady pacing, and very little vocal distraction.",
        "tracks": [
            ("Weightless", "Marconi Union", "8:08"),
            ("Avril 14th", "Aphex Twin", "2:05"),
            ("Near Light", "Olafur Arnalds", "3:28"),
            ("A Walk", "Tycho", "5:16"),
        ],
    },
    "workout": {
        "label": "high-energy workout",
        "reply": "I went for momentum: punchy drums, bright hooks, and tracks that should keep your pace up.",
        "tracks": [
            ("Titanium", "David Guetta, Sia", "4:05"),
            ("Can't Hold Us", "Macklemore & Ryan Lewis", "4:18"),
            ("Physical", "Dua Lipa", "3:13"),
            ("Power", "Kanye West", "4:52"),
        ],
    },
    "relax": {
        "label": "unwind mode",
        "reply": "I softened the edges here: warm vocals, slower grooves, and songs that feel easy to sink into.",
        "tracks": [
            ("Space Song", "Beach House", "5:20"),
            ("Cherry Wine", "Hozier", "4:00"),
            ("Sunset Lover", "Petit Biscuit", "3:58"),
            ("Bloom", "The Paper Kites", "3:30"),
        ],
    },
    "sad": {
        "label": "melancholy comfort",
        "reply": "I leaned into catharsis without making it too heavy: reflective songs with a little warmth underneath.",
        "tracks": [
            ("The Night We Met", "Lord Huron", "3:28"),
            ("Skinny Love", "Bon Iver", "3:58"),
            ("Liability", "Lorde", "2:52"),
            ("Fourth of July", "Sufjan Stevens", "4:39"),
        ],
    },
    "happy": {
        "label": "bright feel-good",
        "reply": "This is a brighter set: upbeat, easy to sing along with, and built for a quick mood lift.",
        "tracks": [
            ("Good as Hell", "Lizzo", "2:39"),
            ("Walking on a Dream", "Empire of the Sun", "3:18"),
            ("Electric Feel", "MGMT", "3:49"),
            ("Golden", "Harry Styles", "3:29"),
        ],
    },
    "party": {
        "label": "party starter",
        "reply": "I picked crowd-friendly tracks with a dance pulse and enough familiarity to get people moving.",
        "tracks": [
            ("Levitating", "Dua Lipa", "3:23"),
            ("One More Time", "Daft Punk", "5:20"),
            ("Uptown Funk", "Mark Ronson, Bruno Mars", "4:30"),
            ("Blinding Lights", "The Weeknd", "3:20"),
        ],
    },
    "indie": {
        "label": "indie discovery",
        "reply": "I steered this toward indie discovery: melodic, slightly off-center, and not too polished.",
        "tracks": [
            ("The Less I Know The Better", "Tame Impala", "3:36"),
            ("Motion Sickness", "Phoebe Bridgers", "3:49"),
            ("Young Folks", "Peter Bjorn and John", "4:38"),
            ("Sweet Disposition", "The Temper Trap", "3:54"),
        ],
    },
    "default": {
        "label": "balanced discovery",
        "reply": "I made a balanced demo mix from your prompt: a little familiar, a little exploratory, and easy to refine.",
        "tracks": [
            ("Midnight City", "M83", "4:03"),
            ("Dog Days Are Over", "Florence + The Machine", "4:12"),
            ("1901", "Phoenix", "3:13"),
            ("Dreams", "Fleetwood Mac", "4:17"),
        ],
    },
}


DEMO_LYRICS = {
    "study": [
        "Quiet keys keep time with the page",
        "Soft light holds the room in place",
        "Every thought finds a slower lane",
        "Focus hums like gentle rain",
    ],
    "workout": [
        "Step hits hard and the lights turn bright",
        "Heart keeps climbing with every stride",
        "Hands up now, let the rhythm ride",
        "Push one more through the fire inside",
    ],
    "relax": [
        "Breathe it out as the evening bends",
        "Warm notes fall where the day begins to end",
        "Let the noise drift out of view",
        "A little calm comes back to you",
    ],
    "sad": [
        "Low clouds move across the moon",
        "Old echoes fade in an empty room",
        "Hold on softly through the blue",
        "Morning still remembers you",
    ],
    "happy": [
        "Sun on the street and a brighter sound",
        "Feet feel light when the beat comes round",
        "Sing it out till the windows glow",
        "Good days start when you let them show",
    ],
    "party": [
        "Bassline jumps and the floor wakes up",
        "Neon sparks in a paper cup",
        "Everybody moves when the chorus lands",
        "Turn tonight into open hands",
    ],
    "indie": [
        "New chords bloom from a borrowed amp",
        "Sidewalk dreams under bedroom lamps",
        "Strange little hooks in a midnight town",
        "Find your sound when the map breaks down",
    ],
    "default": [
        "Turn the dial till the feeling fits",
        "Old favorites meet new little hits",
        "Follow the spark where the speakers glow",
        "This is the start of somewhere to go",
    ],
}


def _build_instrument_bed(track_name: str, sample_count: int, sample_rate: int) -> List[float]:
    title_seed = sum(ord(char) for char in (track_name or "demo preview"))
    base = 180 + (title_seed % 160)
    notes = [base, base * 1.25, base * 1.5, base * 1.12, base * 1.33, base * 1.68, base * 1.5, base * 1.25]
    duration = sample_count / sample_rate
    bed = []

    for sample in range(sample_count):
        t = sample / sample_rate
        note = notes[min(len(notes) - 1, int((t / duration) * len(notes)))]
        beat = 1 if math.sin(2 * math.pi * 2.2 * t) > 0 else 0.68
        envelope = min(1, t * 8) * min(1, (duration - t) * 4)
        tone = (
            math.sin(2 * math.pi * note * t) * 0.42
            + math.sin(2 * math.pi * note * 2 * t) * 0.12
            + math.sin(2 * math.pi * (note / 2) * t) * 0.18
        )
        bed.append(tone * envelope * beat)

    return bed


def _build_melodic_vocal(lyrics: List[str], sample_count: int, sample_rate: int, seed: int) -> List[float]:
    vocal = [0.0] * sample_count
    scale = [0, 2, 4, 7, 9, 12]
    root = 220 + (seed % 5) * 18
    line_window = 1.75

    for line_index, line in enumerate(lyrics):
        words = [word for word in line.split() if word]
        syllable_count = max(4, min(9, len(words) + 1))
        line_start = line_index * 2.0
        note_duration = line_window / syllable_count

        for note_index in range(syllable_count):
            start_time = line_start + note_index * note_duration
            end_time = min(line_start + line_window, start_time + note_duration * 0.92)
            start_sample = int(start_time * sample_rate)
            end_sample = min(sample_count, int(end_time * sample_rate))
            if start_sample >= sample_count:
                continue

            interval = scale[(note_index + line_index * 2 + seed) % len(scale)]
            frequency = root * (2 ** (interval / 12))

            for sample in range(start_sample, end_sample):
                t = (sample - start_sample) / sample_rate
                local_duration = max(0.001, (end_sample - start_sample) / sample_rate)
                attack = min(1, t / 0.05)
                release = min(1, (local_duration - t) / 0.12)
                envelope = max(0, min(attack, release))

                vibrato = math.sin(2 * math.pi * 5.2 * t) * 2.2
                voiced_frequency = frequency + vibrato
                lead = math.sin(2 * math.pi * voiced_frequency * t)
                rounded_vowel = math.sin(2 * math.pi * voiced_frequency * 2 * t) * 0.28
                breath = math.sin(2 * math.pi * voiced_frequency * 0.5 * t) * 0.22
                vocal[sample] += (lead + rounded_vowel + breath) * envelope * 0.42

    return vocal


def _encode_mono_wave(samples: List[float], sample_rate: int) -> str:
    wave_buffer = io.BytesIO()
    with wave.open(wave_buffer, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        packed_samples = b"".join(
            struct.pack("<h", int(max(-1, min(1, sample)) * 32767))
            for sample in samples
        )
        output.writeframes(packed_samples)

    encoded_audio = base64.b64encode(wave_buffer.getvalue()).decode("ascii")
    return f"data:audio/wav;base64,{encoded_audio}"


@lru_cache(maxsize=64)
def _generate_demo_mix_audio_url(lyrics_key: str, track_name: str) -> Optional[str]:
    lyric_lines = [line.strip() for line in lyrics_key.split("\n") if line.strip()]
    if not lyric_lines:
        return None

    try:
        sample_rate = 22050
        sample_count = int(sample_rate * 8.8)
        seed = sum(ord(char) for char in f"{track_name}:{lyrics_key}")
        bed_samples = _build_instrument_bed(track_name, sample_count, sample_rate)
        vocal_samples = _build_melodic_vocal(lyric_lines, sample_count, sample_rate, seed)

        mixed_samples = []
        for index in range(sample_count):
            vocal = vocal_samples[index]
            bed = bed_samples[index]
            vocal_is_present = abs(vocal) > 0.02
            bed_gain = 0.18 if vocal_is_present else 0.26
            mixed_samples.append((vocal * 0.86) + (bed * bed_gain))

        peak = max((abs(sample) for sample in mixed_samples), default=1)
        if peak > 0.98:
            mixed_samples = [(sample / peak) * 0.98 for sample in mixed_samples]

        return _encode_mono_wave(mixed_samples, sample_rate)
    except Exception as exc:
        logger.warning(f"Could not generate demo mixed audio: {exc}")
        return None


def _detect_demo_profile(user_message: str) -> str:
    text = user_message.lower()
    keyword_profiles = [
        ("workout", ("workout", "working out", "gym", "run", "running", "exercise", "energetic", "energy")),
        ("study", ("study", "studying", "focus", "deep work", "homework", "coding", "reading", "concentrate")),
        ("relax", ("relax", "relaxing", "unwind", "calm", "sleep", "chill", "peaceful")),
        ("sad", ("sad", "heartbreak", "cry", "lonely", "melancholy", "down")),
        ("party", ("party", "dance", "club", "hype", "friends")),
        ("happy", ("happy", "good mood", "feel good", "uplifting", "sunny", "cheer")),
        ("indie", ("indie", "new artists", "discover", "alternative", "similar")),
    ]
    for profile, keywords in keyword_profiles:
        if any(keyword in text for keyword in keywords):
            return profile
    return "default"


def _build_demo_response(message: ChatMessage) -> ChatResponse:
    session_id = message.session_id or "00000000-0000-4000-8000-000000000100"
    profile_key = _detect_demo_profile(message.message)
    profile = DEMO_CATALOG[profile_key]
    seed = int(hashlib.sha1(message.message.encode("utf-8")).hexdigest()[:8], 16)
    tracks = profile["tracks"]
    offset = seed % len(tracks)
    ordered_tracks = tracks[offset:] + tracks[:offset]

    recommendations = []
    for index, (name, artists, duration) in enumerate(ordered_tracks, start=1):
        minutes, seconds = duration.split(":")
        lyric_lines = DEMO_LYRICS.get(profile_key, DEMO_LYRICS["default"])
        lyric_start = (index - 1) % len(lyric_lines)
        ordered_lyrics = lyric_lines[lyric_start:] + lyric_lines[:lyric_start]
        lyrics_audio_url = _generate_demo_mix_audio_url("\n".join(ordered_lyrics), name)
        recommendations.append({
            "id": f"demo-{profile_key}-{index}-{seed % 997}",
            "uri": f"spotify:track:demo-{profile_key}-{index}",
            "name": name,
            "artists": [artist.strip() for artist in artists.split(",")],
            "album": f"Demo {profile['label'].title()} Mix",
            "album_art": None,
            "duration_ms": (int(minutes) * 60 + int(seconds)) * 1000,
            "popularity": 65 + ((seed + index * 7) % 30),
            "preview_url": None,
            "external_url": None,
            "relevance_score": round(0.96 - index * 0.05, 2),
            "lyrics": ordered_lyrics,
            "lyrics_synced": [
                {"time": time, "text": line}
                for time, line in zip((0, 2, 4, 6), ordered_lyrics)
            ],
            "lyrics_audio": {
                "type": "mixed_wav",
                "description": "Backend-generated demo mix with a melodic vocal guide and instrumental bed in one audio file.",
            },
            "lyrics_audio_url": lyrics_audio_url,
            "lyrics_notice": "Demo mode uses original placeholder lyrics with a melodic vocal guide in one preview audio file.",
        })

    DEMO_SESSIONS.setdefault(session_id, []).append({
        "user": message.message,
        "profile": profile_key,
        "tracks": [track["name"] for track in recommendations],
    })

    reply = (
        f"{profile['reply']} I matched your request to a {profile['label']} demo profile "
        f"and picked {len(recommendations)} tracks you can refine from here."
    )

    return ChatResponse(
        reply=reply,
        recommendations=recommendations,
        context={
            "mode": "development-demo",
            "profile": profile_key,
            "history_count": len(DEMO_SESSIONS[session_id]),
        },
        session_id=session_id,
        clarification_needed=False,
    )


@router.post("/", response_model=ChatResponse)
async def chat(
    message: ChatMessage,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Process a chat message and return AI response with recommendations.
    """
    if settings.ENVIRONMENT.lower() != "production" and current_user.get("demo"):
        return _build_demo_response(message)

    try:
        logger.info(f"Chat message from user {current_user['user_id']}: {message.message}")
        
        # Process message through conversation orchestrator
        response = await conversation_orchestrator.process_message(
            user_message=message.message,
            session_id=message.session_id,
            user_id=current_user['user_id'],
            user_access_token=message.spotify_access_token,
            db=db
        )
        
        return ChatResponse(**response)
        
    except Exception as e:
        logger.error(f"Chat processing error: {e}")
        if settings.ENVIRONMENT.lower() != "production":
            return _build_demo_response(message)
        raise HTTPException(status_code=500, detail="Failed to process message")


@router.get("/history/{session_id}")
async def get_chat_history(
    session_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get conversation history for a session.
    """
    try:
        history = await session_manager.get_conversation_history(session_id, db)
        return {"session_id": session_id, "messages": history}
    except Exception as e:
        logger.error(f"Error getting conversation history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve conversation history")


class FeedbackRequest(BaseModel):
    track_uri: str
    feedback_type: str  # positive, negative, skip
    reason: Optional[str] = None


@router.post("/feedback/{session_id}")
async def submit_feedback(
    session_id: str,
    feedback: FeedbackRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Submit feedback on a recommendation.
    """
    try:
        success = await conversation_orchestrator.handle_feedback(
            session_id=session_id,
            track_uri=feedback.track_uri,
            feedback_type=feedback.feedback_type,
            reason=feedback.reason,
            user_id=current_user['user_id'],
            db=db
        )
        
        if success:
            return {"status": "success", "message": "Feedback recorded"}
        else:
            raise HTTPException(status_code=500, detail="Failed to record feedback")
            
    except Exception as e:
        logger.error(f"Error submitting feedback: {e}")
        raise HTTPException(status_code=500, detail="Failed to submit feedback")


class RefinementRequest(BaseModel):
    refinement_request: str
    spotify_access_token: Optional[str] = None


@router.post("/refine/{session_id}")
async def refine_recommendations(
    session_id: str,
    refinement: RefinementRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Refine recommendations based on user feedback.
    """
    try:
        result = await conversation_orchestrator.refine_recommendations(
            session_id=session_id,
            refinement_request=refinement.refinement_request,
            user_access_token=refinement.spotify_access_token,
            db=db
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error refining recommendations: {e}")
        raise HTTPException(status_code=500, detail="Failed to refine recommendations")

