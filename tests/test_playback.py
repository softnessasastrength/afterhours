import sys
import time
from types import SimpleNamespace
import numpy as np
from afterhours.mood import interpret
from afterhours.playback import Player

def test_simulated_output(monkeypatch):
    written = []
    class Stream:
        def __init__(self, **kwargs):
            assert kwargs["channels"] == 2
        def __enter__(self):
            return self
        def __exit__(self,*args):
            pass
        def write(self,x):
            written.append(x.copy())
            time.sleep(.005)
    monkeypatch.setitem(sys.modules,"sounddevice",SimpleNamespace(OutputStream=Stream))
    p = Player(interpret("snow"),42,16000)
    p.set_playing(True)
    deadline = time.monotonic()+5
    while len(written)<3 and time.monotonic()<deadline:
        time.sleep(.01)
    assert written and p.error is None
    p.configure(interpret("rain"),43)
    p.set_playing(False)
    deadline = time.monotonic()+5
    while (len(written)<8 or np.any(written[-1])) and time.monotonic()<deadline:
        time.sleep(.01)
    p.close()
    assert not p.thread.is_alive()
    assert not np.any(written[-1])
