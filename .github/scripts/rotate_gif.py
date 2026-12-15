import random
import re
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo


REPO_ROOT = Path(__file__).resolve().parents[2]
KOLKATA = ZoneInfo("Asia/Kolkata")
FALLBACK_SRC = "assets/lain-experiments.webp"
FALLBACK_ALT = "Lain from Serial Experiments Lain"
GIF_BLOCK = re.compile(
    r"^(?P<indent>[ \t]*)<!-- profile-gif-slot: (?P<slot>[^\s;]+)"
    r"(?:; seen=(?P<seen>\S*))? -->\n"
    r'(?P=indent)<img src="(?P<src>[^"]+)" alt="[^"]*"(?P<layout>[^>\n]*>)$',
    re.MULTILINE,
)


def rotation_slot(now):
    # Each image gets twelve hours, starting 12:17:24 AM and 12:17:24 PM (IST).
    offset = timedelta(minutes=17, seconds=24)
    local_time = now.astimezone(KOLKATA) - offset
    slot_start = local_time.replace(
        hour=local_time.hour // 12 * 12, minute=0, second=0, microsecond=0
    ) + offset
    return slot_start.isoformat(timespec="seconds")


def rotate_gif(repo_root, now):
    readme_path = repo_root / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    block = GIF_BLOCK.search(readme)
    if block is None:
        raise ValueError("Could not find the profile GIF block in README.md")

    slot = rotation_slot(now)
    if block["slot"] != "pending" and block["slot"] >= slot:
        print(f"The profile GIF was already selected for {block['slot']}.")
        return

    candidates = {
        f"gifs/{quote(gif.name)}": re.sub(r"[-_]+", " ", gif.stem).strip().title()
        for gif in (repo_root / "gifs").glob("*")
        if gif.is_file() and gif.suffix.lower() == ".gif"
    }
    current = block["src"]
    history = block["seen"]
    if history is None:
        # README versions without a history marker only record the current GIF.
        history = current if current.startswith("gifs/") else ""
    shown_today = history.split(",") if history and block["slot"][:10] == slot[:10] else []

    unseen = [src for src in candidates if src not in shown_today]
    if unseen:
        alternatives = [src for src in unseen if src != current]
        src = random.choice(alternatives or unseen)
        shown_today.append(src)
    elif current in candidates:
        src = current
    else:
        src = FALLBACK_SRC

    alt = escape(candidates.get(src, FALLBACK_ALT), quote=True)
    indent = block["indent"]
    history = ",".join(shown_today)
    replacement = (
        f"{indent}<!-- profile-gif-slot: {slot}; seen={history} -->\n"
        f'{indent}<img src="{src}" alt="{alt}"{block["layout"]}'
    )
    readme_path.write_text(
        readme[:block.start()] + replacement + readme[block.end():], encoding="utf-8"
    )
    action = "Kept" if src == current else "Selected"
    print(f"{action} {src} for {slot}.")


if __name__ == "__main__":
    rotate_gif(REPO_ROOT, datetime.now(timezone.utc))
