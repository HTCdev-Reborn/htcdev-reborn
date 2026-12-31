#!/usr/bin/env python3
import fcntl
import http.client
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

HOME = pathlib.Path.home()
ARCHIVE = pathlib.Path(os.environ.get("ARCHIVE_DIR", HOME / "H-Vault/archive"))
CONFIG = HOME / ".config/htcdev-reborn/status.json"
CACHE = HOME / ".cache/htcdev-reborn-status.json"
RCLONE = HOME / ".local/bin/rclone"
AGENT = "status-reporter/1.0"
ITEM = "htcdev-reborn-files-part-{:02d}"
RECHECK = 600
WINDOW = 6 * 3600
IA_WINDOW = 2 * 3600
LOG_ROWS = 60


def tail(path, size):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            start = max(0, f.tell() - size)
            f.seek(start)
            text = f.read().decode("utf-8", "replace").replace("\r", "\n")
            return text.partition("\n")[2] if start else text
    except OSError:
        return ""


def fetch(url, data=None, headers=None, method="GET"):
    req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()


def htcdev_up():
    for page in ("", "bootloader/"):
        try:
            req = urllib.request.Request("https://www.htcdev.com/" + page, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                if b'id="footer_container"' in r.read():
                    return True
        except (OSError, ValueError, http.client.HTTPException):
            pass
    return False


def running(pattern):
    return subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", pattern], capture_output=True).returncode == 0


def load_parts():
    parts = {}
    for f in sorted((ARCHIVE / "ia_staging").glob("SHA256SUMS_part-*.txt")):
        names = [line.split("  ", 1)[1].strip() for line in f.read_text(encoding="utf-8").splitlines() if "  " in line]
        parts[int(f.stem.rsplit("-", 1)[1])] = names
    return parts


def check_drive(files):
    out = subprocess.run([str(RCLONE), "lsjson", "htcdev_drive:files", "--files-only", "--no-modtime", "--no-mimetype", "--fast-list"],
                         capture_output=True, text=True, timeout=300, check=True).stdout
    return sorted({r["Name"] for r in json.loads(out) if files.get(r["Name"]) == r["Size"]})


def check_part(number, names, files):
    found = json.loads(fetch("https://archive.org/metadata/" + ITEM.format(number))).get("files", [])
    names = set(names)
    return {r["name"]: int(r.get("mtime") or 0) for r in found
            if r.get("name") in names and files.get(r["name"]) == int(r.get("size") or -1)}


def drive_log(files):
    text = tail(ARCHIVE / "upload_gdrive.log", 400000)
    text = text.rsplit("=== Starting", 1)[-1]
    stamp = lambda s: int(time.mktime(time.strptime(s, "%Y/%m/%d %H:%M:%S")))
    copied = {name: stamp(when) for when, name in re.findall(r"^(\d{4}/\d\d/\d\d \d\d:\d\d:\d\d) INFO\s+: files/(.+?): Copied", text, re.M) if name in files}
    unit = {"KiB": 1 << 10, "MiB": 1 << 20, "GiB": 1 << 30}
    points = [(stamp(when), float(n) * unit[u]) for when, n, u in
              re.findall(r"^(\d{4}/\d\d/\d\d \d\d:\d\d:\d\d) INFO\s+:\s+([\d.]+) ([KMG]iB) / ", text, re.M)]
    points = [p for p in points if p[0] > time.time() - WINDOW]
    rate = 0
    if len(points) > 1 and points[-1][0] - points[0][0] >= 300:
        rate = max(0, (points[-1][1] - points[0][1]) / (points[-1][0] - points[0][0]))
    return copied, rate


def uploading_now(files):
    now = {}
    for log in ARCHIVE.glob("upload_ia*.log"):
        if time.time() - log.stat().st_mtime < 300:
            rows = re.findall(r"uploading (.+?):\s+(\d+)%", tail(log, 6000))
            if rows and rows[-1][0] in files:
                now[rows[-1][0]] = int(rows[-1][1])
    return [{"name": n, "percent": p} for n, p in sorted(now.items())]


def summary(done, files, rate, active):
    size = sum(files[n] for n in done)
    left = sum(files.values()) - size
    state = "complete" if len(done) == len(files) else "uploading" if active else "paused"
    return {"state": state, "files": len(done), "bytes": size, "rate": int(rate) if state == "uploading" else 0,
            "left": int(left / rate) if rate and state == "uploading" else None}


def build(cache):
    now = time.time()
    files = {p.name: p.stat().st_size for p in (ARCHIVE / "files").iterdir()
             if p.is_file() and not p.name.endswith(".part") and not p.name.startswith(".")}
    parts = load_parts()

    if now - cache.get("checked", 0) >= RECHECK:
        try:
            cache["drive"] = check_drive(files)
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            print("Google Drive check failed:", type(e).__name__, file=sys.stderr)
        online = cache.setdefault("ia", {})
        for number, names in parts.items():
            try:
                online[str(number)] = check_part(number, names, files)
            except (OSError, ValueError) as e:
                print("Internet Archive check failed:", number, type(e).__name__, file=sys.stderr)
        cache["checked"] = now

    copied, drive_rate = drive_log(files)
    drive_done = {n for n in cache.get("drive", []) if n in files} | set(copied)
    ia_done = {n: t for found in cache.get("ia", {}).values() for n, t in found.items() if n in files}
    since = now - IA_WINDOW
    ia_rate = sum(files[n] for n, t in ia_done.items() if t > since) / IA_WINDOW

    ia = summary(ia_done, files, ia_rate, running(r"hv_ia_(upload|parallel)\.py|upload htcdev-reborn-files-part"))
    ia["now"] = uploading_now(files) if ia["state"] == "uploading" else []
    ia["parts"] = [{"part": number, "files": len(cache.get("ia", {}).get(str(number), {})), "of": len(names),
                    "bytes": sum(files.get(n, 0) for n in cache.get("ia", {}).get(str(number), {})),
                    "total": sum(files.get(n, 0) for n in names)} for number, names in parts.items()]
    log = [{"time": t, "to": to, "name": n, "bytes": files[n]} for to, rows in (("drive", copied), ("ia", ia_done)) for n, t in rows.items() if t]
    log.sort(key=lambda r: (-r["time"], r["name"]))
    return {"time": int(now), "htcdev": htcdev_up(), "total": {"files": len(files), "bytes": sum(files.values())},
            "drive": summary(drive_done, files, drive_rate, running("rclone copy")), "ia": ia, "log": log[:LOG_ROWS]}


def main():
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    lock = open(CACHE.with_suffix(".lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return 0
    try:
        cache = json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    report = build(cache)
    CACHE.write_text(json.dumps(cache), encoding="utf-8")
    if "--print" in sys.argv:
        print(json.dumps(report, indent=1))
        return 0
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    fetch(config["url"], json.dumps(report).encode(), {"Authorization": "Bearer " + config["token"], "Content-Type": "application/json"}, "PUT")
    return 0


if __name__ == "__main__":
    sys.exit(main())
