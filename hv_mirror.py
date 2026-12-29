#!/usr/bin/env python3
import argparse
import hashlib
import html.parser
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from datetime import datetime, timezone

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 "
    "(HTCdev Reborn Preservation Archiver)"
)

ALLOWED_HOSTS = {"www.htcdev.com", "htcdev.com"}

SKIP_PATH_PATTERNS = [
    re.compile(r"^/devcenter/downloads/P\d+", re.I),
    re.compile(r"^/register/?$", re.I),
    re.compile(r"^/login/?$", re.I),
    re.compile(r"^/logout/?$", re.I),
    re.compile(r"^/htc2dbadmin", re.I),
    re.compile(r"^/process/", re.I),
]

BINARY_ARCHIVE_EXTS = {
    ".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".exe", ".ruu", ".img"
}


class LinkExtractor(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        if tag in ("a", "link") and "href" in attr_map:
            self.links.append((tag, attr_map["href"]))
        elif tag in ("img", "script", "iframe", "source") and "src" in attr_map:
            self.links.append((tag, attr_map["src"]))


def normalize_url(base_url: str, raw_link: str) -> str | None:
    if not raw_link:
        return None
    raw_link = raw_link.strip()
    if raw_link.startswith(("#", "mailto:", "javascript:", "tel:", "data:")):
        return None
    joined = urllib.parse.urljoin(base_url, raw_link)
    parsed = urllib.parse.urlsplit(joined)
    if parsed.scheme not in ("http", "https"):
        return None
    host = parsed.netloc.lower()
    if host not in ALLOWED_HOSTS:
        return None
    path = parsed.path or "/"
    path = re.sub(r"/{2,}", "/", path)
    query = parsed.query
    return urllib.parse.urlunsplit(("https", "www.htcdev.com", path, query, ""))


def should_skip(url: str) -> bool:
    parsed = urllib.parse.urlsplit(url)
    for pat in SKIP_PATH_PATTERNS:
        if pat.search(parsed.path):
            return True
    ext = pathlib.Path(parsed.path).suffix.lower()
    if ext in BINARY_ARCHIVE_EXTS:
        return True
    return False


def url_to_local_path(out_dir: pathlib.Path, url: str, content_type: str) -> pathlib.Path:
    parsed = urllib.parse.urlsplit(url)
    rel = parsed.path.lstrip("/")
    if not rel or rel.endswith("/"):
        rel = rel + "index.html"
    else:
        p = pathlib.PurePosixPath(rel)
        if not p.suffix and "text/html" in (content_type or "").lower():
            rel = rel + "/index.html"
    if parsed.query:
        qhash = hashlib.sha1(parsed.query.encode("utf-8")).hexdigest()[:10]
        base, ext = os.path.splitext(rel)
        rel = f"{base}__q_{qhash}{ext or '.html'}"
    return out_dir / rel


def fetch_url(url: str, timeout: int = 20, retries: int = 3, cookie: str | None = None, user_agent: str | None = None) -> tuple[int, str, bytes, str]:
    last_err = None
    headers = {"User-Agent": user_agent or USER_AGENT}
    if cookie:
        headers["Cookie"] = cookie
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = resp.getcode() or 200
                ctype = resp.headers.get("Content-Type", "")
                final_url = resp.geturl()
                data = resp.read()
                return status, ctype, data, final_url
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get("Content-Type", "") if e.headers else "", b"", url
        except Exception as e:
            last_err = e
            time.sleep(min(2 * attempt, 6))
    raise RuntimeError(f"Failed after {retries} attempts: {last_err}")


def main():
    parser = argparse.ArgumentParser(description="Mirror static pages and docs from htcdev.com")
    parser.add_argument("--out", default="archive/site", help="Output directory for mirrored files")
    parser.add_argument("--manifest", default="archive/site_manifest.json", help="Manifest JSON output")
    parser.add_argument("--max-pages", type=int, default=600, help="Maximum URLs to fetch")
    parser.add_argument("--delay", type=float, default=0.35, help="Delay between requests (seconds)")
    parser.add_argument("--resume", action="store_true", help="Skip URLs already in manifest")
    parser.add_argument("--cookie-file", default="", help="Path to file containing raw Cookie header for authenticated pages")
    args = parser.parse_args()

    cookie_header = None
    custom_ua = None
    if args.cookie_file:
        raw_cookie = pathlib.Path(args.cookie_file).read_text(encoding="utf-8").strip()
        m_curl_b = re.search(r"""(?:-b|--cookie)\s+\$?['"]([^'"]+)['"]""", raw_cookie)
        m_curl_h = re.search(r"""-H\s+\$?['"]cookie:\s*([^'"]+)['"]""", raw_cookie, re.I)
        m_ua = re.search(r"""-H\s+\$?['"]user-agent:\s*([^'"]+)['"]""", raw_cookie, re.I)
        if m_ua:
            custom_ua = m_ua.group(1).strip()
        if m_curl_b:
            cookie_header = m_curl_b.group(1).strip()
        elif m_curl_h:
            cookie_header = m_curl_h.group(1).strip()
        elif raw_cookie.lower().startswith("cookie:"):
            cookie_header = raw_cookie.split(":", 1)[1].strip()
        else:
            cookie_header = raw_cookie
        print(f"[auth] Loaded Cookie header from {args.cookie_file} (custom_ua={bool(custom_ua)})")

    out_dir = pathlib.Path(args.out)
    manifest_path = pathlib.Path(args.manifest)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, dict] = {}
    if args.resume and manifest_path.exists():
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
            for item in existing.get("items", []):
                manifest[item["url"]] = item
            print(f"[resume] Loaded {len(manifest)} previously mirrored URLs")
        except Exception as e:
            print(f"[warn] Could not load existing manifest: {e}")

    seeds = [
        "https://www.htcdev.com/",
        "https://www.htcdev.com/robots.txt",
        "https://www.htcdev.com/about",
        "https://www.htcdev.com/terms",
        "https://www.htcdev.com/resources",
        "https://www.htcdev.com/devcenter",
        "https://www.htcdev.com/devcenter/downloads",
        "https://www.htcdev.com/devcenter/opensense-sdk/opensense-overview",
        "https://www.htcdev.com/bootloader/",
        "https://www.htcdev.com/bootloader/ruu-downloads",
        "https://www.htcdev.com/bootloader/unlock-instructions",
        "https://www.htcdev.com/bootloader/unlock-instructions/page-2",
        "https://www.htcdev.com/bootloader/unlock-instructions/page-3",
        "https://www.htcdev.com/bootloader/unlock-instructions/page-4",
    ]

    queue = deque()
    seen = set()
    external_download_links = set()

    for s in seeds:
        ns = normalize_url("https://www.htcdev.com/", s)
        if ns and ns not in seen:
            seen.add(ns)
            queue.append(ns)

    fetched_count = 0
    saved_bytes = 0

    def save_manifest():
        payload = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source": "https://www.htcdev.com/",
            "total_urls": len(manifest),
            "external_download_links": sorted(external_download_links),
            "items": list(manifest.values()),
        }
        manifest_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    try:
        while queue and fetched_count < args.max_pages:
            url = queue.popleft()
            if should_skip(url):
                continue

            if url in manifest and manifest[url].get("status") == 200:
                local_rel = manifest[url].get("local_path")
                if local_rel and (pathlib.Path(local_rel)).exists() and "text/html" in manifest[url].get("content_type", ""):
                    html_text = pathlib.Path(local_rel).read_text(errors="replace")
                    ext = LinkExtractor()
                    try:
                        ext.feed(html_text)
                    except Exception:
                        pass
                    for _, href in ext.links:
                        if href and ("dl4.htc.com" in href or "dl3.htc.com" in href):
                            external_download_links.add(href.strip())
                        nxt = normalize_url(url, href)
                        if nxt and nxt not in seen and not should_skip(nxt):
                            seen.add(nxt)
                            queue.append(nxt)
                continue

            try:
                status, ctype, data, final_url = fetch_url(url, cookie=cookie_header, user_agent=custom_ua)
            except Exception as e:
                print(f"[err] {url} -> {e}")
                manifest[url] = {
                    "url": url,
                    "status": 0,
                    "error": str(e),
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                }
                continue

            fetched_count += 1
            entry = {
                "url": url,
                "final_url": final_url,
                "status": status,
                "content_type": ctype,
                "size_bytes": len(data),
                "fetched_at": datetime.now(timezone.utc).isoformat(),
            }

            if status == 200 and data:
                local_path = url_to_local_path(out_dir, url, ctype)
                local_path.parent.mkdir(parents=True, exist_ok=True)
                local_path.write_bytes(data)
                sha256 = hashlib.sha256(data).hexdigest()
                entry["local_path"] = str(local_path)
                entry["sha256"] = sha256
                saved_bytes += len(data)

                if "text/html" in ctype.lower():
                    text = data.decode("utf-8", errors="replace")
                    ext = LinkExtractor()
                    try:
                        ext.feed(text)
                    except Exception:
                        pass
                    for _, href in ext.links:
                        if not href:
                            continue
                        h_strip = href.strip()
                        if any(dom in h_strip.lower() for dom in ("dl4.htc.com", "dl3.htc.com", "dl.htc.com")) or (
                            pathlib.Path(urllib.parse.urlsplit(h_strip).path).suffix.lower() in BINARY_ARCHIVE_EXTS
                        ):
                            external_download_links.add(urllib.parse.urljoin(url, h_strip))
                        nxt = normalize_url(url, h_strip)
                        if nxt and nxt not in seen and not should_skip(nxt):
                            seen.add(nxt)
                            queue.append(nxt)

            manifest[url] = entry
            if fetched_count % 20 == 0 or fetched_count <= 5:
                print(
                    f"[{fetched_count}/{args.max_pages}] {status} {len(data):>8} B  {url}  (queue={len(queue)})",
                    flush=True,
                )
                save_manifest()

            if args.delay > 0:
                time.sleep(args.delay)
    finally:
        save_manifest()

    print(
        f"\nDone! Fetched {fetched_count} URLs ({saved_bytes / (1024 * 1024):.2f} MB), "
        f"total in manifest: {len(manifest)}, external archive links found: {len(external_download_links)}"
    )
    print(f"Manifest saved to: {manifest_path}")


if __name__ == "__main__":
    sys.exit(main())
