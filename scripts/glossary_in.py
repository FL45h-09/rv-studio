"""Indian Real Estate TTS Pronunciation & Glossary Normalizer.

Converts Indian real estate acronyms, currency symbols, and units into
natural spoken forms so TTS engines (hi-IN / en-IN) never spell out words
like RERA character-by-character.
"""

from __future__ import annotations

import re

# Acronyms pronounced as whole words (never spelled out)
WHOLE_WORD_MAP_HI: list[tuple[str, str]] = [
    (r"\bMahaRERA\b", "महा रेरा"),
    (r"\bUP-?RERA\b", "यू पी रेरा"),
    (r"\bK-?RERA\b", "के रेरा"),
    (r"\bRERA\b", "रेरा"),
    (r"\bNCLT\b", "एन सी एल टी"),
    (r"\bCIBIL\b", "सिबिल"),
    (r"\bNHB\b", "एन एच बी"),
]

WHOLE_WORD_MAP_EN: list[tuple[str, str]] = [
    (r"\bThe Urban Estate\b", "The Urban eh-state"),
    (r"\bMahaRERA\b", "Maha Rera"),
    (r"\bUP-?RERA\b", "U P Rera"),
    (r"\bK-?RERA\b", "K Rera"),
    (r"\bRERA\b", "Rera"),
    (r"\bCIBIL\b", "Sibil"),
]

# Common Indian real estate units & terms
COMMON_REPLACEMENTS: list[tuple[str, str]] = [
    (r"\bsq\.?\s*ft\.?\b", "square feet"),
    (r"\bsq\.?\s*yd\.?\b", "square yards"),
    (r"\b(\d+(?:\.\d+)?)\s*Cr\b", r"\1 Crore"),
    (r"\b(\d+(?:\.\d+)?)\s*L\b", r"\1 Lakh"),
    (r"₹\s*(\d[\d,]*(?:\.\d+)?)", r"\1 rupees"),
    (r"\b(\d+(?:\.\d+)?)%", r"\1 percent"),
    (r"\bBBA\b", "Builder Buyer Agreement"),
    (r"\bCLP\b", "Construction Linked Plan"),
    (r"\bPLC\b", "Preferential Location Charge"),
    (r"\bOC\b", "O C"),
    (r"\bCC\b", "C C"),
    (r"\bFSI\b", "F S I"),
    (r"\bFAR\b", "F A R"),
    (r"\bBHK\b", "B H K"),
    (r"\bNRI\b", "N R I"),
    (r"\bHNI\b", "H N I"),
    (r"\bEMI\b", "E M I"),
    (r"\bTDS\b", "T D S"),
    (r"\bGST\b", "G S T"),
    (r"\bIRR\b", "I R R"),
    (r"\bROI\b", "R O I"),
]


def normalize_for_tts(text: str, voice: str = "hi-IN-MadhurNeural") -> str:
    """Normalize Indian real estate acronyms and units for natural TTS speech."""
    is_hi = voice.lower().startswith("hi-")
    word_map = WHOLE_WORD_MAP_HI if is_hi else WHOLE_WORD_MAP_EN

    out = text
    for pattern, repl in word_map:
        out = re.sub(pattern, repl, out)
    for pattern, repl in COMMON_REPLACEMENTS:
        out = re.sub(pattern, repl, out)
    return out
