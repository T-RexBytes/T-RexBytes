import random
import re
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo


REPO_ROOT = Path(__file__).resolve().parents[2]
KOLKATA = ZoneInfo("Asia/Kolkata")
GIF_BLOCK = re.compile(
    r"^(?P<indent>[ \t]*)<!-- profile-gif-slot: (?P<slot>\S+) -->\n"
    r'(?P=indent)<img src="(?P<src>[^"]+)" alt="[^"]*"(?P<layout>[^>\n]*>)$',
    re.MULTILINE,
)


def rotation_slot(now):
    # The hourly workflow is scheduled at :24 IST. Each image gets six hours.
    local_time = now.astimezone(KOLKATA) - timedelta(minutes=24)
    slot_start = local_time.replace(
        hour=local_time.hour // 6 * 6, minute=24, second=0, microsecond=0
    )
    return slot_start.isoformat(timespec="minutes")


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
    if not candidates:
        candidates["assets/lain-experiments.webp"] = "Lain from Serial Experiments Lain"

    other_images = [src for src in candidates if src != block["src"]]
    src = random.choice(other_images or list(candidates))
    alt = escape(candidates[src], quote=True)
    indent = block["indent"]
    replacement = (
        f"{indent}<!-- profile-gif-slot: {slot} -->\n"
        f'{indent}<img src="{src}" alt="{alt}"{block["layout"]}'
    )
    readme_path.write_text(
        readme[:block.start()] + replacement + readme[block.end():], encoding="utf-8"
    )
    print(f"Selected {src} for {slot}.")


if __name__ == "__main__":
    rotate_gif(REPO_ROOT, datetime.now(timezone.utc))
