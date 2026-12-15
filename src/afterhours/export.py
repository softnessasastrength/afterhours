import soundfile as sf
from .ambience import Engine

def render(path, scene, seed=42, seconds=300, sr=22050, music_volume=.8, ambience_volume=.7):
    if seconds <= 0:
        raise ValueError("Duration must be positive")
    ext = str(path).lower().rsplit(".",1)[-1]
    if ext not in ("wav","flac"):
        raise ValueError("Use a WAV or FLAC filename")
    engine = Engine(scene, seed, sr, music_volume, ambience_volume)
    total = round(seconds*sr)
    with sf.SoundFile(path, "w", sr, 2, format=ext.upper(), subtype="PCM_16") as f:
        import numpy as np
        pos = 0
        while pos < total:
            n = min(8192,total-pos)
            x = engine.render(n)
            # Short boundary fades for clean file starts and endings.
            t = np.arange(pos,pos+n)
            fade = np.minimum(1, np.minimum(t/(sr*.03), (total-1-t)/(sr*.8)))
            f.write(x*fade[:,None])
            pos += n
