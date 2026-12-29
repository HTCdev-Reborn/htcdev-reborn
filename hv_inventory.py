#!/usr/bin/env python3
import argparse
import csv
import html
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

BASE_URL = "https://www.htcdev.com/devcenter/downloads"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 "
    "(HTCdev Reborn Preservation Inventory)"
)


def parse_size_bytes(size_str: str) -> int | None:
    if not size_str:
        return None
    m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*(B|KB|MB|GB|TB)\s*$", size_str, re.I)
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2).upper()
    mult = {
        "B": 1,
        "KB": 1024,
        "MB": 1024 ** 2,
        "GB": 1024 ** 3,
        "TB": 1024 ** 4,
    }[unit]
    return int(val * mult)


def strip_tags(raw: str) -> str:
    txt = re.sub(r"<br\s*/?>", ", ", raw, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = re.sub(r",\s*$", "", txt).strip()
    return txt


def fetch_html(url: str, post_data: dict | None = None, timeout: int = 25, retries: int = 4) -> str:
    data_bytes = None
    headers = {"User-Agent": USER_AGENT}
    if post_data is not None:
        data_bytes = urllib.parse.urlencode(post_data).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"

    last_err = None
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, data=data_bytes, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except Exception as e:
            last_err = e
            time.sleep(min(2 * attempt, 8))
    raise RuntimeError(f"Failed fetching {url}: {last_err}")


def parse_download_rows(page_html: str) -> list[dict]:
    clean = re.sub(r"<!--.*?-->", "", page_html, flags=re.S)
    table_match = re.search(r'<table[^>]*class=["\']downloads["\'][^>]*>(.*?)</table>', clean, re.S | re.I)
    if not table_match:
        return []
    table_html = table_match.group(1)
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", table_html, re.S | re.I):
        if "<th" in tr.lower():
            continue
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S | re.I)
        if len(tds) < 8:
            continue
        href_match = re.search(r'href=["\']([^"\']+)["\']', tds[-1], re.I)
        url = html.unescape(href_match.group(1)).strip() if href_match else ""
        if not url:
            continue
        parsed = urllib.parse.urlsplit(url)
        filename = pathlib.PurePosixPath(parsed.path).name or "unknown"
        size_label = strip_tags(tds[6])
        rows.append(
            {
                "device": strip_tags(tds[0]),
                "carrier": strip_tags(tds[1]),
                "region": strip_tags(tds[2]),
                "type": strip_tags(tds[3]),
                "kernel": strip_tags(tds[4]),
                "android_version": strip_tags(tds[5]),
                "size_label": size_label,
                "size_bytes_est": parse_size_bytes(size_label),
                "description": strip_tags(tds[7]),
                "url": url,
                "filename": filename,
            }
        )
    return rows


def extract_select_options(page_html: str, name: str) -> list[str]:
    m = re.search(rf'<select[^>]*name=["\']{re.escape(name)}["\'][^>]*>(.*?)</select>', page_html, re.S | re.I)
    if not m:
        return []
    opts = []
    for val in re.findall(r'<option[^>]*value=["\']([^"\']*)["\']', m.group(1), re.I):
        v = html.unescape(val).strip()
        if v and v not in opts:
            opts.append(v)
    return opts


def row_key(r: dict) -> tuple:
    return (
        r["device"],
        r["carrier"],
        r["region"],
        r["type"],
        r["kernel"],
        r["android_version"],
        r["description"],
        r["url"],
    )


def write_outputs(out_dir: pathlib.Path, entries_map: dict[tuple, dict], devices_list: list[str], extra_meta: dict):
    out_dir.mkdir(parents=True, exist_ok=True)
    entries = sorted(entries_map.values(), key=lambda x: (x["device"].lower(), x["filename"].lower(), x["carrier"].lower()))

    unique_map: dict[str, dict] = {}
    for e in entries:
        canon_url = re.sub(r"^http://(dl\d*\.htc\.com/)", r"https://\1", e["url"], flags=re.I)
        if canon_url not in unique_map:
            unique_map[canon_url] = {
                "url": canon_url,
                "original_urls": [e["url"]],
                "filename": e["filename"],
                "size_label": e["size_label"],
                "size_bytes_est": e["size_bytes_est"],
                "devices": [e["device"]] if e["device"] else [],
                "carriers": [e["carrier"]] if e["carrier"] else [],
                "regions": [e["region"]] if e["region"] else [],
                "types": [e["type"]] if e["type"] else [],
                "kernels": [e["kernel"]] if e["kernel"] else [],
                "android_versions": [e["android_version"]] if e["android_version"] else [],
                "descriptions": [e["description"]] if e["description"] else [],
            }
        else:
            u = unique_map[canon_url]
            for field, plural in [
                ("url", "original_urls"),
                ("device", "devices"),
                ("carrier", "carriers"),
                ("region", "regions"),
                ("type", "types"),
                ("kernel", "kernels"),
                ("android_version", "android_versions"),
                ("description", "descriptions"),
            ]:
                val = e[field]
                if val and val not in u[plural]:
                    u[plural].append(val)
            if not u["size_bytes_est"] and e["size_bytes_est"]:
                u["size_bytes_est"] = e["size_bytes_est"]
                u["size_label"] = e["size_label"]

    unique_files = sorted(unique_map.values(), key=lambda x: x["filename"].lower())
    total_est_bytes = sum(u["size_bytes_est"] or 0 for u in unique_files)
    unknown_size_count = sum(1 for u in unique_files if not u["size_bytes_est"])

    type_counts: dict[str, int] = {}
    for u in unique_files:
        for t in u["types"] or ["Unknown"]:
            type_counts[t] = type_counts.get(t, 0) + 1

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": BASE_URL,
        "total_table_entries": len(entries),
        "unique_files": len(unique_files),
        "dropdown_devices_count": len(devices_list),
        "unique_devices_in_entries": len({e["device"] for e in entries if e["device"]}),
        "estimated_total_bytes": total_est_bytes,
        "estimated_total_gb": round(total_est_bytes / (1024 ** 3), 2),
        "estimated_total_tb": round(total_est_bytes / (1024 ** 4), 4),
        "files_with_unknown_size": unknown_size_count,
        "type_counts": type_counts,
        **extra_meta,
    }

    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (out_dir / "htcdev_entries.json").write_text(json.dumps(entries, indent=2), encoding="utf-8")
    (out_dir / "htcdev_unique_files.json").write_text(json.dumps(unique_files, indent=2), encoding="utf-8")

    entry_fields = [
        "device", "carrier", "region", "type", "kernel",
        "android_version", "size_label", "size_bytes_est", "description", "filename", "url"
    ]
    with (out_dir / "htcdev_entries.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=entry_fields)
        w.writeheader()
        w.writerows(entries)

    with (out_dir / "htcdev_unique_files.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["filename", "size_label", "size_bytes_est", "devices", "carriers", "regions", "types", "android_versions", "url"])
        for u in unique_files:
            w.writerow([
                u["filename"],
                u["size_label"],
                u["size_bytes_est"] or "",
                "; ".join(u["devices"]),
                "; ".join(u["carriers"]),
                "; ".join(u["regions"]),
                "; ".join(u["types"]),
                "; ".join(u["android_versions"]),
                u["url"],
            ])

    return summary


def main():
    parser = argparse.ArgumentParser(description="Build complete HTCdev Download Center inventory")
    parser.add_argument("--out", default="archive/inventory", help="Output directory")
    parser.add_argument("--delay", type=float, default=0.25, help="Delay between requests (seconds)")
    parser.add_argument("--mode", choices=["devices", "paginate", "both"], default="devices",
                        help="Enumeration strategy: 'devices' queries all 161 dropdown devices + Other; "
                             "'paginate' walks /P0,/P15,...; 'both' runs both and merges.")
    parser.add_argument("--max-pages", type=int, default=600, help="Max pagination pages in paginate/both mode")
    args = parser.parse_args()

    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[init] Fetching {BASE_URL} ...")
    first_html = fetch_html(BASE_URL)
    devices = extract_select_options(first_html, "device")
    print(f"[init] Found {len(devices)} device options in dropdown")

    entries_map: dict[tuple, dict] = {}
    existing_entries_path = out_dir / "htcdev_entries.json"
    if existing_entries_path.exists():
        try:
            for r in json.loads(existing_entries_path.read_text(encoding="utf-8")):
                entries_map[row_key(r)] = r
            print(f"[init] Loaded {len(entries_map)} existing entries to merge with")
        except Exception:
            pass
    for r in parse_download_rows(first_html):
        entries_map[row_key(r)] = r

    pages_scanned = 0
    devices_scanned = 0

    if args.mode in ("devices", "both"):
        for idx, dev in enumerate(devices, 1):
            try:
                page_html = fetch_html(
                    BASE_URL,
                    post_data={
                        "searchtype": "filter",
                        "device": dev,
                        "carrier": "",
                        "region": "",
                        "android_version": "",
                        "ksc": "Kernel Source Code|Other",
                    },
                )
                rows = parse_download_rows(page_html)
                added = 0
                for r in rows:
                    k = row_key(r)
                    if k not in entries_map:
                        entries_map[k] = r
                        added += 1
                devices_scanned += 1
                if idx % 15 == 0 or idx == len(devices) or idx <= 3:
                    print(
                        f"[devices {idx}/{len(devices)}] {dev!r}: {len(rows)} rows (+{added} new, total={len(entries_map)})",
                        flush=True,
                    )
            except Exception as e:
                print(f"[err] device={dev!r}: {e}", flush=True)
            if args.delay > 0:
                time.sleep(args.delay)

        try:
            other_html = fetch_html(
                BASE_URL,
                post_data={
                    "searchtype": "filter",
                    "device": "",
                    "carrier": "",
                    "region": "",
                    "android_version": "",
                    "ksc": "Other",
                },
            )
            other_rows = parse_download_rows(other_html)
            added = 0
            for r in other_rows:
                k = row_key(r)
                if k not in entries_map:
                    entries_map[k] = r
                    added += 1
            print(f"[ksc=Other] {len(other_rows)} rows (+{added} new, total={len(entries_map)})", flush=True)
        except Exception as e:
            print(f"[err] ksc=Other: {e}", flush=True)

    if args.mode in ("paginate", "both"):
        step = 15
        offset = 0
        empty_streak = 0
        while pages_scanned < args.max_pages:
            url = BASE_URL if offset == 0 else f"{BASE_URL}/P{offset}"
            try:
                page_html = fetch_html(url)
                rows = parse_download_rows(page_html)
            except Exception as e:
                print(f"[err] offset={offset}: {e}", flush=True)
                break

            pages_scanned += 1
            if not rows:
                empty_streak += 1
                if empty_streak >= 2:
                    print(f"[paginate] Reached end at P{offset}", flush=True)
                    break
            else:
                empty_streak = 0
                added = 0
                for r in rows:
                    k = row_key(r)
                    if k not in entries_map:
                        entries_map[k] = r
                        added += 1
                if pages_scanned % 20 == 0 or pages_scanned <= 3:
                    print(
                        f"[paginate P{offset}] {len(rows)} rows (+{added} new, total={len(entries_map)})",
                        flush=True,
                    )
            offset += step
            if args.delay > 0:
                time.sleep(args.delay)

    summary = write_outputs(
        out_dir,
        entries_map,
        devices,
        {"mode": args.mode, "devices_scanned": devices_scanned, "pages_scanned": pages_scanned},
    )
    print("\n=== HTCdev Inventory Summary ===")
    print(json.dumps(summary, indent=2))
    print(f"\nSaved to {out_dir}/")


if __name__ == "__main__":
    sys.exit(main())
