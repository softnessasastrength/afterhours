# Afterhours

A local Linux desktop radio that synthesizes original lo-fi arrangements and environmental soundscapes. No samples, model, account, network service or GPU are required at runtime.

## Ubuntu

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip libportaudio2 libsndfile1 libgl1 libegl1 libxkbcommon0 libxcb-cursor0
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e '.[test]'
afterhours
```

## Arch Linux

```bash
sudo pacman -S python python-pip portaudio libsndfile mesa libxkbcommon xcb-util-cursor
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e '.[test]'
afterhours
```

Run these commands from the repository directory. Python 3.10 or newer is required. Qt wheels require a supported Linux architecture and compatible glibc. For a headless machine, use the render command without opening the GUI.

## Use

Enter a description and select **Apply mood**, or choose a preset. Play starts the audio device. Regenerate creates a new seeded arrangement. Mix, atmosphere and instrument sliders adjust the sound. Tempo and instrument changes crossfade into a new arrangement. Like and Dislike record local feedback that gently adjusts future interpreted scenes. Save and Load store named scenes and seeds. Export writes five minutes of stereo PCM audio.

```bash
afterhours render snowy.wav --seconds 300 --seed 42
afterhours render rain.flac --mood 'Light rain against the window while reading' --seconds 120
python -m pytest -q
python scripts/analyze.py demo/snowy-afternoon.wav
```

Preferences and feedback live in `$XDG_DATA_HOME/afterhours/library.sqlite3`, or `~/.local/share/afterhours/library.sqlite3` by default. Removing that file resets local preferences.

## Debian packages and CI

GitHub Actions runs the tests and builds an amd64 `.deb` on Ubuntu 24.04 for pushes to main, pull requests and manual runs. Download the package from the workflow run’s artifacts. Version tags such as `v0.1.0` also publish a GitHub Release after checking the package version matches `pyproject.toml`.

On Ubuntu 24.04 or a compatible newer system, install a downloaded package with

```bash
sudo apt install ./afterhours-radio_0.1.0_amd64.deb
afterhours
```

To build locally, activate the Python environment from the installation instructions and run

```bash
python -m pip install -e '.[test]' pyinstaller
scripts/build-deb.sh
```

The package bundles Python and Qt under `/opt/afterhours`. The package depends on system audio and graphics libraries. Packages built on newer distributions may require that distribution’s newer glibc. The CI build targets amd64 and Ubuntu 24.04.

## Pixel-art scenes

The animated room responds to the mood, weather layers and live audio level. Snow and rain move across the window, and the fireplace flickers when enabled. Without a fireplace, the room shows a bookshelf. Use **Fullscreen scene** for a distraction-free view and press Escape to leave. CRT scanlines can be toggled and are saved locally.

## Optional local Ollama

Install Ollama using the [official Linux instructions](https://ollama.com/download/linux). Start its service if it is not already running, then download a local model.

```bash
ollama pull llama3.2:3b
# Only if the service is not already running
ollama serve
```

In Afterhours, check **Use local Ollama**, enter the installed model name and select **Apply mood**. The app requests structured musical parameters from `127.0.0.1:11434` in a background thread. If the service or response fails, it uses the keyword interpreter and shows a warning. The app rejects model names containing `cloud`. Model downloads require internet access. Local inference can use significant RAM and CPU.

For command-line rendering

```bash
afterhours render rain.wav --mood 'Rain against a window at midnight' --ollama-model llama3.2:3b
```

The scene parameters returned by a model can vary between model versions and runs. The seed reproduces the music given the same resulting scene and software versions. For fully deterministic prompt interpretation, leave Ollama disabled.

## Demonstration

[Snowy afternoon WAV](demo/snowy-afternoon.wav) is 300 seconds, stereo, 22,050 Hz, 16-bit PCM. It was generated with the default snowy-afternoon prompt and seed 42. Measurements are in [analysis.json](demo/analysis.json). Regenerate it with the first render command above. Exact floating-point output can vary across NumPy/SciPy versions and platforms.

## Design and limitations

- `music.py` generates chord voicings, bass, melodies and percussion bar by bar. Synthesized voices approximate Rhodes, piano and muted guitar with additive and frequency-modulated oscillators. They are not sampled instrument recordings. The engine carries note tails across bars.
- `ambience.py` maintains independent filtered noise, transient and wind modulation states. No short recorded loops are used. The mix uses soft saturation and smoothed gain changes.
- `mood.py` interprets English keywords deterministically. Unknown descriptions use neutral defaults. Optional Ollama interpretation is described below.
- `playback.py` uses PortAudio through sounddevice. On Linux, use a working ALSA default device routed through PipeWire or PulseAudio, or another PortAudio-supported output. Device availability and routing depend on the host. Pause silences the stream while the arrangement continues advancing.
- `storage.py` stores scene feedback in SQLite and applies bounded weighted adjustments when a mood is applied. Feedback does not train a model.
- `snap/snapcraft.yaml` is a development-grade Snapcraft configuration using the GNOME extension. Build with `snapcraft` on a supported Snapcraft host. The configuration has not been built or installed in this environment.

## Verification

The automated tests cover Ollama response handling and fallback using mocked requests, interpretation, seeded synthesis, layer isolation, WAV/FLAC export, SQLite and playback with a simulated output stream. The Qt window was exercised using the offscreen platform. The demo analysis measures peak, RMS, full-scale samples, adjacent-sample differences and correlations between short fingerprints at one-second intervals. One pair exceeded 0.95 correlation. These checks can flag possible repetition and discontinuities, but do not establish subjective sound quality. A real Ollama model was unavailable in the development environment. The recording was not auditioned. The development environment lacked an installed PortAudio library and an audio output device, so real hardware playback and desktop audio routing remain unverified.

## Licensing

The source is MIT licensed. All demo audio is generated by the included synthesis code without third-party samples or SoundFonts. Dependencies retain their own licenses, including Qt/PySide6 under its applicable LGPL/GPL or commercial terms. Review dependency licenses before redistributing packaged binaries.
