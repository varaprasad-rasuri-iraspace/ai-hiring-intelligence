"""Render cron entrypoint to drain queued async tasks."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request


def _get_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def _post_json(url: str, headers: dict[str, str]) -> dict:
    request = urllib.request.Request(url, method="POST", headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read().decode("utf-8")
        if not body:
            return {}
        return json.loads(body)


def main() -> int:
    base_url = _get_env("BACKEND_PUBLIC_URL").rstrip("/")
    token = _get_env("HEALTH_CHECK_TOKEN")
    worker_url = f"{base_url}/tasks/worker/process-evaluate-next"
    headers = {"x-health-check-token": token}

    max_iterations = int(os.environ.get("WORKER_CRON_MAX_ITERATIONS", "10"))
    processed = 0

    for _ in range(max_iterations):
        try:
            payload = _post_json(worker_url, headers)
        except urllib.error.HTTPError as exc:
            print(f"Worker cron HTTP error: {exc.code} {exc.reason}", file=sys.stderr)
            return 1
        except urllib.error.URLError as exc:
            print(f"Worker cron URL error: {exc}", file=sys.stderr)
            return 1
        except json.JSONDecodeError as exc:
            print(f"Worker cron invalid JSON response: {exc}", file=sys.stderr)
            return 1

        message = str(payload.get("message", ""))
        status = str(payload.get("status", ""))
        queue_empty = bool(payload.get("queue_empty", False))

        print(json.dumps(payload, sort_keys=True))

        if status in {"completed", "failed"}:
            processed += 1

        if queue_empty or message == "No queued tasks":
            break

    print(f"Worker cron finished. processed={processed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
