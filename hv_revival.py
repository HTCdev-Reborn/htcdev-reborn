#!/usr/bin/env python3
import argparse
import html
import json
import pathlib
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from urllib.parse import quote

from hv_enhance import DOWNLOAD_NOTICE, IA_SEARCH, DEVICE_DATA, PAGES, QUESTIONS, STATUS_FEED, drive_links, enhance_site, page_path, preview_tags

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def find_missing_assets(site_root: pathlib.Path) -> list[tuple[str, pathlib.Path]]:
    missing: dict[str, pathlib.Path] = {}
    patterns = [
        (site_root.rglob("*.css"), r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)"),
        (site_root.rglob("*.css"), r"@import\s+['\"]([^'\"]+)['\"]"),
        (site_root.rglob("*.html"), r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)"),
    ]
    for files, pat in patterns:
        for fpath in files:
            txt = fpath.read_text(errors="replace")
            rel_url = "/" + str(fpath.relative_to(site_root)).replace("\\", "/")
            base = "https://www.htcdev.com" + rel_url
            for m in re.findall(pat, txt, re.I):
                m = m.strip()
                if not m or m.startswith(("data:", "http://", "https://", "#", "about:")):
                    continue
                clean_m = m.split("?")[0].split("#")[0]
                full = urllib.parse.urljoin(base, clean_m)
                parsed = urllib.parse.urlsplit(full)
                if parsed.netloc.lower() not in ("www.htcdev.com", "htcdev.com"):
                    continue
                local_rel = parsed.path.lstrip("/")
                if not local_rel:
                    continue
                dest = site_root / local_rel
                if not dest.exists():
                    missing[full] = dest

    for fpath in site_root.rglob("*.html"):
        txt = fpath.read_text(errors="replace")
        rel_url = "/" + str(fpath.relative_to(site_root)).replace("\\", "/")
        base = "https://www.htcdev.com" + rel_url
        for m in re.findall(r"""(?:src|href)=['"](/[^'"]+\.(?:png|jpg|jpeg|gif|svg|ico|css|js|swf|woff|ttf|eot))['"]""", txt, re.I):
            clean_m = m.split("?")[0].split("#")[0]
            full = urllib.parse.urljoin(base, clean_m)
            local_rel = urllib.parse.urlsplit(full).path.lstrip("/")
            dest = site_root / local_rel
            if not dest.exists():
                missing[full] = dest

    return sorted(missing.items(), key=lambda x: x[0])


def fetch_missing_assets(site_root: pathlib.Path) -> tuple[int, int]:
    ok = 0
    failed: set[str] = set()
    while True:
        missing = [(u, d) for u, d in find_missing_assets(site_root) if u not in failed]
        if not missing:
            break
        print(f"[assets] Found {len(missing)} missing CSS/HTML assets to fetch", flush=True)
        for url, dest in missing:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Referer": "https://www.htcdev.com/"})
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = resp.read()
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                    ok += 1
            except Exception as e:
                failed.add(url)
                print(f"  [skip] {url} ({e})", flush=True)
            time.sleep(0.05)
    print(f"[assets] Fetched {ok} assets ({len(failed)} unavailable/404)", flush=True)
    return ok, len(failed)


REBORN_FOOTER_HTML = (
    '<div id="footer_container"><div id="footer">\n'
    '    <a href="/" id="footer_logo" aria-label="HTCdev Reborn home"><span class="rv-footer-sub">REBORN</span></a>\n'
    '    <div class="left">\n'
    '      Unofficial community archive, not affiliated with HTC. Original content &copy; HTC Corporation.\n'
    '      <ul>\n'
    '        <li><a href="/legal/terms/">Terms of Use</a></li>\n'
    '        <li><a href="/legal/privacy/">Privacy Policy</a></li>\n'
    '        <li><a href="/about">About HTCdev</a></li>\n'
    '        <li><a href="/devcenter/downloads/devices/">Files by Device</a></li>\n'
    '        <li><a href="/questions/">Questions</a></li>\n'
    '        <li><a href="/status/">Archive Status</a></li>\n'
    '        <li><a href="/open-letter/">Open Letter to HTC</a></li>\n'
    '        <li><a href="/community/">Community</a></li>\n'
    '        <li><a href="https://github.com/HTCdev-Reborn" target="_blank" rel="noopener">GitHub</a></li>\n'
    '      </ul>\n'
    '    </div>\n'
    '    <div class="rv-theme" role="group" aria-label="Color theme"><button type="button" data-theme="auto" aria-pressed="true">Auto</button>'
    '<button type="button" data-theme="light" aria-pressed="false">Light</button><button type="button" data-theme="dark" aria-pressed="false">Dark</button></div>\n'
    '    <div class="right rv-credit"><span id="rv-cd-text">Official htcdev.com closes Dec 31, 2026</span><br />'
    'Made by <a href="https://kashcotton.com" target="_blank" rel="noopener">Kash Cotton</a><br />'
    'Support this archive: <a href="https://github.com/sponsors/kashcotton" target="_blank" rel="noopener">GitHub Sponsors</a> | <a href="https://ko-fi.com/kashcotton" target="_blank" rel="noopener">Ko-fi</a></div>\n'
    '    <div class="clear"></div>\n'
    '  </div></div>'
)

REBORN_NAV_HTML = (
    '<div id="nav">\n'
    '      <div class="rv-logo"><a href="/" aria-label="HTCdev Reborn home"><span>HTCdev</span></a></div><span class="rv-logo-sub">REBORN</span>\n'
    '      <button type="button" class="rv-menu" aria-expanded="false">Menu</button>\n'
    '      <div class="rv-links" role="navigation" aria-label="Main"><ul>\n'
    '        <li><a href="/devcenter" id="nav_dev_center" aria-label="Developer Center"><span>Developer Center</span></a></li>\n'
    '        <li><a href="/resources" id="nav_quick_start" aria-label="Resources"><span>Resources</span></a></li>\n'
    '      </ul></div>\n'
    '      <p class="logout">Unofficial community archive <a href="/community/">Community</a><a href="/how-it-works/">How It Works</a></p>\n'
    '    </div>'
)

DOWNLOADS_JS = '<script type="text/javascript" src="/assets/js/downloads.js"></script>'
UNLOCK_TOKEN_JS = '<script type="text/javascript" src="/assets/js/unlock-token.js"></script>'

def render_static_page(title: str, body_html: str) -> str:
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n'
        '<meta charset="UTF-8">\n'
        f'<title>HTCdev Reborn - {title}</title>\n'
        '<link rel="shortcut icon" href="/favicon.ico" type="image/x-icon" />\n'
        '<link rel="stylesheet" href="/assets/css/global/reset.css">\n'
        '<link rel="stylesheet" href="/assets/css/global/htc.gui.css">\n'
        '<link rel="stylesheet" href="/assets/css/htc.developer.style.css">\n'
        '<link rel="stylesheet" href="/assets/css/htc.developer.gbc.style.css">\n'
        '<link rel="stylesheet" href="/assets/css/htc.developer.gui-en.css">\n'
        '<link rel="stylesheet" href="/assets/js/fancybox/jquery.fancybox-1.3.4.css">\n'
        '<!--[if IE 7]> <link rel="stylesheet" type="text/css" href="/assets/css/global/ie7.css" /> <![endif]-->\n'
        '<!--[if IE 8]> <link rel="stylesheet" type="text/css" href="/assets/css/global/ie8.css" /> <![endif]-->\n'
        '</head>\n<body class="en rv-static">\n'
        '  <div id="container">\n'
        '    ' + REBORN_NAV_HTML + '\n'
        '    <div id="main">\n'
        f'      <div id="content_header"><h2>{title}</h2></div>\n'
        '      <div id="content_divider"></div>\n'
        '      <div class="rv-body">\n'
        + body_html + '\n'
        '      </div>\n'
        '      <div class="clear"></div>\n'
        '    </div>\n'
        '  </div>\n'
        '  ' + REBORN_FOOTER_HTML + '\n'
        '</body>\n</html>\n'
    )


REGISTER_PAGE_HTML = render_static_page(
    "No Account Required",
    """
    <p>HTCdev Reborn is a read-only community archive of the original htcdev.com site. You do not need to register or sign in to read documentation or browse the download catalog.</p>
    <p>Note: HTC's original server-side bootloader unlock signing service cannot be hosted by an offline archive because it required HTC's private RSA signing key. See <a href="/how-it-works/">How It Works</a> for details.</p>
    <p><a href="/">Return to Home</a> &nbsp;|&nbsp; <a href="/devcenter/downloads">Browse Downloads</a> &nbsp;|&nbsp; <a href="/community/">Community &amp; Drivers</a></p>
    """
)

COMMUNITY_PAGE_HTML = render_static_page(
    "Community Documentation & Drivers",
    """
    <div class="rv-box">
      <strong>Notice:</strong> Links below include both archived official HTCdev documentation and independent third-party community resources. Community tools are maintained outside HTC; always verify compatibility with your exact device model, carrier, CID/MID, and HBOOT version before flashing.
    </div>

    <h3>1. Official Archived HTCdev Guides (Local)</h3>
    <ul>
      <li><a href="/bootloader/unlock-instructions">Bootloader Unlock Instructions (Steps 1&ndash;4)</a> &amp; <a href="/bootloader/unlock-instructions/page-2">Page 2</a> / <a href="/bootloader/unlock-instructions/page-3">Page 3</a> / <a href="/bootloader/unlock-instructions/page-4">Page 4</a></li>
      <li><a href="/images/uploads/bootloader/Unlock_Bootloader_Workflow.pdf">Official Unlock Bootloader Workflow (PDF)</a></li>
      <li><a href="/bootloader/rom_flashing_guide">ROM Flashing Guide</a> &amp; <a href="/bootloader/building_kernels">Building Kernels Guide</a></li>
      <li><a href="/bootloader/about_unlock_process">About Unlock &amp; S-ON</a> &amp; <a href="/bootloader/faq">Bootloader FAQ</a></li>
      <li><a href="/devcenter/opensense-sdk/opensense-overview">HTC OpenSense SDK Documentation</a></li>
      <li>Pages HTC had unlinked or removed: <a href="/resources/windows-phone">Windows Phone Basics</a>, <a href="/resources/market-your-app">Market Your App</a>, <a href="/resources/links">Partner Resource Links</a>, <a href="/devcenter/opensense-sdk/android-quickguides">Android QuickGuides</a> and <a href="/devcenter/opensense-sdk/mdm">HTCpro MDM</a></li>
    </ul>

    <h3>2. USB Drivers &amp; Fastboot / ADB Tools</h3>
    <table class="rv-table">
      <thead>
        <tr><th>Tool / Driver</th><th>Purpose</th><th>Source / Notes</th></tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>HTCdev Original Fastboot Packages (Local Mirror)</strong></td>
          <td>HTC's original standalone <code>fastboot</code> binaries archived directly from <code>htcdev.com/images/uploads/</code>.</td>
          <td>
            <a href="/images/uploads/fastboot-win.zip">fastboot-win.zip</a> (82 KB, SHA-256: <code>9fd044df9c23...</code>)<br />
            <a href="/images/uploads/fastboot-mac.zip">fastboot-mac.zip</a> (58 KB, SHA-256: <code>a5484b740a74...</code>)<br />
            <a href="/images/uploads/fastboot-linux.zip">fastboot-linux.zip</a> (60 KB, SHA-256: <code>0b8862a1fc06...</code>)
          </td>
        </tr>
        <tr>
          <td><strong>Android SDK Platform-Tools (ADB &amp; Fastboot)</strong></td>
          <td>Required for <code>fastboot oem get_identifier_token</code>, flashing <code>Unlock_code.bin</code>, and flashing recoveries/images.</td>
          <td><a href="https://developer.android.com/tools/releases/platform-tools" target="_blank">developer.android.com/tools/releases/platform-tools</a> (Windows, macOS, Linux)</td>
        </tr>
        <tr>
          <td><strong>HTC USB Drivers (HTC BMP USB Driver)</strong></td>
          <td>Windows ADB / Fastboot / RUU USB drivers for legacy HTC phones (Windows 7/8/10/11).</td>
          <td>Originally bundled with HTC Sync Manager; community-mirrored standalone installers are indexed on <a href="https://xdaforums.com/" target="_blank">XDA Forums</a> (search your device forum for verified SHA-256 copies).</td>
        </tr>
        <tr>
          <td><strong>Linux udev Rules for HTC</strong></td>
          <td>Allows non-root <code>adb</code> and <code>fastboot</code> access on Linux.</td>
          <td>Vendor ID <code>0bb4</code> (e.g., <code>SUBSYSTEM=="usb", ATTR{idVendor}=="0bb4", MODE="0666", GROUP="plugdev"</code>).</td>
        </tr>
      </tbody>
    </table>

    <h3>3. Historical Community S-OFF &amp; Unlock Documentation</h3>
    <p>After HTC's official signing server shuts down, unlocking devices that do not already have a saved <code>Unlock_code.bin</code> depends on model- and HBOOT-specific community methods documented over the years:</p>
    <table class="rv-table">
      <thead>
        <tr><th>Historical Method</th><th>Typical Era / Devices</th><th>Notes</th></tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Revolutionary / AlphaRev</strong></td>
          <td>Early HTC Android (Desire, Wildfire S, EVO 4G, Incredible, Sensation, Flyer)</td>
          <td>Legacy S-OFF for early HBOOT versions; historical documentation preserved on XDA Forums and Internet Archive.</td>
        </tr>
        <tr>
          <td><strong>JuopunutBear / Facepalm / Moonshine / RevOne</strong></td>
          <td>2012&ndash;2013 HTC devices (One S, One X/XL, Droid DNA, One M7 early HBOOT)</td>
          <td>Device- and firmware-specific S-OFF methods; exact HBOOT version match required.</td>
        </tr>
        <tr>
          <td><strong>Rumrunner / Firewater</strong></td>
          <td>HTC One M7, One M8 (early firmware), Droid DNA, Butterfly</td>
          <td>Historical S-OFF tools; patched on later HTC firmware updates.</td>
        </tr>
        <tr>
          <td><strong>SunShine</strong></td>
          <td>HTC One M7, M8, M9, HTC 10, U11, and select later models</td>
          <td>Third-party S-OFF / bootloader unlock utility (<a href="https://theroot.ninja/downloads.html" target="_blank">theroot.ninja/downloads.html</a>). Note: <code>SunShine-latest.apk</code> returned HTTP 404 on theroot.ninja as of Dec 2026; check theroot.ninja or XDA Forums for current availability.</td>
        </tr>
        <tr>
          <td><strong>XDA Forums &amp; LineageOS Wiki</strong></td>
          <td>Device-specific RUUs, TWRP recoveries, custom ROMs, and HBOOT guides</td>
          <td><a href="https://xdaforums.com/" target="_blank">XDA Forums</a> &nbsp;|&nbsp; <a href="https://wiki.lineageos.org/" target="_blank">LineageOS Wiki</a> &nbsp;|&nbsp; <a href="https://twrp.me/Devices/HTC/" target="_blank">TWRP for HTC</a></td>
        </tr>
      </tbody>
    </table>
    """
)

QUESTIONS_PAGE_HTML = render_static_page(
    "HTCdev Shutdown: Questions and Answers",
    "\n".join(f"<h3>{q}</h3>\n<p>{a}</p>" for q, a in QUESTIONS))

HOW_IT_WORKS_PAGE_HTML = render_static_page(
    "How HTCdev Reborn Works",
    """
    <p><strong>HTCdev Reborn</strong> is an independent community preservation mirror created before the scheduled December 31, 2026 shutdown of <code>htcdev.com</code>. Its goal is to keep HTC's public developer documentation, OpenSense SDK pages, and kernel/firmware download catalog readable and verifiable for enthusiasts, developers, and collectors.</p>

    <h3>How the Website Archive Works</h3>
    <ul>
      <li><strong>Static, self-hosted mirror:</strong> All pages, stylesheets, sprites, images, and legacy jQuery 1.6.2 / jQuery UI 1.8.16 scripts are stored locally with zero external runtime dependencies.</li>
      <li><strong>Legacy browser support:</strong> All archive enhancements (including the offline Download Center filter and token format checker) are written in plain ES3 JavaScript and standard HTML tables so the site works in both modern browsers and older browsers (IE8+, legacy Firefox/Safari, old Android browsers).</li>
      <li><strong>Read-only &amp; account-free:</strong> No login or account registration is needed to browse any preserved page.</li>
    </ul>

    <h3>How the Downloads Catalog Works</h3>
    <ul>
      <li><strong>Complete Download Center index:</strong> The <a href="/devcenter/downloads">Downloads</a> page loads a local JSON index of <strong>3,974 entries</strong> (covering <strong>1,702 unique files</strong> across 155 HTC devices) scraped from HTCdev's Download Center, preserving original filenames, device names, carriers, regions, kernel versions, Android versions, and sizes.</li>
      <li><strong>Filtering &amp; search:</strong> Selecting Device, Carrier, Region, Android Version, or typing in the Filter box searches the local index directly in your browser without requiring a backend database.</li>
      <li><strong>Where the downloads come from:</strong> The download buttons fetch our saved copies straight from Google Drive, with no account needed. A second public copy is being uploaded to Internet Archive. See the <a href="/status/">archive status</a>.</li>
      <li><strong>File verification:</strong> Archived binary copies are downloaded with HTTP-Range resume, checked against HTML error redirects, and hashed with <strong>SHA-256</strong> checksums recorded in a verification manifest.</li>
      <li><strong>Missing or dead links:</strong> A small number of legacy HTCdev entries already returned HTTP 404 on HTC's servers prior to archiving. Missing files are logged honestly rather than replaced with unverified substitutes.</li>
    </ul>

    <h3>Bootloader Unlocking Scope (Important)</h3>
    <div class="rv-box">
      HTC's official bootloader unlock flow relied on HTC's backend server signing each device's identifier token with <strong>HTC's private RSA key</strong> to generate <code>Unlock_code.bin</code>. That private key never leaves HTC's servers and cannot be copied or replicated by any mirror.
      <br /><br />
      HTCdev Reborn preserves all 4 official unlock instruction pages, workflow PDFs, screenshots, and a local token-format checker. If you physically own HTC devices, save their <code>Unlock_code.bin</code> from official HTCdev before shutdown; after shutdown, see <a href="/community/">Community &amp; Drivers</a> for historical device-specific S-OFF documentation.
      <br /><br />
      We have asked HTC to release an offline unlock service. Read our <a href="/open-letter/">open letter to HTC</a>.
    </div>
    """
)

EMAIL_TO = "nam_support@htc.com, spokesman@htc.com"
EMAIL_SUBJECT = "Please release an offline HTC bootloader unlock service"
EMAIL_BODY = """Hello HTC,

HTC said HTCdev would close on December 31, 2026, and the site has already gone offline once. Without it, there is no official way to unlock the bootloader of an HTC phone, because only your server can create the Unlock_code.bin file each phone needs.

Please release an offline unlock service so that owners can always unlock their phones. Any one of these would help:

1. An offline tool that turns an identifier token into an Unlock_code.bin file, for every phone HTCdev supported.
2. A final signed unlock file or update for each supported model.
3. If neither is ready yet, please keep the token page running until one is.

These phones still work. Unlocking them lets owners run newer community software, use the kernel source code you published, and keep the phones out of the trash.

I am not asking for technical support, warranty coverage, SIM unlocking or support for more models.

Please pass this message to the team responsible for HTCdev, and let me know what HTC decides.

Thank you,
[Your name]
[Your country]
[Your HTC phone, if you have one]
"""
EMAIL_LINK = "mailto:" + EMAIL_TO.replace(" ", "") + "?subject=" + quote(EMAIL_SUBJECT) + "&amp;body=" + quote(EMAIL_BODY.replace("\n", "\r\n"))

LETTER_PAGE_HTML = render_static_page(
    "An Open Letter to HTC",
    """
    <div class="rv-letter">
    <p>December 28, 2026</p>

    <p class="rv-letter-jump"><a href="#help">How you can help</a> &nbsp;|&nbsp; <a href="#email-htc">Email HTC yourself</a></p>

    <div class="rv-box"><strong>Update, December 31, 2026:</strong> HTCdev went offline for a while today and then came back. It could close for good at any time. HTC has not released an offline unlock service that we know of, so we are still asking. The letter below is unchanged.</div>

    <p>To HTC Corporation,</p>

    <p>On December 31, 2026, HTCdev will cease operations. When it does, the only official way to unlock the bootloader of an HTC phone will be gone. <strong>We ask you to release an offline unlock service before then, so that people who own these phones can still unlock them.</strong></p>

    <h3>What will be lost</h3>
    <p>To unlock a phone today, its owner copies an identifier token from the phone and submits it to HTCdev. Your server creates an <code>Unlock_code.bin</code> file for that phone and emails it back. Nobody else can create that file.</p>
    <p>We are archiving the HTCdev guides, SDK documentation and download catalog. We cannot archive the unlock service, because it runs only on your server. After December 31, anyone who has not already saved their file will be left with instructions they cannot finish.</p>

    <h3>What we are asking for</h3>
    <p>Any one of these would solve the problem:</p>
    <ol>
      <li><strong>An offline unlock tool.</strong> A small program that takes an identifier token and creates the matching <code>Unlock_code.bin</code>, for every phone HTCdev supports today. This is our first choice.</li>
      <li><strong>A final unlock file or update for each model.</strong> If you cannot release the signing key, sign one last file for each supported model that lets its owner unlock it without a server.</li>
      <li><strong>More time.</strong> If neither can be ready by December 31, please keep the token page running, even with everything else on HTCdev closed, until one of them is.</li>
    </ol>

    <h3>Why it matters</h3>
    <ul>
      <li><strong>These phones still work.</strong> An unlocked phone can run newer community software after official updates have ended. That keeps it useful and out of the trash.</li>
      <li><strong>The source code needs it.</strong> You published kernel source code for these phones. Without an unlocked bootloader, most owners cannot run a kernel they build from it.</li>
      <li><strong>They are part of mobile history.</strong> HTC made some of the first and best-loved Android phones. Developers, collectors and museums should be able to study them and keep them running.</li>
    </ul>

    <h3>What we are not asking for</h3>
    <p>We are not asking you to provide support, restore warranties, remove SIM locks or add phones that HTCdev does not support today. We understand that releasing a signing tool is a security decision. The second option above lets you keep your key private, and any tool can carry the same warnings and terms that HTCdev shows now.</p>

    <h3>How we can help</h3>
    <p>If you release a tool or files, we will host them here free of charge, unmodified, with your terms and instructions. We would also be glad to help test them on real phones.</p>

    <p>In 2011 you opened HTCdev and gave customers an official way to unlock their own phones. Thank you for that, and for keeping it running for so many years. Please let it outlast the server.</p>

    <p>Sincerely,</p>
    <p><strong>Kash Cotton</strong><br />HTCdev Reborn, an unofficial community archive</p>

    <div class="rv-help" id="help">
    <h3>How you can help</h3>
    <p>HTC said HTCdev would close on December 31, 2026. The site has already gone offline once, so the first two matter most.</p>
    <ol>
      <li><strong>Email HTC.</strong> Use the <a href="#email-htc">ready-made message below</a>. One polite message in your own words, naming the phone you own, is worth more than many identical ones.</li>
      <li><strong>Save the unlock file for every HTC phone you own.</strong> If <a href="https://www.htcdev.com/bootloader/" target="_blank" rel="noopener">HTC's own site</a> still loads, get your identifier token by following the <a href="/bootloader/unlock-instructions/">unlock instructions</a> and submit it there now. HTC emails you <code>Unlock_code.bin</code>. Getting the file does not unlock the phone. That only happens if you flash it. If the site is down, search your email and old computers for a file you already have. Each file only works on the phone it was made for. Name each file after its phone and keep two copies in different places.</li>
      <li><strong>Write to HTC by post.</strong> A paper letter can still make the case. Use the <a href="#post-htc">addresses below</a>.</li>
      <li><strong>Share this page.</strong> Post it where HTC owners, Android developers and phone collectors will see it, and tell friends who still have an HTC phone in a drawer.</li>
      <li><strong>Save the files your phone needs.</strong> Find your model in the <a href="/devcenter/downloads/">download catalog</a> and keep a copy of its kernel source code and any ROM updates.</li>
      <li><strong>Look for what is missing.</strong> HTC's reference pages for the Media Link HD, DLNA and device admin APIs are already gone from its server. If you have an old copy of the OpenSense SDK or its documentation, please keep it and <a href="https://kashcotton.com" target="_blank" rel="noopener">tell us</a>.</li>
      <li><strong>Pass the letter on inside HTC.</strong> If you work there or know someone who does, please get it to the people who run HTCdev or decide what happens to it. Please do not send us keys, internal files or anything else HTC has not released.</li>
      <li><strong>Support the archive.</strong> Everything here is free. If you want to help with the time and storage it takes, you can support Kash Cotton, who runs it, through <a href="https://github.com/sponsors/kashcotton" target="_blank" rel="noopener">GitHub Sponsors</a> or <a href="https://ko-fi.com/kashcotton" target="_blank" rel="noopener">Ko-fi</a>. Donations do not go to HTC.</li>
    </ol>
    <div class="rv-box"><strong>Stay safe:</strong> never post your identifier token, <code>Unlock_code.bin</code>, IMEI or serial number in public. Do not pay anyone who claims to sell official HTC unlock codes. Please be kind to HTC's support staff, who did not make this decision.</div>
    </div>

    <div class="rv-email" id="email-htc">
    <h3>Email HTC yourself</h3>
    <p>Here is a shorter version you can send. Add your name at the end, and change anything you like.</p>
    <p>Send it to <strong>nam_support@htc.com</strong> and <strong>spokesman@htc.com</strong>. If one of them bounces, the other may still get through. You can also paste it into the chat or email options on <a href="https://www.htc.com/us/contact/support/" target="_blank" rel="noopener">HTC's support page</a>.</p>
    <p><label for="rv-email-to">To</label>
    <input type="text" id="rv-email-to" class="nostyle" value=\"""" + EMAIL_TO + """\" /></p>
    <p><label for="rv-email-subject">Subject</label>
    <input type="text" id="rv-email-subject" class="nostyle" value=\"""" + EMAIL_SUBJECT + """\" /></p>
    <p><label for="rv-email-body">Message</label>
    <textarea id="rv-email-body" rows="24" cols="70">""" + EMAIL_BODY + """</textarea></p>
    <p class="rv-email-actions"><button type="button" id="rv-email-copy">Copy message</button> <a id="rv-email-open" href=\"""" + EMAIL_LINK + """\">Open in email app</a> <span id="rv-email-status" role="status"></span></p>
    <p>Nothing you type here is sent to or saved by this site.</p>
    </div>

    <div class="rv-email" id="post-htc">
    <h3>Send a letter by post</h3>
    <p>Print the message above, sign it, and send it to the office nearest you. Email HTC as well, because post can take weeks.</p>
    <div class="rv-addresses">
      <p><strong>Global headquarters</strong><br />HTC Corporation<br />Attn: HTCdev<br />No. 1, Ln. 21, Xinghua Road<br />Taoyuan District, Taoyuan City 330<br />Taiwan</p>
      <p><strong>United States</strong><br />HTC America, Inc.<br />Attn: HTCdev<br />1625 Shattuck Ave., Suite 300<br />Berkeley, CA 94709<br />USA</p>
    </div>
    <p>These addresses come from <a href="https://www.htc.com/us/terms/privacy/" target="_blank" rel="noopener">HTC's privacy policy</a>, checked on December 28, 2026.</p>
    </div>
    </div>
    <script type="text/javascript" src="/assets/js/letter.js"></script>
    """
)

TERMS_PAGE_HTML = render_static_page(
    "Terms of Use & Non-Affiliation Disclaimer",
    """
    <div class="rv-box">
      <strong>Not the Official HTC Website:</strong> HTCdev Reborn is an independent, non-commercial community preservation archive. It is <strong>not</strong> affiliated with, endorsed by, sponsored by, or operated by HTC Corporation. "HTC", "HTCdev", "OpenSense", and all related product names and logos are trademarks of HTC Corporation or their respective owners.
    </div>

    <h3>1. Purpose of This Archive</h3>
    <p>This site exists strictly for historical preservation, research, software compatibility, and educational reference following the announced shutdown of <code>htcdev.com</code> on December 31, 2026.</p>

    <h3>2. No Warranty &amp; Hardware Risk</h3>
    <p>All documentation, kernel source packages, firmware links, drivers, and guides referenced or mirrored here are provided <strong>"AS IS"</strong> without warranty of any kind, express or implied. Unlocking a bootloader, flashing custom recoveries, installing RUUs, or modifying device software carries inherent risks including data loss, voided warranties, or permanent hardware damage ("bricking"). You are solely responsible for verifying file compatibility and checksums before flashing any device.</p>

    <h3>3. Intellectual Property &amp; Takedown Requests</h3>
    <p>Original web pages, documentation, images, and software packages remain the property of HTC Corporation or their respective open-source/GPL license holders (for example, Linux kernel source releases published under the GNU General Public License). Community-contributed documentation is clearly separated from original HTC materials. If you are a rights holder and believe any archived material should be removed or attributed differently, please contact the archive maintainer and it will be reviewed promptly.</p>

    <h3>4. External Links</h3>
    <p>Some pages contain links to external sites (such as Android Developer Tools, XDA Forums, LineageOS, TWRP, or original HTC download hosts). HTCdev Reborn does not control and is not responsible for the availability, accuracy, or content of external websites.</p>
    """
)

PRIVACY_PAGE_HTML = render_static_page(
    "Privacy Policy",
    """
    <p><em>Last updated: December 2026</em></p>

    <h3>1. No Personal Data Collected</h3>
    <p>HTCdev Reborn is a static, read-only archive. We do not offer user accounts, logins, comment forms, mailing lists, or payment processing, and we do not collect, store, or sell personal information.</p>

    <h3>2. No Tracking, Ads, or External Scripts</h3>
    <ul>
      <li><strong>No analytics or ad networks:</strong> This archive contains no advertising scripts, behavioral tracking pixels, or third-party analytics.</li>
      <li><strong>No external CDNs:</strong> Legacy scripts (jQuery 1.6.2 and jQuery UI 1.8.16) are self-hosted locally so your browser does not need to contact external script CDNs to render pages.</li>
      <li><strong>No tracking cookies:</strong> If you pick Light or Dark in the footer, that choice is saved in your own browser. The API reference saves its panel sizes the same way, in a cookie that is never used for tracking.</li>
    </ul>

    <p>Pages check one small file on our GitHub Pages site to find out whether htcdev.com is still online, and the <a href="/status/">status page</a> loads live progress from Cloudflare. As with any web request, GitHub or Cloudflare can see your IP address. We send nothing else.</p>

    <h3>3. Local Browser Processing</h3>
    <p>When you search or filter the <a href="/devcenter/downloads">Downloads</a> catalog or test a device identifier token format on the <a href="/bootloader/unlock-instructions/page-2">Bootloader Unlock Instructions</a> page, all processing happens 100% locally inside your web browser. Nothing you type or paste is transmitted to any server.</p>

    <h3>4. External Links &amp; Hosting Logs</h3>
    <p>File downloads come straight from Google Drive, so Google receives your IP address and its own privacy policy applies. If you click an external link (such as Internet Archive, Android Developer Tools, or XDA Forums), that destination's own privacy policy applies. If this static archive is hosted on a public web server, standard server access logs (such as IP address and requested path) may be recorded temporarily by the host strictly for uptime and abuse prevention.</p>
    """
)

STATUS_PAGE_HTML = render_static_page(
    "Archive Status",
    f"""
    <div id="rv-status-page" class="st" data-feed="{STATUS_FEED}">
    <p class="st-intro">We saved the files HTC still offered in its Download Center. You can download them here from Google Drive, and we are adding a second public copy to Internet Archive. This page shows how far along that is.</p>
    <p class="st-updated"><span class="st-light" id="st-light"></span><span id="st-updated">Loading live progress&hellip;</span></p>
    <noscript><p class="rv-notice">Live progress needs JavaScript. You can also see the uploaded files directly on <a href="{IA_SEARCH}" target="_blank" rel="noopener">Internet Archive</a>.</p></noscript>

    <div class="st-pair">
      <div class="st-half">
        <h2>Internet Archive</h2>
        <p>A second public copy, with torrents.</p>
        <p class="st-percent" id="st-ia-percent">&ndash;</p>
        <div class="st-bar st-big"><div id="st-ia-bar"></div></div>
        <dl id="st-ia-facts"></dl>
      </div>
      <div class="st-half st-second">
        <h2>Google Drive</h2>
        <p>The main copy. This site's <a href="/devcenter/downloads/">download buttons</a> use it.</p>
        <p class="st-percent" id="st-drive-percent">&ndash;</p>
        <div class="st-bar st-big"><div id="st-drive-bar"></div></div>
        <dl id="st-drive-facts"></dl>
      </div>
    </div>

    <h2>Uploading to Internet Archive now</h2>
    <ul class="st-list" id="st-now"><li class="st-empty">Waiting for the first report.</li></ul>

    <h2>Internet Archive by part</h2>
    <p>The files are in alphabetical order, split into parts of about 60 GB. Each part has its own page and torrent once its upload has started.</p>
    <ul class="st-list" id="st-parts"><li class="st-empty">Waiting for the first report.</li></ul>

    <h2 id="st-log-title">Upload log</h2>
    <div class="st-log" tabindex="0" role="region" aria-labelledby="st-log-title"><ul class="st-list" id="st-log"><li class="st-empty">Waiting for the first report.</li></ul></div>

    <h2>Already finished</h2>
    <ul>
      <li><strong>Download Center:</strong> 1,689 of the 1,702 downloads in HTC's catalog are saved.</li>
      <li><strong>Recovered files:</strong> Some catalog links had the wrong name, and a few files were never listed. We found six more on HTC's server, including the Android 2.3 update for the HTC Desire. They have <a href="https://archive.org/details/htcdev-reborn-files-recovered" target="_blank" rel="noopener">their own page on Internet Archive</a>.</li>
      <li><strong>Website:</strong> HTC's public pages are saved, plus 195 older files found through the Wayback Machine. They are on <a href="https://archive.org/details/htcdev-reborn-site-and-catalog-2026" target="_blank" rel="noopener">Internet Archive</a>.</li>
    </ul>

    <h2 id="needed">Files we still need</h2>
    <p>HTC's server no longer has these kernel sources. If you have a copy of any of them, please <a href="https://github.com/HTCdev-Reborn/htcdev-reborn/issues" target="_blank" rel="noopener">tell us on GitHub</a>.</p>
    <ul>
      <li><strong>Dream:</strong> dream_9af60ed4.tar.bz2</li>
      <li><strong>Magic:</strong> sapphire.hep-357975db.tar.bz2</li>
      <li><strong>Hero:</strong> kernel_hero_0078c992.tar.bz2</li>
      <li><strong>Hero (Sprint):</strong> heroc_ef05d31a.tar.bz2</li>
      <li><strong>Droid Eris:</strong> desirec_2.6.29_8a03cb9a.tar.bz2</li>
      <li><strong>Droid Incredible:</strong> incrediblec_cc1c2268.tar.bz2</li>
      <li><strong>Legend:</strong> legend_13be9c9c.tar.bz2</li>
      <li><strong>Incredible S:</strong> vivo-2.6.35-GB_MR.tar.bz2</li>
      <li><strong>X2-HT (SoftBank):</strong> ocluhljapan-4.4.192-perf+.tar.gz</li>
    </ul>
    <p>Four more catalog entries never named a file, so we can't tell for certain what they were.</p>

    <h2 id="checksums">Check your files</h2>
    <p>These lists hold the SHA-256 checksum of every saved file, so you can confirm that a copy is complete and unchanged.</p>
    <ul>
      <li><a href="/assets/data/SHA256SUMS.txt">Download Center checksums</a> (1,688 files)</li>
      <li><a href="/assets/data/SHA256SUMS_deep_rip.txt">Older website file checksums</a> (195 files)</li>
    </ul>
    </div>
    <script type="text/javascript" src="/assets/js/status.js"></script>
    """
)


def rebrand_html(content: str, is_downloads_page: bool = False, is_unlock_wizard: bool = False) -> str:
    content = re.sub(
        r'<div id="eol-notice"[^>]*>.*?</div>\s*<script>.*?</script>',
        '',
        content,
        flags=re.S | re.I,
    )
    content = re.sub(
        r'<div id="eol-notice"[^>]*>.*?</div>',
        '',
        content,
        flags=re.S | re.I,
    )

    content = re.sub(
        r'<div id="nav">.*?</div>(?=\s*<div id="main">)',
        lambda _: REBORN_NAV_HTML,
        content,
        count=1,
        flags=re.S | re.I,
    )

    content = content.replace(
        "https://ajax.googleapis.com/ajax/libs/jquery/1.6.2/jquery.min.js",
        "/assets/js/vendor/jquery-1.6.2.min.js",
    )
    content = content.replace(
        "https://ajax.googleapis.com/ajax/libs/jqueryui/1.8.16/jquery-ui.min.js",
        "/assets/js/vendor/jquery-ui-1.8.16.min.js",
    )

    content = re.sub(
        r'<script[^>]*>[^<]*google-analytics\.com/ga\.js.*?</script>',
        '',
        content,
        flags=re.S | re.I,
    )

    content = re.sub(r'https?://(?:www\.)?htcdev\.com/', '/', content, flags=re.I)
    content = re.sub(r'/S=[0-9a-f]{16,64}/', '/', content, flags=re.I)
    content = re.sub(
        r'<a\s+id="login-window"\s+href="/process/login-form"',
        '<a href="/bootloader/unlock-instructions"',
        content,
        flags=re.I,
    )
    content = content.replace('"/process/login-form"', '"/register/"').replace("'/process/login-form'", "'/register/'")
    content = content.replace('/process/legal_fastboot_win', '/images/uploads/fastboot-win.zip')
    content = content.replace('/process/legal_fastboot_mac', '/images/uploads/fastboot-mac.zip')
    content = content.replace('/process/legal_fastboot_linux', '/images/uploads/fastboot-linux.zip')

    content = re.sub(
        r"<title>(.*?)</title>",
        lambda m: f"<title>{m.group(1).replace('HTCdev', 'HTCdev Reborn')}</title>"
        if "HTCdev" in m.group(1)
        else f"<title>HTCdev Reborn - {m.group(1).strip()}</title>",
        content,
        count=1,
        flags=re.S | re.I,
    )

    content = re.sub(r'\bkashcotton\b', 'Reborn User', content, flags=re.I)

    content = re.sub(
        r'<div id="footer_container">.*?</div>\s*</div>\s*(?=\s*(?:<script|</body>))',
        lambda _: REBORN_FOOTER_HTML + "\n",
        content,
        count=1,
        flags=re.S | re.I,
    )
    content = re.sub(r'<div[^>]*id="footer_twitter"[^>]*>.*?</div>', '', content, flags=re.S | re.I)
    content = content.replace('href="/terms"', 'href="/legal/terms/"')
    content = content.replace('href="https://www.htc.com/us/terms/privacy/"', 'href="/legal/privacy/"')

    if is_downloads_page and "</body>" in content.lower():
        content = re.sub(r"</body>", lambda _: DOWNLOADS_JS + "\n</body>", content, count=1, flags=re.I)
    if is_unlock_wizard and "</body>" in content.lower():
        content = re.sub(r"</body>", lambda _: UNLOCK_TOKEN_JS + "\n</body>", content, count=1, flags=re.I)

    return content


def entry_key(r: dict) -> str:
    return "|".join(r[k] or "" for k in ("url", "device", "carrier", "region", "type", "description"))


def file_url(url: str, files_url: str = "") -> str:
    url = re.sub(r"^(?:https?:)?/{2,}(?=dl4\.htc\.com/)", "https://", url)
    return url.replace("https://dl4.htc.com/", files_url.rstrip("/") + "/", 1) if files_url else url


DEVICES = "devcenter/downloads/devices/"
REAL_NAMES = {
    "3.4.10-gd597c14": "dlxpul-3.4.10-gd597c14.zip",
    "hptg-1.1.772529": "hptg-1.1.772529.zip",
    "a52_dtul-3.10.49-gccc14c2.zip": "a52dtul-3.10.49-gccc14c2.zip",
    "ga_gb_mr-2.6.35-064c30e.tar.gz": "saga_gb_mr-2.6.35-064c30e.tar.gz",
    "primou-ics-2.0.16-d5b834a.tar.gz": "primou-ics-3.0.16-d5b834a.tar.gz",
    "legal_htc-desire-gingerbread-2.3-update-kernel-source-code": "HTC_Desire_Android_2.3_Upgrade.zip",
}
NOT_SAVED = re.compile(r"^(?:dream_9af60ed4|sapphire\.hep-357975db|kernel_hero_0078c992|heroc_ef05d31a|desirec_2\.6\.29_8a03cb9a"
                       r"|incrediblec_cc1c2268|legend_13be9c9c|vivo-2\.6\.35-GB_MR|ocluhljapan-4\.4\.192-perf\+)(?:\.tar)?(?:\.(?:bz2|gz))?$")


def distinct(rows: list[dict], key: str) -> list[str]:
    parts = (p.strip() for r in rows for p in (r[key] or "").split(","))
    return list(dict.fromkeys(p for p in parts if p and p != "N/A"))


def device_name(device: str) -> str:
    return device if device.startswith("HTC ") else "HTC " + device


def device_slug(device: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", device.lower().replace("+", " plus ")).strip("-")


def add_device_pages(root: pathlib.Path, entries: list[dict], files_url: str = "") -> int:
    e = html.escape
    devices = {}
    for r in entries:
        if r["device"] not in ("", "N/A"):
            devices.setdefault(r["device"], {}).setdefault(r.get("saved_as", r["filename"]), []).append(r)
    slugs = {d: device_slug(d) for d in devices}
    if len(set(slugs.values())) != len(slugs) or "devices" in slugs.values():
        raise ValueError("Two devices would share one page address")
    version_key = lambda v: [int(n) for n in re.findall(r"\d+", v)]
    notice = "" if files_url else DOWNLOAD_NOTICE.replace("The green button downloads", "Each Download button gets the file").replace("Each file's <strong>SHA-256</strong> link shows its checksum, so you can check your copy.", 'You can <a href="#check">check your copy</a> with the SHA-256 checksum under each file.').replace('<p class="rv-notice">', '<div class="rv-box">').replace("</p>", "</div>")

    def save(path, title, body):
        dest = root / path / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render_static_page(title, body), encoding="utf-8")

    for device, files in devices.items():
        name = device_name(device)
        rows = [r for group in files.values() for r in group]
        android = sorted({v.lstrip("v") for v in distinct(rows, "android_version")}, key=version_key)
        kernels = sorted(distinct(rows, "kernel"), key=version_key)
        span = lambda v: v[0] if len(v) == 1 else f"{v[0]} to {v[-1]}"
        count = f"{len(files)} file{'' if len(files) == 1 else 's'}"
        facts = [f"Android {span(android)}"] if android else []
        facts += [f"kernel {span(kernels)}"] if kernels else []
        summary = f"{count} HTC listed for the {name}" + (f", covering {' and '.join(facts)}" if facts else "")
        lines = []
        for filename, group in files.items():
            drive = group[0].get("drive")
            if drive:
                real = group[0].get("saved_as", filename)
                label = f'{e(real)}<div class="rv-get">{drive_links(real, drive)}</div>'
            elif "dl4.htc.com" not in group[0]["url"] and not files_url:
                label = "HTC's catalog gives no file name"
            elif files_url and not NOT_SAVED.match(filename):
                label = f'<a href="{e(group[0]["url"])}">{e(filename)}</a>'
            else:
                label = e(filename)
            if NOT_SAVED.match(filename):
                label += '<br><strong>Not saved:</strong> already gone from HTC\'s server. <a href="/status/#needed">Can you help?</a>'
            cells = [("File", label)]
            for heading, key in (("Kernel", "kernel"), ("Android", "android_version"), ("Size", "size_label"), ("Type", "type"),
                                 ("Carrier", "carrier"), ("Region", "region"), ("Software version", "description")):
                values = [v.lstrip("v") for v in distinct(group, key)] if key == "android_version" else distinct(group, key)
                cells.append((heading, e(", ".join(values[:1] if key == "size_label" else values))))
            anchor = f' id="f-{drive}"' if drive else ""
            lines.append(f"<tr{anchor}>" + "".join(f'<td data-label="{h}">{v}</td>' for h, v in cells) + "</tr>")
            if group[0].get("sha256"):
                lines.append(f'<tr class="rv-sum"><td colspan="{len(cells)}"><strong>SHA-256</strong> <code>{group[0]["sha256"]}</code> '
                             f'<button type="button" class="rv-copy" aria-label="Copy the SHA-256 checksum for {e(real)}">Copy</button></td></tr>')
        head = "".join(f'<th scope="col">{h}</th>' for h in ("File", "Kernel", "Android", "Size", "Type", "Carrier", "Region", "Software version"))
        path = f"devcenter/downloads/{slugs[device]}/"
        PAGES[path] = (f"{name} Kernel Source Code and Downloads", summary + ". With carriers, regions and software versions.")
        DEVICE_DATA[path] = [name, f"{name} kernel source"] + [f"Android {v}" for v in android] + [f"kernel {v}" for v in kernels]
        save(path, f"{e(name)} Kernel Source Code and Downloads", (
            f'<p class="rv-crumbs"><a href="/devcenter/downloads/">File search</a> &rsaquo; <a href="/{DEVICES}">All devices</a> &rsaquo; {e(name)}</p>\n'
            f"<p>{'This is' if len(files) == 1 else 'These are'} the {e(summary[2:] if len(files) == 1 else summary)}. Match the software version, carrier and region to your phone before you use a file.</p>\n"
            f'{notice}<table class="rv-table rv-files">\n<tr>{head}</tr>\n' + "\n".join(lines) + "\n</table>\n"
            '<div id="rv-sum-status" class="rv-sr" role="status" aria-live="polite"></div>\n'
            '<h2 class="rv-group" id="check">Check your download</h2>\n'
            "<p>A checksum is a fingerprint of a file. Run the command for your computer, with your file's name in place of FILE. "
            "If the result matches the SHA-256 shown above, your copy is complete and unchanged.</p>\n"
            "<ul>\n<li><strong>Windows:</strong> <code>certutil -hashfile FILE SHA256</code></li>\n"
            "<li><strong>Mac:</strong> <code>shasum -a 256 FILE</code></li>\n"
            "<li><strong>Linux:</strong> <code>sha256sum FILE</code></li>\n</ul>\n"
            "<h2 class=\"rv-group\">Related guides</h2>\n<ul>\n"
            '<li><a href="/bootloader/building_kernels/">How to build an HTC kernel from source</a></li>\n'
            '<li><a href="/bootloader/">Unlocking an HTC bootloader</a></li>\n'
            '<li><a href="/community/">HTC drivers, S-OFF and unlock resources</a></li>\n'
            '<li><a href="/assets/data/SHA256SUMS.txt">SHA-256 checksums for all saved files</a></li>\n</ul>\n<script type="text/javascript" src="/assets/js/checksums.js"></script>'))

    groups = {"HTC One": [], "HTC Desire": [], "HTC U series": [], "Other HTC devices": []}
    for device in sorted(devices, key=lambda d: [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", device_name(d).lower())]):
        group = ("HTC One" if re.match(r"one\b", device, re.I) else "HTC Desire" if device.startswith("Desire")
                 else "HTC U series" if re.match(r"HTC U", device) else "Other HTC devices")
        n = len(devices[device])
        groups[group].append(f'<li><a href="/devcenter/downloads/{slugs[device]}/">{e(device_name(device))}</a> ({n} file{"" if n == 1 else "s"})</li>')
    PAGES[DEVICES] = ("HTC Kernel Source Code by Device", f"Kernel source code and other downloads for {len(devices)} HTC phones, tablets and devices, "
                      "from the HTC Dream to the HTC U24 pro. Choose a device to see its files.")
    save(DEVICES, "HTC Kernel Source Code by Device", (
        '<p class="rv-crumbs"><a href="/devcenter/downloads/">File search</a> &rsaquo; All devices</p>\n'
        f"<p>Choose one of {len(devices)} HTC devices to see every file HTC listed for it. The same file can appear under more than one device.</p>\n"
        + "\n".join(f'<h2 class="rv-group">{g}</h2>\n<ul class="rv-devices">\n' + "\n".join(items) + "\n</ul>" for g, items in groups.items())))
    return len(devices) + 1


def build_revival(site_root: pathlib.Path, revival_root: pathlib.Path, inventory_json: pathlib.Path | None, base_url: str = "", files_url: str = ""):
    final_root, revival_root = revival_root, revival_root.with_name(revival_root.name + ".building")
    if revival_root.exists():
        shutil.rmtree(revival_root)
    shutil.copytree(site_root, revival_root, ignore=shutil.ignore_patterns(".DS_Store"))

    shutil.rmtree(revival_root / "member", ignore_errors=True)
    for spath in revival_root.rglob("S=*"):
        if spath.is_dir():
            shutil.rmtree(spath, ignore_errors=True)

    base = base_url.rstrip("/") + "/" if base_url else ""
    html_count = 0
    for fpath in revival_root.rglob("*.html"):
        rel = str(fpath.relative_to(revival_root)).replace("\\", "/")
        if rel.startswith("api/"):
            raw = fpath.read_text(encoding="utf-8", errors="replace")
            raw = re.sub(r'https?://(?:www\.)?htcdev\.com/', '/', raw)
            match = re.search(r'<title>(.*?)</title>', raw, re.S | re.I)
            title = html.unescape(match[1].strip()) if match else "HTC SDK Addon APIs"
            tags = preview_tags(title, "Javadoc API documentation.", page_path(rel), base)
            if not match:
                tags = f"<title>{title}</title>\n" + tags
            raw = re.sub(r'<meta name="description"[^>]*>', '', raw, flags=re.I)
            fpath.write_text(raw.replace('</head>', tags + '\n</head>', 1), encoding="utf-8")
            continue
        is_dl = rel in ("devcenter/downloads/index.html", "devcenter/downloads.html")
        is_wiz = rel.startswith("bootloader/unlock-instructions/")
        raw = fpath.read_text(encoding="utf-8", errors="replace")
        updated = rebrand_html(raw, is_downloads_page=is_dl, is_unlock_wizard=is_wiz)
        fpath.write_text(updated, encoding="utf-8")
        html_count += 1

    extra_pages = {
        "register/index.html": REGISTER_PAGE_HTML,
        "register/bootloader/index.html": REGISTER_PAGE_HTML,
        "open-letter/index.html": LETTER_PAGE_HTML,
        "community/index.html": COMMUNITY_PAGE_HTML,
        "questions/index.html": QUESTIONS_PAGE_HTML,
        "how-it-works/index.html": HOW_IT_WORKS_PAGE_HTML,
        "legal/terms/index.html": TERMS_PAGE_HTML,
        "legal/privacy/index.html": PRIVACY_PAGE_HTML,
        "status/index.html": STATUS_PAGE_HTML,
    }
    for rel_path, page_html in extra_pages.items():
        dest = revival_root / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page_html, encoding="utf-8")

    if inventory_json and inventory_json.exists():
        data_dest = revival_root / "assets" / "data" / "downloads.json"
        data_dest.parent.mkdir(parents=True, exist_ok=True)
        entries = json.loads(inventory_json.read_text(encoding="utf-8"))
        order_json = inventory_json.with_name("htcdev_live_order.json")
        if order_json.exists():
            rank = {key: i for i, key in enumerate(json.loads(order_json.read_text(encoding="utf-8")))}
            entries.sort(key=lambda r: rank.get(entry_key(r), len(rank)))
        entries.sort(key=lambda r: not r["device"])
        drive_json = inventory_json.with_name("drive_files.json")
        drive = json.loads(drive_json.read_text(encoding="utf-8")) if drive_json.exists() and not files_url else {}
        sums_txt = pathlib.Path("archive/SHA256SUMS.txt")
        sums = {name: digest for digest, name in (line.split("  ", 1) for line in sums_txt.read_text(encoding="utf-8").splitlines() if "  " in line)} if sums_txt.exists() else {}
        for r in entries:
            if r["device"] not in ("", "N/A"):
                r["page"] = f"/devcenter/downloads/{device_slug(r['device'])}/"
            r["url"] = file_url(r["url"], files_url)
            real = REAL_NAMES.get(r["filename"], r["filename"])
            if real in drive:
                r["drive"] = drive[real]
                if real in sums:
                    r["sha256"] = sums[real]
                if real != r["filename"]:
                    r["saved_as"] = real
        data_dest.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
        html_count += add_device_pages(revival_root, entries, files_url)
        print(f"[revival] Copied offline downloads index ({inventory_json.stat().st_size / 1024:.1f} KB)")

    data_dir = revival_root / "assets" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    for src_rel, dst_name in (
        ("archive/SHA256SUMS.txt", "SHA256SUMS.txt"),
        ("archive/SHA256SUMS_deep_rip.txt", "SHA256SUMS_deep_rip.txt"),
    ):
        src_p = pathlib.Path(src_rel)
        if src_p.exists():
            shutil.copy2(src_p, data_dir / dst_name)

    enhance_site(revival_root, base_url, files_url)
    if final_root.exists():
        shutil.rmtree(final_root)
    revival_root.rename(final_root)
    print(f"[revival] Built HTCdev Reborn in {final_root} ({html_count + len(extra_pages)} HTML pages)")


def main():
    parser = argparse.ArgumentParser(description="Fetch missing HTCdev assets and build HTCdev Reborn")
    parser.add_argument("--site", default="archive/site", help="Raw mirrored site directory")
    parser.add_argument("--out", default="archive/revival", help="Output directory for HTCdev Reborn")
    parser.add_argument("--inventory", default="archive/inventory/htcdev_entries.json", help="Downloads inventory JSON")
    parser.add_argument("--skip-fetch", action="store_true", help="Skip downloading missing CSS assets")
    parser.add_argument("--base-url", default="", help="Public address, e.g. https://example.com. Makes social URLs absolute and enables sitemap.xml and canonical links")
    parser.add_argument("--files-url", default="", help="Where you host the files, e.g. https://files.example.com. Keeps HTC's paths (/RomCode/...)")
    args = parser.parse_args()
    for flag, url in (("--base-url", args.base_url), ("--files-url", args.files_url)):
        if url and not re.match(r"https://[^\s\"'<>]+$", url):
            parser.error(f"{flag} must be a full https:// address")

    site_root = pathlib.Path(args.site)
    revival_root = pathlib.Path(args.out)
    inv_path = pathlib.Path(args.inventory)

    if not args.skip_fetch:
        fetch_missing_assets(site_root)

    build_revival(site_root, revival_root, inv_path if inv_path.exists() else None, args.base_url, args.files_url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
