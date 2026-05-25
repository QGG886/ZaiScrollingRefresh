#!/usr/bin/env python3
import os
import sys
import time
from datetime import datetime

import requests

API_URL = "https://open.bigmodel.cn/api/coding/paas/v4/chat/completions"
MODEL = "glm-5.1"
POLL_INTERVAL_SECONDS = 60
REQUEST_TIMEOUT_SECONDS = 30
ENV_FILE = os.path.join(os.path.dirname(__file__), ".env")

DEFAULT_TRIGGER_TIMES = {"05:02", "10:07", "15:12", "20:17"}


def get_trigger_times() -> set[str]:
    raw = os.getenv("TRIGGER_TIMES")
    if not raw:
        return DEFAULT_TRIGGER_TIMES
    times = {t.strip() for t in raw.split(",") if t.strip()}
    for t in times:
        if len(t) != 5 or t[2] != ":":
            log(f"警告: 忽略无效时间格式 '{t}'，期望格式 HH:MM")
    return {t for t in times if len(t) == 5 and t[2] == ":"} or DEFAULT_TRIGGER_TIMES


def load_env_file() -> None:
    if not os.path.exists(ENV_FILE):
        return

    with open(ENV_FILE, encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"\''))


def log(message: str) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)


def get_api_key() -> str:
    api_key = os.getenv("BIGMODEL_API_KEY")
    if not api_key:
        raise RuntimeError("Missing environment variable BIGMODEL_API_KEY")
    return api_key


def is_scheduled_time(now: datetime) -> bool:
    return now.strftime("%H:%M") in get_trigger_times()


def trigger_refresh(action: str = "刷新") -> bool:
    response = requests.post(
        API_URL,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {get_api_key()}"},
        json={"model": MODEL, "messages": [{"role": "user", "content": "ping"}], "max_tokens": 10},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    if response.ok:
        log(f"{action}成功")
        return True

    detail = response.text[:200].replace("\n", " ")
    log(f"{action}失败: HTTP {response.status_code} {detail}")
    return False


def run_once(now: datetime | None = None) -> bool:
    now = now or datetime.now()
    if not is_scheduled_time(now):
        return False

    try:
        return trigger_refresh()
    except requests.RequestException as error:
        log(f"刷新失败: {error}")
        return False


def main() -> None:
    load_env_file()
    get_api_key()
    log("BigModel 定时刷新服务已启动")
    trigger_refresh("启动验证")

    while True:
        run_once()
        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("服务已停止")
    except RuntimeError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
