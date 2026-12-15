import argparse
from .mood import interpret, PRESETS

def main():
    p = argparse.ArgumentParser(description="Afterhours procedural radio")
    sub = p.add_subparsers(dest="command")
    r = sub.add_parser("render", help="Render a WAV or FLAC file")
    r.add_argument("output")
    r.add_argument("--mood", default=PRESETS["Snow & fireplace"])
    r.add_argument("--seed", type=int, default=42)
    r.add_argument("--seconds", type=float, default=300)
    r.add_argument("--sample-rate", type=int, default=22050)
    r.add_argument("--ollama-model", help="Optional locally installed Ollama model")
    sub.add_parser("gui", help="Open desktop interface")
    args = p.parse_args()
    if args.command == "render":
        from .export import render
        scene = interpret(args.mood)
        if args.ollama_model:
            import sys
            from .ollama import interpret_local
            scene, warning = interpret_local(args.mood, args.ollama_model)
            if warning:
                print(warning, file=sys.stderr)
        render(args.output, scene, args.seed, args.seconds, args.sample_rate)
    else:
        from .ui import run
        run()

if __name__ == "__main__":
    main()
