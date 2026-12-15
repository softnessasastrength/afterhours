"""Optional loopback-only Ollama mood interpretation."""
import json
import math
from urllib.request import Request, build_opener, ProxyHandler
from .mood import interpret, LAYERS, INSTRUMENTS

def interpret_local(prompt, model, timeout=45):
    """Return (scene, warning). Invalid or unavailable model responses fall back."""
    scene = interpret(prompt)
    try:
        model = model.strip()
        if not model or len(model) > 128 or "cloud" in model.lower():
            raise ValueError("Choose a locally installed Ollama model")
        schema = {
            "type": "object",
            "properties": {
                "bpm": {"type": "number", "minimum": 45, "maximum": 120},
                "root": {"type": "integer", "enum": [45, 48]},
                **{group: {"type": "object", "properties": {
                    k: {"type": "number", "minimum": 0, "maximum": 1} for k in keys
                }, "additionalProperties": False} for group, keys in
                   (("layers", LAYERS), ("instruments", INSTRUMENTS))}
            },
            "required": ["bpm", "root", "layers", "instruments"],
            "additionalProperties": False
        }
        instruction = (
            "Interpret the following scene for an intimate lo-fi radio. "
            "Return only JSON matching the provided schema. BPM 45-120, root 48 for "
            "warm major or 45 for bittersweet minor. Layer and instrument levels "
            "range 0-1. Use keys fire, rain, window, wind, vinyl, cassette, room "
            "and rhodes, piano, guitar, synth. Keep ambience subtle. Scene: "
            + json.dumps(prompt[:2000], ensure_ascii=False)
        )
        body = json.dumps({"model": model, "prompt": instruction, "stream": False,
                           "format": schema, "options": {"temperature": 0}}).encode()
        req = Request("http://127.0.0.1:11434/api/generate", data=body,
                      headers={"Content-Type": "application/json"}, method="POST")
        # Ignore proxy environment variables for this local-only request.
        with build_opener(ProxyHandler({})).open(req, timeout=timeout) as response:
            raw = response.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("Ollama response too large")
        data = json.loads(json.loads(raw)["response"])
        def number(value, low, high):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError("Invalid numeric parameter")
            return max(low, min(high, value))
        scene.bpm = number(data["bpm"], 45, 120)
        if data["root"] not in (45, 48):
            raise ValueError("Invalid musical root")
        scene.root = int(data["root"])
        for group, keys in (("layers", LAYERS), ("instruments", INSTRUMENTS)):
            values = data[group]
            if not isinstance(values, dict):
                raise ValueError("Invalid parameter group")
            for key in keys:
                if key in values:
                    getattr(scene, group)[key] = number(values[key], 0, 1)
        return scene, None
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        return interpret(prompt), f"Ollama unavailable or invalid ({exc}); used keyword interpretation."
