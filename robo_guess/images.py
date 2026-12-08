"""Pictures of the people, downloaded from Wikimedia Commons.

Only freely licensed pictures (public domain, CC0, CC BY, CC BY-SA) are used.
Author and licence of every picture are stored in `data/images/credits.json`
and shown in the game under the picture.

Download all missing pictures once (needs internet):
    python -m robo_guess.images
The game also downloads missing pictures in the background when it starts.
Without a picture the game shows the person's initials instead.
"""

from __future__ import annotations

import json
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import config

IMAGE_DIR = config.DATA_DIR / "images"
CREDITS_FILE = IMAGE_DIR / "credits.json"
USER_AGENT = "RoboGuess/1.2 (school project quiz game; https://github.com/ElvionMalushaj/KI-Projekt-)"
FREE_LICENSES = re.compile(r"^(public domain|pd|cc0|cc[ -]by)", re.IGNORECASE)
THUMB_WIDTH = 330          # a standard Wikimedia thumbnail size

_lock = threading.Lock()


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def image_path(name: str) -> Path | None:
    for ext in (".jpg", ".png"):
        path = IMAGE_DIR / f"{slug(name)}{ext}"
        if path.exists():
            return path
    return None


def load_credits() -> dict:
    if CREDITS_FILE.exists():
        return json.loads(CREDITS_FILE.read_text(encoding="utf-8"))
    return {}


def _save_credit(name: str, credit: dict) -> None:
    with _lock:
        credits = load_credits()
        credits[name] = credit
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        CREDITS_FILE.write_text(json.dumps(credits, ensure_ascii=False, indent=1, sort_keys=True),
                                encoding="utf-8")


def _ssl_context() -> ssl.SSLContext:
    try:
        import certifi  # optional, fixes missing certificates on some macOS installs
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


PAUSE = 1.0          # seconds between two people (Wikimedia limits fast clients)
MAX_RETRIES = 4


class RateLimited(Exception):
    """Wikimedia keeps answering "429 Too Many Requests"."""


def _get(url: str, timeout: float = 10) -> bytes:
    """HTTP GET that waits and retries when the server says "too many requests"."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    delay = 5.0
    for _ in range(MAX_RETRIES):
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=_ssl_context()) as resp:
                return resp.read()
        except urllib.error.HTTPError as err:
            if err.code not in (429, 503):
                raise
            retry_after = err.headers.get("Retry-After", "")
            wait = float(retry_after) if retry_after.isdigit() else delay
            time.sleep(min(wait, 120))
            delay *= 2
    raise RateLimited(url)


def _api(host: str, **params) -> dict:
    params.update(action="query", format="json", formatversion="2")
    return json.loads(_get(f"https://{host}/w/api.php?" + urllib.parse.urlencode(params)))


def strip_html(text: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", text or "").split())


def find_image(title: str) -> dict | None:
    """Return {url, author, license, source} of a free lead picture, or None."""
    for lang in ("en", "de"):
        pages = _api(f"{lang}.wikipedia.org", titles=title, prop="pageimages", piprop="name",
                     redirects="1").get("query", {}).get("pages", [])
        file_name = pages[0].get("pageimage") if pages else None
        if file_name:
            break
    else:
        return None
    pages = _api("commons.wikimedia.org", titles=f"File:{file_name}", prop="imageinfo",
                 iiprop="url|extmetadata", iiurlwidth=str(THUMB_WIDTH)).get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing") or not pages[0].get("imageinfo"):
        return None          # not on Commons -> probably not freely licensed
    info = pages[0]["imageinfo"][0]
    meta = info.get("extmetadata", {})
    license_name = strip_html(meta.get("LicenseShortName", {}).get("value", ""))
    if not FREE_LICENSES.match(license_name):
        return None
    return {"url": info.get("thumburl") or info["url"],
            "author": strip_html(meta.get("Artist", {}).get("value", "")) or "unknown",
            "license": license_name,
            "source": info.get("descriptionurl", "")}


def download(name: str, wiki_title: str | None = None) -> bool:
    """Download the picture for `name`. Returns True if a picture is available."""
    if image_path(name):
        return True
    found = find_image(wiki_title or name)
    if not found:
        return False
    ext = ".png" if found["url"].lower().endswith(".png") else ".jpg"
    data = _get(found["url"], timeout=20)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    (IMAGE_DIR / f"{slug(name)}{ext}").write_bytes(data)
    _save_credit(name, {k: found[k] for k in ("author", "license", "source")})
    return True


def download_missing(people, on_done=None, verbose: bool = False) -> None:
    """Download pictures for all people that have none yet (errors are skipped)."""
    for person in people:
        if image_path(person.name):
            continue
        try:
            ok = download(person.name, person.wiki)
        except RateLimited:
            if verbose:
                print("Wikimedia asks us to slow down - try again later; missing pictures are loaded then.")
            return
        except Exception as exc:  # offline, timeout, SSL problem ...
            ok = False
            if verbose:
                print(f"  ! {person.name}: {exc}")
        if verbose:
            print(f"{'✓' if ok else '-'} {person.name}")
        time.sleep(PAUSE)        # be polite to the Wikimedia servers
        if ok and on_done:
            on_done(person.name)


def download_in_background(people, on_done=None) -> threading.Thread:
    thread = threading.Thread(target=download_missing, args=(list(people), on_done), daemon=True)
    thread.start()
    return thread


if __name__ == "__main__":
    from .data_loader import load_knowledge

    download_missing(load_knowledge().people, verbose=True)
    print(f"Pictures are in {IMAGE_DIR}")
