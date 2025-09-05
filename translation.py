from googletrans import Translator
from typing import Tuple

_translator = Translator()

def detect_language(text: str) -> str:
    try:
        return _translator.detect(text).lang
    except Exception:
        return "en"

def to_english(text: str, src: str = None) -> Tuple[str, str]:
    """
    Translate text to English. Returns (translated_text, detected_src)
    """
    try:
        if not src:
            detected = _translator.detect(text).lang
        else:
            detected = src
        if detected == "en":
            return text, "en"
        t = _translator.translate(text, src=detected, dest="en").text
        return t, detected
    except Exception:
        return text, "en"

def translate_to(text: str, dest: str = "en") -> str:
    try:
        return _translator.translate(text, dest=dest).text
    except Exception:
        return text
