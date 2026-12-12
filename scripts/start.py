import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = Path(os.getenv("MODEL_PATH", ROOT / "ml" / "model.pkl"))


def run(script):
    subprocess.run([sys.executable, str(ROOT / script)], check=True)


def main():
    run("scripts/load_data.py")
    run("scripts/load_domains.py")

    if MODEL_PATH.exists():
        print(f"Model zaten mevcut, eğitim atlandı: {MODEL_PATH}")
    else:
        run("ml/train.py")

    os.execvp("gunicorn", [
        "gunicorn",
        "--chdir", str(ROOT / "app"),
        "--bind", "0.0.0.0:5000",
        "--workers", "2",
        "--access-logfile", "-",
        "app:app",
    ])


if __name__ == "__main__":
    main()