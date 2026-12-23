"""Container entry point: train, evaluate or serve."""
import sys

import evaluate
import serve
import train

COMMANDS = {"train": train.main, "evaluate": evaluate.main, "serve": serve.main}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        raise SystemExit(f"usage: main.py {{{'|'.join(COMMANDS)}}}")
    COMMANDS[sys.argv[1]](sys.argv[2:])
