import numpy as np
import soundfile as sf
from afterhours.mood import interpret, PRESETS
from afterhours.ambience import Engine, Atmosphere
from afterhours.export import render
from afterhours.storage import Library

def test_moods():
    snow = interpret(PRESETS["Snow & fireplace"])
    rain = interpret("Heavy rain against the window")
    assert snow.layers["fire"] > .5 and snow.layers["wind"] > 0
    assert rain.layers["rain"] > interpret("Light rain").layers["rain"]
    assert interpret("bittersweet").root == 45
    assert interpret("anything unknown") == interpret("anything unknown")

def test_seed_and_levels():
    scene = interpret(PRESETS["Snow & fireplace"])
    def sample(seed):
        e = Engine(scene,seed,16000)
        return np.concatenate([e.render(2048) for _ in range(12)])
    a = sample(12)
    assert np.array_equal(a,sample(12))
    assert not np.array_equal(a,sample(13))
    assert np.isfinite(a).all()
    assert 0.005 < np.sqrt(np.mean(a*a)) < .35
    assert np.max(np.abs(a)) < .95

def test_layers_independent():
    a,b = Atmosphere(22050,4), Atmosphere(22050,4)
    zero = a.render(4096,{})
    fire = b.render(4096,{"fire":1})
    assert not zero.any() and np.std(fire) > .001

def test_export(tmp_path):
    for ext in ("wav","flac"):
        path = tmp_path / ("test."+ext)
        render(path,interpret("rain"),seconds=1,sr=16000)
        x,sr = sf.read(path)
        assert sr == 16000 and x.shape == (16000,2)
        assert not x[0].any() and not x[-1].any()

def test_library(tmp_path):
    lib = Library(tmp_path/"test.db")
    scene = interpret("rain")
    lib.save("Rain",scene,12,"rain")
    assert lib.names() == ["Rain"]
    assert lib.load("Rain")["scene"] == scene
    lib.rate(12,1,scene)
    assert lib.learned(scene) == scene
    lib.put("volume",42)
    assert lib.get("volume") == 42
    lib.close()
