"""Qt desktop controls for the local radio."""
import secrets
from PySide6.QtCore import Qt, QTimer, QObject, Signal
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QSlider, QGroupBox, QFormLayout,
    QInputDialog, QMessageBox, QFileDialog, QScrollArea, QCheckBox, QDialog)
from .mood import interpret, PRESETS, LAYERS, INSTRUMENTS, Scene
from .storage import Library
from .playback import Player
from .pixel_scene import PixelScene

class MoodSignals(QObject):
    finished = Signal(int, object, object)

class SceneDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.setWindowTitle("Afterhours · Scene")
        layout = QVBoxLayout(self)
        self.view = PixelScene(owner.player, owner.visual_settings)
        layout.addWidget(self.view, 1)
        close = QPushButton("Exit fullscreen (Esc)")
        close.clicked.connect(self.reject)
        layout.addWidget(close)

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Afterhours · Local radio")
        self.resize(760, 800)
        self.lib = Library()
        last = self.lib.get("last_scene")
        self.scene = Scene(**last) if last else interpret(PRESETS["Snow & fireplace"])
        self.seed = int(self.lib.get("seed",42))
        self.player = Player(self.scene,self.seed)
        self.mood_request = 0
        self.mood_signals = MoodSignals(self)
        self.mood_signals.finished.connect(self.mood_finished)
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)
        body = QWidget()
        scroll.setWidget(body)
        layout = QVBoxLayout(body)
        title = QLabel("AFTERHOURS")
        title.setObjectName("title")
        layout.addWidget(title)
        layout.addWidget(QLabel("A continuous, locally generated radio"))
        self.prompt = QLineEdit(self.lib.get("last_prompt", PRESETS["Snow & fireplace"]))
        self.prompt.setPlaceholderText("Describe a mood or place…")
        layout.addWidget(self.prompt)
        row = QHBoxLayout()
        self.preset = QComboBox()
        self.preset.addItems(["Choose a preset"]+list(PRESETS))
        self.preset.currentTextChanged.connect(self.select_preset)
        row.addWidget(self.preset)
        apply = QPushButton("Apply mood")
        apply.clicked.connect(self.apply_mood)
        row.addWidget(apply)
        layout.addLayout(row)
        ollama_row = QHBoxLayout()
        self.use_ollama = QCheckBox("Use local Ollama")
        self.use_ollama.setChecked(self.lib.get("use_ollama", False))
        ollama_row.addWidget(self.use_ollama)
        self.model = QLineEdit(self.lib.get("ollama_model", "llama3.2:3b"))
        self.model.setPlaceholderText("Installed model name")
        ollama_row.addWidget(self.model)
        layout.addLayout(ollama_row)
        self.use_ollama.toggled.connect(lambda v: self.lib.put("use_ollama", v))
        self.model.editingFinished.connect(lambda: self.lib.put("ollama_model", self.model.text().strip()))
        self.visual_prompt = self.prompt.text()
        self.crt = bool(self.lib.get("crt", True))
        self.scene_dialog = None
        self.viz = PixelScene(self.player, self.visual_settings)
        layout.addWidget(self.viz)
        visual_row = QHBoxLayout()
        self.scanlines = QCheckBox("CRT scanlines")
        self.scanlines.setChecked(self.crt)
        self.scanlines.toggled.connect(self.set_crt)
        visual_row.addWidget(self.scanlines)
        fullscreen = QPushButton("Fullscreen scene")
        fullscreen.clicked.connect(self.fullscreen_scene)
        visual_row.addWidget(fullscreen)
        layout.addLayout(visual_row)
        row = QHBoxLayout()
        self.play = QPushButton("Play")
        self.play.clicked.connect(self.toggle)
        row.addWidget(self.play)
        for label, fn in [("Regenerate",self.regenerate),("Like",lambda: self.rate(1)),
                          ("Dislike",lambda: self.rate(-1))]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            row.addWidget(b)
        layout.addLayout(row)
        self.status = QLabel("Ready")
        layout.addWidget(self.status)
        self.sliders = {}
        mix = QGroupBox("Mix")
        form = QFormLayout(mix)
        self.add_slider(form,"Music volume",80,0,100,lambda v: self.update_mix())
        self.add_slider(form,"Atmosphere volume",70,0,100,lambda v: self.update_mix())
        self.add_slider(form,"Tempo",round(self.scene.bpm),45,120,self.tempo_change)
        layout.addWidget(mix)
        env = QGroupBox("Atmosphere")
        ef = QFormLayout(env)
        for key in LAYERS:
            self.add_slider(ef,key.title(),round(self.scene.layers[key]*100),0,100,
                            lambda v,k=key: self.layer_change(k,v))
        layout.addWidget(env)
        inst = QGroupBox("Instruments")
        inf = QFormLayout(inst)
        for key in INSTRUMENTS:
            self.add_slider(inf,key.title(),round(self.scene.instruments[key]*100),0,100,
                            lambda v,k=key: self.instrument_change(k,v))
        layout.addWidget(inst)
        row = QHBoxLayout()
        self.saved = QComboBox()
        self.refresh_saved()
        row.addWidget(self.saved)
        for label, fn in [("Save",self.save),("Load",self.load),("Export",self.export)]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            row.addWidget(b)
        layout.addLayout(row)
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.timeout.connect(self.restart)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(40)
        self.setStyleSheet("""
        QWidget { background: #302622; color: #eee0d0; font-size: 14px; }
        QLabel#title { color: #e5aa70; font-size: 28px; font-weight: bold; }
        QPushButton, QComboBox, QLineEdit { background: #493830; border: 1px solid #715548;
          border-radius: 6px; padding: 7px; }
        QPushButton:hover { background: #684b39; }
        QGroupBox { border: 1px solid #634c40; border-radius: 8px; margin-top: 12px; padding: 10px; }
        QSlider::groove:horizontal { background: #624b3e; height: 5px; }
        QSlider::handle:horizontal { background: #e5aa70; width: 13px; margin: -5px 0; border-radius: 6px; }
        """)
        prefs = self.lib.get("volumes",[80,70])
        self.sliders["Music volume"].setValue(prefs[0])
        self.sliders["Atmosphere volume"].setValue(prefs[1])
        self.update_mix()

    def add_slider(self, form, name, value, low, high, callback):
        slider = QSlider(Qt.Horizontal)
        slider.setRange(low,high)
        slider.setValue(value)
        slider.valueChanged.connect(callback)
        self.sliders[name] = slider
        form.addRow(name,slider)
    def select_preset(self, name):
        if name in PRESETS:
            self.prompt.setText(PRESETS[name])
            self.apply_mood()
    def apply_mood(self):
        self.mood_request += 1
        request = self.mood_request
        prompt = self.prompt.text()
        if self.use_ollama.isChecked():
            import threading
            from .ollama import interpret_local
            model = self.model.text().strip()
            self.lib.put("ollama_model", model)
            self.status.setText("Interpreting mood with local Ollama…")
            def work():
                scene, warning = interpret_local(prompt, model)
                try:
                    self.mood_signals.finished.emit(request, scene, warning)
                except RuntimeError:
                    pass  # Window closed while the request was running.
            threading.Thread(target=work, daemon=True).start()
        else:
            self.mood_finished(request, interpret(prompt), None)

    def mood_finished(self, request, scene, warning):
        if request != self.mood_request:
            return
        self.scene = self.lib.learned(scene)
        self.seed = secrets.randbelow(2**31)
        self.sync()
        self.restart()
        if warning:
            self.status.setText(warning)
    def visual_settings(self):
        return self.scene, self.visual_prompt, self.crt
    def set_crt(self, value):
        self.crt = value
        self.lib.put("crt", value)
        self.viz.update()
    def fullscreen_scene(self):
        self.scene_dialog = SceneDialog(self)
        self.scene_dialog.showFullScreen()
    def sync(self):
        self.visual_prompt = self.prompt.text()
        self.viz.update()
        values = {"Tempo":round(self.scene.bpm)}
        values.update({k.title():round(v*100) for k,v in self.scene.layers.items()})
        values.update({k.title():round(v*100) for k,v in self.scene.instruments.items()})
        for key,v in values.items():
            self.sliders[key].blockSignals(True)
            self.sliders[key].setValue(v)
            self.sliders[key].blockSignals(False)
    def toggle(self):
        self.player.set_playing(not self.player.playing)
        self.play.setText("Pause" if self.player.playing else "Play")
        self.status.setText("Playing" if self.player.playing else "Paused")
    def restart(self):
        self.player.configure(self.scene,self.seed)
        from dataclasses import asdict
        self.lib.put("seed",self.seed)
        self.lib.put("last_scene",asdict(self.scene))
        self.lib.put("last_prompt",self.prompt.text())
        self.status.setText(f"Arrangement {self.seed}")
    def regenerate(self):
        self.mood_request += 1
        self.seed = secrets.randbelow(2**31)
        self.restart()
    def update_mix(self):
        a,b = (self.sliders[k].value() for k in ("Music volume","Atmosphere volume"))
        self.player.volumes(a/100,b/100)
        self.lib.put("volumes",[a,b])
    def tempo_change(self,v):
        self.scene.bpm = v
        self.debounce.start(300)
    def layer_change(self,k,v):
        self.scene.layers[k] = v/100
        self.player.configure(self.scene,self.seed,restart=False)
    def instrument_change(self,k,v):
        self.scene.instruments[k] = v/100
        self.debounce.start(300)
    def rate(self,score):
        self.lib.rate(self.seed,score,self.scene)
        self.status.setText("Feedback saved locally")
    def refresh_saved(self):
        self.saved.clear()
        self.saved.addItems(self.lib.names())
    def save(self):
        name,ok = QInputDialog.getText(self,"Save soundscape","Name")
        if ok and name.strip():
            self.lib.save(name.strip(),self.scene,self.seed,self.prompt.text())
            self.refresh_saved()
            self.saved.setCurrentText(name.strip())
    def load(self):
        self.mood_request += 1
        if self.saved.currentText():
            data = self.lib.load(self.saved.currentText())
            self.scene, self.seed = data["scene"],data["seed"]
            self.prompt.setText(data["prompt"])
            self.sync()
            self.restart()
    def export(self):
        path,_ = QFileDialog.getSaveFileName(self,"Export 5 minutes","Afterhours.wav","WAV (*.wav);;FLAC (*.flac)")
        if path:
            from .export import render
            try:
                render(path,self.scene,self.seed,
                       music_volume=self.sliders["Music volume"].value()/100,
                       ambience_volume=self.sliders["Atmosphere volume"].value()/100)
                self.status.setText("Export complete")
            except Exception as exc:
                QMessageBox.warning(self,"Export failed",str(exc))
    def tick(self):
        self.viz.update()
        if self.scene_dialog and self.scene_dialog.isVisible():
            self.scene_dialog.view.update()
        if self.player.error:
            self.status.setText("Audio error: "+self.player.error)
            self.play.setText("Play")
    def closeEvent(self,event):
        from dataclasses import asdict
        self.lib.put("last_scene",asdict(self.scene))
        self.lib.put("last_prompt",self.prompt.text())
        self.player.close()
        self.lib.close()
        event.accept()

def run():
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    app.exec()
