import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def local_now():
    return datetime.now(ZoneInfo(os.environ.get("VISION_TIMEZONE", "Europe/Istanbul")))


def display_time(value: str):
    moment = datetime.fromisoformat(value).replace(tzinfo=timezone.utc)
    return moment.astimezone(local_now().tzinfo).strftime("%d/%m/%Y %H:%M")
