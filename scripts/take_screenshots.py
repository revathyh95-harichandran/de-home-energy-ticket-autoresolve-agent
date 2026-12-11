"""Start the Streamlit app, take screenshots with a headless browser, stop the app.

Run: python scripts/take_screenshots.py --browser "<path to msedge.exe or chrome>"
The console shows the walkthrough ticket from reports/walkthrough_example.json.
"""

import argparse
import asyncio
import base64
import json
import subprocess  # nosec B404 - starts the local app and a local browser with fixed arguments
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from tornado.websocket import websocket_connect

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
DEBUG_PORT = 9333


def wait_for(url: str, seconds: int = 60) -> bytes:
    """Wait until the URL answers and return the body."""
    for _ in range(seconds):
        try:
            return urllib.request.urlopen(url, timeout=2).read()  # nosec B310 - fixed localhost URL
        except OSError:
            time.sleep(1)
    raise SystemExit(f"nothing answered at {url}")


class Browser:
    """A tiny client for the browser's debugging protocol: navigate, wait, capture."""

    def __init__(self, socket) -> None:
        """Keep the open websocket and a message counter."""
        self.socket = socket
        self.next_id = 0

    async def call(self, method: str, **params) -> dict:
        """Send one command and wait for its answer (events in between are skipped)."""
        self.next_id += 1
        await self.socket.write_message(json.dumps({"id": self.next_id, "method": method, "params": params}))
        while True:
            message = json.loads(await self.socket.read_message())
            if message.get("id") == self.next_id:
                return message.get("result", {})

    async def shoot(self, url: str, target: Path, height: int, settle_s: int) -> None:
        """Load the page, wait until Streamlit has drawn it, save a PNG."""
        await self.call(
            "Emulation.setDeviceMetricsOverride", width=1400, height=height, deviceScaleFactor=1, mobile=False
        )
        await self.call("Page.navigate", url=url)
        await asyncio.sleep(settle_s)
        shot = await self.call("Page.captureScreenshot", format="png")
        target.write_bytes(base64.b64decode(shot["data"]))
        print("wrote", target.relative_to(ROOT))


async def take_all(base: str, example: dict) -> None:
    """Warm up both pages once, then take the two screenshots."""
    pages = json.loads(wait_for(f"http://127.0.0.1:{DEBUG_PORT}/json/list"))
    page = next(p for p in pages if p["type"] == "page")
    browser = Browser(await websocket_connect(page["webSocketDebuggerUrl"], max_message_size=64 * 1024 * 1024))
    await browser.call("Page.enable")
    console = f"{base}/?mode={example['mode']}&ticket={example['ticket_id']}"
    # The first visit of each page imports the libraries and fills the caches; only the second is kept.
    for url in (console, f"{base}/impact"):
        await browser.call("Page.navigate", url=url)
        await asyncio.sleep(25)
    SHOTS.mkdir(parents=True, exist_ok=True)
    await browser.shoot(console, SHOTS / "agent_console.png", 1250, 15)
    await browser.shoot(f"{base}/impact", SHOTS / "impact.png", 1700, 15)


def start(command: list[str]) -> subprocess.Popen:
    """Start a background process from the project folder."""
    return subprocess.Popen(command, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # nosec B603


def main() -> None:
    """Start the app and a headless browser, take the screenshots, stop both."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", required=True)
    parser.add_argument("--port", default="8599")
    args = parser.parse_args()
    example = json.loads((ROOT / "reports" / "walkthrough_example.json").read_text(encoding="utf-8"))
    app = start([sys.executable, "-m", "streamlit", "run", "app/streamlit_app.py", "--server.port", args.port])
    with tempfile.TemporaryDirectory() as profile:
        browser = start(
            [
                args.browser,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                f"--remote-debugging-port={DEBUG_PORT}",
                f"--user-data-dir={profile}",
                "about:blank",
            ]
        )
        try:
            base = f"http://localhost:{args.port}"
            wait_for(base)
            asyncio.run(take_all(base, example))
        finally:
            browser.terminate()
            app.terminate()
            browser.wait(timeout=30)


if __name__ == "__main__":
    main()
