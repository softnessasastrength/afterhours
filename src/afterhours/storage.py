"""SQLite preferences, feedback and named soundscapes."""
import json
import os
from pathlib import Path
import sqlite3
from dataclasses import asdict
from .mood import Scene

def default_path():
    return Path(os.environ.get("XDG_DATA_HOME", Path.home()/".local/share"))/"afterhours"/"library.sqlite3"

class Library:
    def __init__(self, path=None):
        path = Path(path) if path else default_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS scenes (name TEXT PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS feedback (seed INTEGER, score INTEGER, params TEXT);
        """)
    def get(self, key, default=None):
        row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default
    def put(self, key, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)",(key,json.dumps(value)))
    def save(self, name, scene, seed, prompt):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO scenes VALUES (?,?)",
                (name,json.dumps(dict(scene=asdict(scene), seed=seed, prompt=prompt))))
    def names(self):
        return [r[0] for r in self.db.execute("SELECT name FROM scenes ORDER BY name")]
    def load(self, name):
        data = json.loads(self.db.execute("SELECT data FROM scenes WHERE name=?",(name,)).fetchone()[0])
        data["scene"] = Scene(**data["scene"])
        return data
    def rate(self, seed, score, scene):
        with self.db:
            self.db.execute("INSERT INTO feedback VALUES (?,?,?)",(seed,score,json.dumps(asdict(scene))))
    def learned(self, scene):
        """Bounded parameter nudges based on similarity to rated scenes."""
        rows = self.db.execute("SELECT score,params FROM feedback ORDER BY rowid DESC LIMIT 100").fetchall()
        if not rows:
            return scene
        from copy import deepcopy
        result = deepcopy(scene)
        for group in ("layers","instruments"):
            values = getattr(result,group)
            for key in values:
                delta = sum(score*(json.loads(params)[group].get(key,0)-values[key])
                            for score,params in rows) / len(rows)
                values[key] = max(0.,min(1.,values[key]+.25*delta))
        return result
    def close(self):
        self.db.close()
