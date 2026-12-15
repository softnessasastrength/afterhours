"""Stateful, independent noise and transient generators. No sampled loops."""
import numpy as np
from scipy.signal import butter, sosfilt, lfilter

class Atmosphere:
    def __init__(self, sr, seed):
        self.sr = sr
        seeds = np.random.SeedSequence(seed).spawn(7)
        self.rng = [np.random.default_rng(s) for s in seeds]
        bands = [(700,6500), (450,6000), (1000,7500), (70,420),
                 (900,7000), (2500,8000), (90,650)]
        self.filters = []
        self.states = []
        for lo, hi in bands:
            sos = butter(2, [min(lo,sr*.2),min(hi,sr*.45)], fs=sr, btype="bandpass", output="sos")
            self.filters.append(sos)
            self.states.append(np.zeros((len(sos),2,2)))
        self.transient = [np.zeros((1,2)) for _ in range(7)]
        self.index = 0

    def render(self, n, levels):
        out = np.zeros((n,2))
        names = ("fire","rain","window","wind","vinyl","cassette","room")
        t = (np.arange(n)+self.index)/self.sr
        gains = (.075,.12,.08,.14,.055,.045,.07)
        for i, name in enumerate(names):
            rng = self.rng[i]
            noise = rng.normal(size=(n,2))
            x, self.states[i] = sosfilt(self.filters[i], noise, axis=0, zi=self.states[i])
            if i in (0,2,4):
                rate = (18,0,10,0,24)[i]
                mask = rng.random((n,2)) < rate/self.sr
                impulses = mask * rng.uniform(-1,1,(n,2))
                pops, self.transient[i] = lfilter([1,-.35],[1,-.72], impulses,
                                                  axis=0, zi=self.transient[i])
                x = x*.17 + pops*(4 if i == 0 else 2)
            elif i == 3:
                x *= (.65 + .22*np.sin(t*.71) + .13*np.sin(t*1.13))[:,None]
            level = levels.get(name, 0)
            if np.ndim(level):
                level = np.asarray(level)[:, None]
            out += x * gains[i] * level
        self.index += n
        return out

class Engine:
    def __init__(self, scene, seed=42, sr=22050, music_volume=.8, ambience_volume=.7):
        from .music import Music
        self.music = Music(sr, seed, scene)
        self.atmos = Atmosphere(sr, seed+1)
        self.scene = scene
        self.music_volume = music_volume
        self.ambience_volume = ambience_volume
        self.sr = sr
        self.pending = np.zeros((0,2))
        self.pos = 0
        self.levels = scene.layers.copy()
        self.volumes = (music_volume, ambience_volume)

    def render(self, n):
        pieces = []
        left = n
        while left:
            if self.pos == len(self.pending):
                self.pending = self.music.next_bar()
                self.pos = 0
            take = min(left, len(self.pending)-self.pos)
            pieces.append(self.pending[self.pos:self.pos+take])
            self.pos += take
            left -= take
        music = np.concatenate(pieces)
        ramp = np.minimum(1., (np.arange(n)+1)/(self.sr*.025))
        levels = {}
        for key, target in self.scene.layers.items():
            old = self.levels[key]
            levels[key] = target if old == target else old + ramp*(target-old)
            self.levels[key] = float(levels[key][-1]) if np.ndim(levels[key]) else target
        env = self.atmos.render(n, levels)
        mv, av = self.volumes
        mg = mv + ramp*(self.music_volume-mv)
        ag = av + ramp*(self.ambience_volume-av)
        self.volumes = (float(mg[-1]), float(ag[-1]))
        return np.tanh(music*mg[:,None] + env*ag[:,None]).astype("float32")
