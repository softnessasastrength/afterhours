from dataclasses import dataclass, field
import re

LAYERS = ("fire", "rain", "window", "wind", "vinyl", "cassette", "room")
INSTRUMENTS = ("rhodes", "piano", "guitar", "synth")

@dataclass
class Scene:
    bpm: float = 74
    root: int = 48
    layers: dict = field(default_factory=lambda: dict(fire=0., rain=0., window=0., wind=0., vinyl=.12, cassette=.04, room=.12))
    instruments: dict = field(default_factory=lambda: dict(rhodes=1., piano=.45, guitar=.4, synth=.12))

PRESETS = {
    "Snow & fireplace": "A snowy afternoon beside a warm, crackling fireplace",
    "Rainy reading": "Light rain against the window while reading",
    "Midnight coding": "Midnight programming with coffee and mellow jazz",
    "Sunday morning": "A quiet Sunday morning",
    "Rainy memories": "Bittersweet memories on a rainy evening",
    "Warm companionship": "Warm companionship with sparse piano and gentle rhythms",
}

def interpret(prompt: str) -> Scene:
    """Deterministic keyword interpretation. Unknown descriptions use a neutral scene."""
    s = Scene()
    words = set(re.findall(r"[a-z]+", prompt.lower()))
    def has(*items):
        return bool(words.intersection(items))
    if has("snow", "snowy", "winter", "icy", "cold"):
        s.layers.update(wind=.38, fire=.48)
        s.bpm = 68
    if has("fire", "fireplace", "crackling", "hearth", "warm"):
        s.layers["fire"] = .65
    if has("rain", "rainy", "rainfall", "storm", "drizzle"):
        s.layers.update(rain=.48 if has("heavy", "storm") else .23, window=.52)
    if has("window", "windows"):
        s.layers["window"] = max(s.layers["window"], .4)
    if has("midnight", "coding", "programming", "jazz"):
        s.bpm = 82
        s.instruments.update(rhodes=1., guitar=.65)
    if has("quiet", "reading", "sparse", "gentle", "sunday"):
        s.bpm = min(s.bpm, 70)
        s.instruments.update(piano=.8, synth=.05)
    if has("bittersweet", "memories", "melancholy", "sad"):
        s.root = 45
        s.bpm = min(s.bpm, 68)
    if has("vinyl"):
        s.layers["vinyl"] = .5
    if has("cassette", "tape"):
        s.layers["cassette"] = .45
    return s
