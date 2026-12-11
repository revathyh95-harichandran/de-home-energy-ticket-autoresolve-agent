"""Small client for an OpenAI-compatible chat endpoint, with a disk cache so no prompt is paid twice."""

import hashlib
import json
import os
import time
from pathlib import Path

import openai
from dotenv import load_dotenv


class LLMError(Exception):
    """The model gave no usable answer (timeout, error, no key, no cached answer)."""


class QuotaExhausted(LLMError):
    """The free-tier quota is used up; the eval stops and can resume later."""


class LLMClient:
    """Calls the model once per unique prompt and replays the stored answer after that."""

    def __init__(self, settings: dict, cache_dir: Path, offline: bool = False):
        """Read the settings; `offline=True` only replays answers from the cache."""
        load_dotenv()
        self.settings = settings
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.api_key = os.environ.get(settings.get("api_key_env", ""), "") or settings.get("api_key", "")
        self.offline = offline or not self.api_key
        self.last_call = 0.0
        self.live_calls = 0
        self.used_files: list[Path] = []  # cache files read or written, so they can become test fixtures
        self.client = None
        if not self.offline:
            # Newer Google keys are only accepted in Google's own header, so the key is sent there as well.
            headers = {"x-goog-api-key": self.api_key} if settings.get("provider") == "google" else None
            self.client = openai.OpenAI(base_url=settings["base_url"], api_key=self.api_key,
                                        timeout=settings["timeout_s"], max_retries=0, default_headers=headers)

    def cache_key(self, messages: list[dict]) -> str:
        """Hash the model id, temperature and messages; the same prompt gives the same key."""
        payload = json.dumps({"model": self.settings["model_id"], "temperature": self.settings["temperature"],
                              "messages": messages}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def chat_json(self, messages: list[dict]) -> tuple[dict, dict]:
        """Return (parsed JSON answer, call info). Raises LLMError when there is no usable answer."""
        path = self.cache_dir / f"{self.cache_key(messages)}.json"
        self.used_files.append(path)
        if path.exists():
            record = json.loads(path.read_text(encoding="utf-8"))
            record["cached"] = True
        elif self.offline:
            raise LLMError("no cached answer and no API key")
        else:
            record = self.call_with_retries(messages)
            path.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
            record["cached"] = False
        info = {k: record.get(k, 0) for k in ("latency_s", "tokens_in", "tokens_out")}
        info["cached"] = record["cached"]
        if record.get("error"):
            raise LLMError(record["error"])
        try:
            return json.loads(strip_fences(record["text"])), info
        except json.JSONDecodeError as exc:
            raise LLMError(f"invalid JSON: {exc}") from exc

    def call_with_retries(self, messages: list[dict]) -> dict:
        """Call the model; wait and retry on rate limits; timeouts are stored as an error answer."""
        wait = 4.0
        for _ in range(self.settings["max_retries"]):
            self.respect_rate_limit()
            started = time.perf_counter()
            try:
                response = self.client.chat.completions.create(
                    model=self.settings["model_id"], messages=messages,
                    temperature=self.settings["temperature"], response_format={"type": "json_object"})
            except openai.APITimeoutError:
                return {"error": "timeout", "latency_s": self.settings["timeout_s"]}
            except openai.RateLimitError:
                time.sleep(wait)
                wait *= 2
                continue
            except openai.APIStatusError as exc:
                if exc.status_code >= 500:
                    time.sleep(wait)
                    continue
                if exc.status_code in (401, 403, 404):
                    # Wrong key or model id: a setup problem, so it is not stored as the model's answer.
                    raise LLMError(f"setup error {exc.status_code}: check the key and model id") from exc
                return {"error": f"api error {exc.status_code}", "latency_s": time.perf_counter() - started}
            self.live_calls += 1
            usage = response.usage
            return {"text": response.choices[0].message.content or "",
                    "latency_s": round(time.perf_counter() - started, 3),
                    "tokens_in": usage.prompt_tokens if usage else 0,
                    "tokens_out": usage.completion_tokens if usage else 0}
        raise QuotaExhausted("rate limit still hit after all retries")

    def respect_rate_limit(self) -> None:
        """Sleep so we never send more requests per minute than the free tier allows."""
        gap = 60.0 / self.settings["requests_per_minute"]
        pause = self.last_call + gap - time.monotonic()
        if pause > 0:
            time.sleep(pause)
        self.last_call = time.monotonic()


def strip_fences(text: str) -> str:
    """Remove ```json fences that some models put around JSON."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        text = text.rsplit("```", 1)[0]
    return text.strip()
