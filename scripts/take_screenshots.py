"""Start the Streamlit app, take screenshots with a headless browser, stop the app.

Run: python scripts/take_screenshots.py --browser "<path to msedge.exe or chrome>"
The console shows the walkthrough ticket from reports/walkthrough_example.json.
"""

import argparse
import json
import subprocess  # nosec B404 - starts the local app and a local browser with fixed arguments
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"


def wait_for(url: str, seconds: int = 60) -> None:
    """Wait until the app answers on the given URL."""
    for _ in range(seconds):
        try:
            urllib.request.urlopen(url, timeout=2)  # nosec B310 - fixed localhost URL
            return
        except OSError:
            time.sleep(1)
    raise SystemExit(f"app did not start at {url}")


def shoot(browser: str, url: str, target: Path, height: int) -> None:
    """Load the page in a headless browser, give it time to render, save a PNG."""
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                f"--user-data-dir={profile}",  # nosec B603
                f"--window-size=1400,{height}",
                "--virtual-time-budget=30000",
                "--hide-scrollbars",
                f"--screenshot={target}",
                url,
            ],
            check=True,
            timeout=120,
        )
    print("wrote", target.relative_to(ROOT))


def main() -> None:
    """Take the agent console and impact page screenshots."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", required=True)
    parser.add_argument("--port", default="8599")
    args = parser.parse_args()
    example = json.loads((ROOT / "reports" / "walkthrough_example.json").read_text(encoding="utf-8"))
    app = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app/streamlit_app.py",  # nosec B603
            "--server.port",
            args.port,
            "--server.headless",
            "true",
        ],
        cwd=ROOT,
    )
    try:
        base = f"http://localhost:{args.port}"
        wait_for(base)
        SHOTS.mkdir(parents=True, exist_ok=True)
        shoot(
            args.browser,
            f"{base}/?mode={example['mode']}&ticket={example['ticket_id']}",
            SHOTS / "agent_console.png",
            1250,
        )
        shoot(args.browser, f"{base}/impact", SHOTS / "impact.png", 1700)
    finally:
        app.terminate()


if __name__ == "__main__":
    main()
