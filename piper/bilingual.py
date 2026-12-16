"""Choose a local Piper voice for each completed sentence."""
import logging
import re
from lingua import Language, LanguageDetectorBuilder

detector = LanguageDetectorBuilder.from_languages(Language.ENGLISH, Language.SPANISH).build()
english = "en_US-amy-low"
spanish = "es_ES-carlfm-x_low"


def choose(text, requested):
    if requested not in (english, spanish):
        return requested
    if re.fullmatch(r"\s*(?:hello|hi|hey|thanks|thank you|yes|done|okay)[.! ]*", text, re.I):
        voice = english
    elif re.fullmatch(r"[\d:. ]+(?:[ap]\.?m\.?)?[.! ]*|no[.! ]*", text, re.I):
        voice = requested
    elif re.search(r"[¡¿ñáéíóúü]", text, re.I):
        voice = spanish
    elif not re.search("[a-z]", text, re.I):
        voice = requested
    else:
        lang = detector.detect_language_of(text)
        voice = {Language.ENGLISH: english, Language.SPANISH: spanish}.get(lang, requested)
    logging.info("Bilingual Piper voice=%s", voice)
    return voice
