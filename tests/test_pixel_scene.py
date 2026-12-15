from afterhours.mood import interpret
from afterhours.pixel_scene import weather, draw_scene, W, H

def test_weather():
    assert weather(interpret("snowy fireplace"),"snowy fireplace") == "snow"
    assert weather(interpret("rain"),"rain") == "rain"
    assert weather(interpret("quiet"),"quiet") == "clear"

def test_scene_render():
    scene = interpret("snowy fireplace")
    a = draw_scene(scene,"snowy fireplace",0,0,False)
    b = draw_scene(scene,"snowy fireplace",1,.1,False)
    c = draw_scene(scene,"snowy fireplace",0,0,True)
    assert a.width() == W and a.height() == H
    assert a != b and a != c
