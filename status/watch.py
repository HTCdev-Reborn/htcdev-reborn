#!/usr/bin/env python3
import getpass
import http.client
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

from report import fetch, htcdev_up

REPO = "HTCdev-Reborn/HTCdev-Reborn.github.io"
RUN = "https://api.github.com/repos/" + REPO + "/actions/workflows/watch.yml/dispatches"
CLOSED = "https://htcdev-reborn.github.io/closed.json"
TOKEN = pathlib.Path.home() / ".config/htcdev-reborn/github.token"
LAST = pathlib.Path.home() / ".cache/htcdev-reborn-watch"
WAIT = 840


def start(token, dry_run):
    body = json.dumps({"ref": "main", "inputs": {"dry_run": "true" if dry_run else "false"}}).encode()
    fetch(RUN, body, {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                      "Content-Type": "application/json"}, "POST")


def save_token():
    token = getpass.getpass("Paste the GitHub token (it stays hidden), then press Enter: ").strip()
    try:
        start(token, True)
    except urllib.error.HTTPError as e:
        print("GitHub refused the token (error %d). Nothing was saved." % e.code)
        return 1
    except (OSError, ValueError, http.client.HTTPException) as e:
        print("Could not use the token (%s). Nothing was saved." % type(e).__name__)
        return 1
    TOKEN.parent.mkdir(parents=True, exist_ok=True)
    new = TOKEN.with_suffix(".new")
    new.unlink(missing_ok=True)
    with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        f.write(token + "\n")
    new.replace(TOKEN)
    print("The token works and is saved. A test check has started on GitHub.")
    return 0


def main():
    if "--token" in sys.argv:
        return save_token()
    marked = bool(json.loads(fetch(CLOSED + "?" + str(int(time.time())))).get("offline"))
    up = htcdev_up()
    if not up:
        fetch("https://example.com/")
    print(time.strftime("%Y-%m-%d %H:%M:%S"), "up" if up else "down", "marked offline" if marked else "marked online")
    if up != marked:
        return 0
    if LAST.exists() and time.time() - LAST.stat().st_mtime < WAIT:
        return 0
    start(TOKEN.read_text(encoding="utf-8").strip(), False)
    LAST.parent.mkdir(parents=True, exist_ok=True)
    LAST.touch()
    print("Started the check on GitHub")
    return 0


if __name__ == "__main__":
    sys.exit(main())
