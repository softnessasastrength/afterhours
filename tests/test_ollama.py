import io
import json
from unittest.mock import patch
from afterhours.ollama import interpret_local
from afterhours.mood import interpret

def test_valid_response():
    response = {"response":json.dumps({"bpm":68,"root":45,
                "layers":{"rain":.8},"instruments":{"piano":.9}})}
    class Opener:
        def open(self,req,timeout):
            assert req.full_url == "http://127.0.0.1:11434/api/generate"
            body=json.loads(req.data)
            assert body["model"] == "local-model" and body["stream"] is False
            assert body["format"]["type"] == "object"
            return io.BytesIO(json.dumps(response).encode())
    with patch("afterhours.ollama.build_opener",return_value=Opener()):
        scene,warning=interpret_local("rain","local-model")
    assert warning is None and scene.bpm == 68 and scene.root == 45
    assert scene.layers["rain"] == .8 and scene.instruments["piano"] == .9

def test_fallback():
    with patch("afterhours.ollama.build_opener",side_effect=OSError("offline")):
        scene,warning=interpret_local("snow","local-model")
    assert warning and scene == interpret("snow")
    scene,warning=interpret_local("snow","remote:cloud")
    assert warning and scene == interpret("snow")

def test_invalid_response():
    class Opener:
        def open(self,req,timeout):
            return io.BytesIO(b'{"response":"{\\"bpm\\": \\"bad\\"}"}')
    with patch("afterhours.ollama.build_opener",return_value=Opener()):
        scene,warning=interpret_local("snow","local-model")
    assert warning and scene == interpret("snow")
