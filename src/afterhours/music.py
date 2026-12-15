"""Bar-wise polyphonic synthesis with tails carried across bar boundaries."""
import numpy as np
from scipy.signal import lfilter
from .mood import Scene

# Diatonic chord voicings in semitones, relative to the tonic.
MAJOR = [(0, 4, 7, 11, 14), (2, 5, 9, 12, 16), (4, 7, 11, 14, 17),
         (5, 9, 12, 16, 19), (7, 11, 14, 17, 21), (9, 12, 16, 19, 23)]
MINOR = [(0, 3, 7, 10, 14), (2, 5, 8, 12, 15), (3, 7, 10, 14, 17),
         (5, 8, 12, 15, 19), (7, 10, 14, 17, 21), (8, 12, 15, 19, 22)]

class Music:
    def __init__(self, sr, seed, scene: Scene):
        self.sr, self.scene = sr, scene
        self.rng = np.random.default_rng(seed)
        self.carry = np.zeros((0, 2))
        self.bar = 0
        self.bar_samples = round(sr * 60 / scene.bpm * 4)
        self.beat = self.bar_samples / 4
        self.progression = [1, 4, 0, 5] if scene.root % 12 == 0 else [0, 3, 2, 4]
        self.detune = self.rng.uniform(-2, 2)

    def voice(self, kind, midi, duration, velocity):
        sr, rng = self.sr, self.rng
        n = max(32, int((duration + .32) * sr))
        t = np.arange(n) / sr
        f = 440 * 2 ** ((midi - 69 + self.detune / 100) / 12)
        phase = 2 * np.pi * f * t
        if kind == "rhodes":
            x = (np.sin(phase + .5*np.sin(phase*2)*np.exp(-t*4)) +
                 .24*np.sin(phase*1.0009)*np.exp(-t*1.5) +
                 .15*np.sin(phase*3)*np.exp(-t*8))
            env = np.exp(-t*1.8)
        elif kind == "piano":
            x = sum(a*np.sin(phase*k*(1 + .00012*k*k))*np.exp(-t*k*.6)
                    for k,a in [(1,1),(2,.42),(3,.22),(4,.12),(5,.06)])
            env = np.exp(-t*1.2)
        elif kind == "guitar":
            x = sum(np.sin(phase*k + rng.uniform(-.08,.08))*np.exp(-t*k*1.9)/k
                    for k in range(1,8))
            env = np.exp(-t*1.7)
        elif kind == "synth":
            x = .6*np.sin(phase) + .25*np.sin(phase*1.002) + .12*np.sin(phase*2)
            env = np.minimum(t/.18, 1)*np.exp(-t*.65)
        elif kind == "bass":
            x = np.sin(phase) + .24*np.sin(2*phase)*np.exp(-t*4)
            env = np.exp(-t*2)
        elif kind == "kick":
            x = np.sin(2*np.pi*(48*t + 42*(1-np.exp(-t*28))/28))
            env = np.exp(-t*18)
        elif kind in ("brush", "snare"):
            noise = rng.normal(0, 1, n)
            x = lfilter([1,-.85], [1], noise)*.45
            if kind == "snare":
                x += .25*np.sin(2*np.pi*175*t)
            env = np.exp(-t*(32 if kind == "brush" else 20))
        else:
            raise ValueError(kind)
        env *= np.minimum(t/.006, 1)
        # Hold then release smoothly, including the tail.
        env *= np.exp(-np.maximum(t-duration, 0)*22)
        x = np.tanh(x*1.1) * env * velocity
        pan = rng.uniform(-.45,.45) if kind not in ("bass","kick","snare") else 0
        return np.column_stack((x*np.sqrt((1-pan)/2), x*np.sqrt((1+pan)/2)))

    def next_bar(self):
        rng, s = self.rng, self.scene
        b = self.bar_samples
        events = []
        def add(kind, note, beat, dur, vel):
            offset = max(0, int((beat + rng.normal(0,.012))*self.beat))
            events.append((offset, self.voice(kind, note, dur*60/s.bpm, vel)))
        scale = MAJOR if s.root % 12 == 0 else MINOR
        if self.bar % 4 == 0 and self.bar > 0 and rng.random() < .35:
            self.progression = list(rng.choice([[1,4,0,5],[0,2,1,4],[3,2,1,4]]))
        chord = scale[self.progression[self.bar % 4]]
        notes = [s.root+x for x in chord]
        # Invert upper voices for close, gentle voicings.
        upper = sorted([n+12 if n < s.root+10 else n for n in notes[1:]])
        for beat in (0, 2.5) if rng.random() < .63 else (0,):
            kind = "rhodes" if rng.random() < s.instruments["rhodes"] else "piano"
            for j, n in enumerate(upper):
                add(kind, n, beat+j*.018, 1.65 if beat == 0 else 1.1,
                    .095*rng.uniform(.75,1.12)*s.instruments.get(kind,0))
        if rng.random() < .72*s.instruments["piano"]:
            for beat in rng.choice([1.5,2,3,3.5], size=int(rng.integers(1,3)), replace=False):
                add("piano", int(rng.choice(upper))+12, beat, .42, .055)
        if rng.random() < .65*s.instruments["guitar"]:
            add("guitar", int(rng.choice(upper)), 3.1, .5, .07*s.instruments["guitar"])
        if rng.random() < s.instruments["synth"]:
            add("synth", notes[-1], .1, 3.3, .045*s.instruments["synth"])
        add("bass", notes[0]-12, 0, 1.4, .19)
        add("bass", notes[0]-12+int(rng.choice([0,7,12])), 2.5, .9, .13)
        add("kick", 36, 0, .22, .16)
        if rng.random() < .7:
            add("kick", 36, 2.5, .2, .10)
        for beat in (1.025,3.025):
            add("snare", 38, beat, .18, .07*rng.uniform(.75,1.1))
        for beat in np.arange(0,4,.5):
            if rng.random() < .88:
                add("brush", 42, beat + (.06 if beat % 1 else 0), .07, rng.uniform(.018,.035))
        length = max([b, len(self.carry)] + [off+len(x) for off,x in events])
        mix = np.zeros((length,2))
        mix[:len(self.carry)] += self.carry
        for off,x in events:
            mix[off:off+len(x)] += x
        self.carry = mix[b:].copy()
        self.bar += 1
        return np.tanh(mix[:b]*1.2)
