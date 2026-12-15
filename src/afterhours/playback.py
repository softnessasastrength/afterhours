"""PortAudio output on a dedicated thread. Device errors are exposed to the UI."""
from copy import deepcopy
import threading
import numpy as np
from .ambience import Engine

class Player:
    def __init__(self, scene, seed=42, sr=22050):
        self.sr = sr
        self.lock = threading.Lock()
        self.scene = deepcopy(scene)
        self.seed = seed
        self.music_volume = .8
        self.ambience_volume = .7
        self.playing = False
        self.closed = False
        self.revision = 0
        self.error = None
        self.wave = np.zeros(256)
        self.thread = None

    def configure(self, scene, seed, restart=True):
        with self.lock:
            self.scene = deepcopy(scene)
            self.seed = seed
            if restart:
                self.revision += 1

    def volumes(self, music, ambience):
        with self.lock:
            self.music_volume, self.ambience_volume = music, ambience

    def set_playing(self, value):
        with self.lock:
            self.playing = value
            if value:
                self.error = None
        if value and (self.thread is None or not self.thread.is_alive()):
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()

    def _run(self):
        try:
            import sounddevice as sd
            with sd.OutputStream(samplerate=self.sr, channels=2, dtype="float32",
                                 blocksize=1024) as stream:
                engine = old = None
                rev = -1
                fade = 0
                gain = 0.
                while True:
                    with self.lock:
                        if self.closed:
                            break
                        scene, seed, current = deepcopy(self.scene), self.seed, self.revision
                        mv, av, playing = self.music_volume, self.ambience_volume, self.playing
                    if current != rev:
                        old = engine
                        engine = Engine(scene, seed, self.sr)
                        fade = 0 if old is not None else self.sr
                        rev = current
                    engine.scene.layers = scene.layers.copy()
                    engine.music_volume, engine.ambience_volume = mv, av
                    n = 1024
                    x = engine.render(n)
                    if old is not None:
                        a = np.minimum(1, (fade+np.arange(n))/self.sr)
                        x = old.render(n)*(1-a[:,None]) + x*a[:,None]
                        fade += n
                        if fade >= self.sr:
                            old = None
                    target = 1. if playing else 0.
                    g = np.clip(gain + np.arange(1,n+1)/400, 0, 1) if target > gain else np.maximum(target,gain-np.arange(1,n+1)/400)
                    g = np.minimum(target,g) if target > gain else g
                    gain = float(g[-1])
                    x = (x*g[:,None]).astype("float32")
                    with self.lock:
                        self.wave = x[::4].mean(axis=1).copy()
                    stream.write(x)
        except Exception as exc:
            with self.lock:
                self.error = str(exc)
                self.playing = False

    def close(self):
        with self.lock:
            self.closed = True
        if self.thread:
            self.thread.join(timeout=3)
