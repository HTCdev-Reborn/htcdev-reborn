#!/usr/bin/env python3
import argparse
import concurrent.futures
import hashlib
import json
import pathlib
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 "
    "(HTCdev Reborn Archiver)"
)

CDX_PREFIXES = [
    "www.htcdev.com/images/uploads/*",
    "www.htcdev.com/devcenter/opensense-sdk/*",
    "www.htcdev.com/bootloader/*",
    "www.htcdev.com/resources/*",
    "dl4.htc.com/RomCode/*",
]

SKIP_PATTERNS = [
    re.compile(r"/S=[0-9a-f]{16,}/", re.I),
    re.compile(r"/devcenter/downloads/P\d+", re.I),
    re.compile(r"\?"),
]

_LOCK = threading.Lock()


def query_cdx(prefix: str, limit: int = 3000) -> list[tuple[str, str]]:
    params = urllib.parse.urlencode({
        "url": prefix,
        "output": "json",
        "fl": "original,mimetype",
        "collapse": "urlkey",
        "filter": "statuscode:200",
        "limit": str(limit),
    })
    url = f"https://web.archive.org/cdx/search/cdx?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            return [(row[0], row[1]) for row in data[1:]] if len(data) > 1 else []
    except Exception as e:
        print(f"[cdx err] {prefix}: {e}", flush=True)
        return []


def normalize_candidate(url: str) -> str | None:
    url = url.strip()
    if any(p.search(url) for p in SKIP_PATTERNS):
        return None
    parsed = urllib.parse.urlsplit(url)
    host = parsed.netloc.lower()
    if host.endswith(":80"):
        host = host[:-3]
    elif host.endswith(":443"):
        host = host[:-4]
    if host == "htcdev.com":
        host = "www.htcdev.com"
    if host not in ("www.htcdev.com", "dl4.htc.com"):
        return None
    path = re.sub(r"/{2,}", "/", parsed.path or "/")
    return urllib.parse.urlunsplit(("https", host, path, "", ""))


def probe_head(url: str) -> tuple[bool, str, int]:
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={
            "User-Agent": USER_AGENT,
            "Referer": "https://www.htcdev.com/devcenter/downloads",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            status = resp.getcode() or 200
            ctype = (resp.headers.get("Content-Type") or "").lower()
            clen = int(resp.headers.get("Content-Length") or 0)
            final_url = resp.geturl()
            if "www.htc.com/" in final_url.lower():
                return False, ctype, 0
            if "dl4.htc.com" in url.lower() and "text/html" in ctype:
                return False, ctype, 0
            return status == 200, ctype, clen
    except Exception:
        return False, "", 0


def download_file(url: str, dest: pathlib.Path) -> tuple[int, str]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Referer": "https://www.htcdev.com/devcenter/downloads",
        },
    )
    h = hashlib.sha256()
    size = 0
    with urllib.request.urlopen(req, timeout=60) as resp:
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if "dl4.htc.com" in url.lower() and "text/html" in ctype:
            raise RuntimeError(f"Rejected HTML for binary {url}")
        with part.open("wb") as f:
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                h.update(chunk)
                size += len(chunk)
    part.rename(dest)
    return size, h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Deep-discover and archive unlinked HTCdev & dl4.htc.com files")
    parser.add_argument("--out", default="archive/deep_rip", help="Output directory")
    parser.add_argument("--manifest", default="archive/deep_rip_manifest.jsonl", help="Manifest JSONL")
    parser.add_argument("--workers", type=int, default=6, help="Concurrent probe/download workers")
    parser.add_argument("--probe-only", action="store_true", help="Only discover & probe live URLs without downloading")
    args = parser.parse_args()

    known = set()
    sm = pathlib.Path("archive/site_manifest.json")
    if sm.exists():
        for it in json.loads(sm.read_text(encoding="utf-8")).get("items", []):
            n = normalize_candidate(it.get("url", ""))
            if n:
                known.add(n)
    inv = pathlib.Path("archive/inventory/htcdev_unique_files.json")
    if inv.exists():
        for it in json.loads(inv.read_text(encoding="utf-8")):
            n = normalize_candidate(it.get("url", ""))
            if n:
                known.add(n)

    manifest_path = pathlib.Path(args.manifest)
    if manifest_path.exists():
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
                if rec.get("url"):
                    known.add(rec["url"])
            except Exception:
                pass

    print(f"[init] Loaded {len(known)} already-known URLs to skip", flush=True)

    candidates: dict[str, str] = {
        "https://www.htcdev.com/images/uploads/DimensionPlusDemo.zip": "application/zip",
    }
    for prefix in CDX_PREFIXES:
        print(f"[cdx] Querying {prefix} ...", flush=True)
        rows = query_cdx(prefix)
        added = 0
        for orig, mime in rows:
            n = normalize_candidate(orig)
            if n and n not in known and n not in candidates:
                candidates[n] = mime
                added += 1
        print(f"  -> {len(rows)} historical rows, +{added} new candidates (total new={len(candidates)})", flush=True)

    cand_list = sorted(candidates.items())
    print(f"\n[probe] Probing {len(cand_list)} new candidates against live htcdev.com / dl4.htc.com ...", flush=True)

    live_hits = []
    checked = 0

    def check_one(item):
        nonlocal checked
        url, mime = item
        ok, ctype, clen = probe_head(url)
        with _LOCK:
            checked += 1
            if ok:
                live_hits.append((url, ctype, clen))
                mb = clen / (1024 * 1024)
                print(f"  [LIVE {len(live_hits)}] {mb:>7.2f} MB  {ctype[:32]:<32}  {url}", flush=True)
            elif checked % 100 == 0:
                print(f"  [probe {checked}/{len(cand_list)}] live_found={len(live_hits)}", flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(check_one, cand_list))

    total_mb = sum(x[2] for x in live_hits) / (1024 * 1024)
    print(f"\n[probe done] Found {len(live_hits)} NEW LIVE URLs (~{total_mb:.1f} MB total)!", flush=True)

    live_index_path = pathlib.Path(args.out) / "live_discovered.json"
    live_index_path.parent.mkdir(parents=True, exist_ok=True)
    live_index_path.write_text(
        json.dumps([{"url": u, "content_type": ct, "content_length": cl} for u, ct, cl in live_hits], indent=2),
        encoding="utf-8",
    )

    if args.probe_only or not live_hits:
        return 0

    out_dir = pathlib.Path(args.out)
    print(f"[download] Archiving {len(live_hits)} newly discovered live files into {out_dir}/ ...", flush=True)
    ok_n = 0
    err_n = 0

    def fetch_one(hit):
        nonlocal ok_n, err_n
        url, ctype, clen = hit
        parsed = urllib.parse.urlsplit(url)
        rel = parsed.netloc.lower() + "/" + parsed.path.lstrip("/")
        if rel.endswith("/"):
            rel += "index.html"
        dest = out_dir / rel
        try:
            sz, sha = download_file(url, dest)
            rec = {
                "status": "verified",
                "url": url,
                "local_path": str(dest),
                "size_bytes": sz,
                "sha256": sha,
                "content_type": ctype,
                "archived_at": datetime.now(timezone.utc).isoformat(),
            }
            with _LOCK:
                ok_n += 1
                with manifest_path.open("a", encoding="utf-8") as mf:
                    mf.write(json.dumps(rec) + "\n")
                print(f"  [SAVED {ok_n}/{len(live_hits)}] {sz / (1024*1024):.2f} MB  sha256={sha[:12]}  {url}", flush=True)
        except Exception as e:
            with _LOCK:
                err_n += 1
                print(f"  [ERR] {url}: {e}", flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(fetch_one, live_hits))

    print(f"\nDeep rip complete! Saved {ok_n} new files, {err_n} errors. Manifest: {manifest_path}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
