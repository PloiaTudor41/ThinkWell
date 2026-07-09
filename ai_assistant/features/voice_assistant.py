# nosec
"""Voice input helper for the ThinkWell assistant.

The implementation uses the ``speech_recognition`` library with the default
Google Web Speech API (online). It provides a ``listen_and_transcribe``
function that returns the recognised text or raises a clear exception.

If the microphone is unavailable or the library is missing, a descriptive
error is returned so the UI can show a user‑friendly message.
"""

from typing import Optional


def _ensure_recognizer():
    """Import ``speech_recognition`` lazily and return the recogniser class.
    Raises ``ImportError`` with a helpful message if the package is absent.
    """
    try:
        import speech_recognition as sr
        return sr.Recognizer, sr.Microphone
    except Exception as exc:  # pragma: no cover
        raise ImportError(
            "speech_recognition library is required for voice input. "
            "Install it via 'pip install SpeechRecognition'"
        ) from exc


def listen_and_transcribe(language: str = "en-US") -> str:
    """Capture a short utterance from the default microphone and return text.

    Parameters
    ----------
    language: str, optional
        BCP‑47 language code passed to the Google API (default ``"en-US"``).

    Returns
    -------
    str
        The recognised transcript.

    Raises
    ------
    RuntimeError
        If a microphone cannot be accessed.
    ImportError
        If the ``speech_recognition`` dependency is missing.
    """
    Recognizer, Microphone = _ensure_recognizer()
    recognizer = Recognizer()
    try:
        with Microphone() as source:
            # Adjust for ambient noise for a short period.
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, phrase_time_limit=5)
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(f"Failed to access microphone: {exc}") from exc

    try:
        # Use the free Google Web Speech API (requires internet).
        return recognizer.recognize_google(audio, language=language)
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(f"Speech recognition failed: {exc}") from exc
