#!/usr/bin/env python3
import base64
import datetime
import hashlib
import html
import json
import os
import pathlib
import re
import shutil

SITE_NAME = "HTCdev Reborn"
STATUS_FEED = "https://htcdev-reborn-status.kashccotton.workers.dev/"
CLOSED_FLAG = "https://htcdev-reborn.github.io/closed.json"
IA_SEARCH = "https://archive.org/search?query=htcdev-reborn"
SITE_VERIFICATION = {"google-site-verification": "mPP41fR0dl71wG2KoKNNR8BN9KoxFY9ZCNEyTinYhgI", "msvalidate.01": ""}
OSDK = "devcenter/opensense-sdk/"
BLE = OSDK + "bluetooth-smart/"
LEG = OSDK + "legacy-apis/"
WIZ = "bootloader/unlock-instructions/"

PAGES = {
    "": ("HTCdev Reborn: Unofficial HTC Developer Archive", "Unofficial community archive of htcdev.com: HTC kernel source code, bootloader unlock guides and OpenSense SDK documentation."),
    "devcenter/": ("HTC Developer Center Archive", "Start here for the archived HTC OpenSense SDK, bootloader unlock guides and kernel source code downloads."),
    "devcenter/downloads/": ("HTC Kernel Source Code Downloads", "Search HTC kernel source code, framework files and RUU listings by device, carrier, region and Android version."),
    "bootloader/": ("Unlock Your HTC Bootloader", "HTC's archived bootloader unlock guide: supported devices, risks, warranty effects and where to start."),
    WIZ: ("Unlock HTC Bootloader: Steps 1 to 4", "Boot an HTC phone into bootloader or download mode, connect it over USB and get the fastboot tool."),
    WIZ + "page-2/": ("Unlock HTC Bootloader: Steps 5 to 7", "Run fastboot oem get_identifier_token, copy the identifier token and check its format in your browser."),
    WIZ + "page-3/": ("Unlock HTC Bootloader: Token Submission", "HTC's archived token submission page, with a local format checker. HTC's signing service is not available here."),
    WIZ + "page-4/": ("Unlock HTC Bootloader: Flash Unlock_code.bin", "Flash a saved Unlock_code.bin with fastboot and confirm the bootloader unlock on your HTC phone."),
    "bootloader/faq/": ("HTC Bootloader Unlock FAQ", "What a bootloader is, why HTC locked it, and answers to common questions about unlocking HTC phones."),
    "bootloader/preview_unlock_process/": ("HTC Bootloader Unlock Process Overview", "A diagram and PDF of the five stages in HTC's official bootloader unlock process."),
    "bootloader/about_unlock_process/": ("HTC S-ON, S-OFF, Locked and Unlocked Explained", "What the UNLOCKED, LOCKED, S-ON and S-OFF labels on the HTC bootloader screen mean for custom ROMs."),
    "bootloader/rom_flashing_guide/": ("HTC ROM Flashing Guide", "HTC's best practices for flashing ROMs and RUUs from a computer or directly from the device."),
    "bootloader/building_kernels/": ("How to Build an HTC Kernel From Source", "Download HTC kernel source, set up a toolchain and build a kernel, using the Droid DNA as an example."),
    OSDK: ("HTC OpenSense SDK", "Archived documentation for the HTC OpenSense SDK, which gave Android apps access to HTC Sense features."),
    OSDK + "opensense-overview/": ("HTC OpenSense SDK Overview", "What the HTC OpenSense SDK offered Android developers and how it connected apps to HTC Sense."),
    OSDK + "htc-dual-lens-api/": ("HTC Dual Lens SDK for the One M8 Duo Camera", "How the HTC One (M8) Duo Camera captures depth, with UFocus, Foregrounder and Dimension Plus examples."),
    OSDK + "htc-dual-lens-api/sdk-overview-sample-code/": ("HTC Dual Lens SDK Sample Code", "Contents of the HTC Dual Lens SDK and its DimensionPlusDemo and DualLensDemo sample projects."),
    BLE: ("HTC Bluetooth Low Energy API", "Overview of Bluetooth Low Energy support on HTC phones and the HTC BLE API."),
    BLE + "htc-fetch/": ("HTC Fetch Developer Guide", "Developer notes for HTC Fetch, a Bluetooth Low Energy tag for finding your phone or belongings."),
    BLE + "htc-ble-api-and-4.3/": ("HTC BLE API and the Android 4.3 BLE API", "How the HTC BLE API relates to the Android 4.3 Bluetooth Low Energy API, with compatibility samples."),
    BLE + "ble-additional-samples/": ("HTC BLE API Samples", "Sample code for the HTC Bluetooth Low Energy API, including the BleActionLog demo."),
    BLE + "ble-faq/": ("HTC Bluetooth Low Energy FAQ", "Which HTC devices support Bluetooth Low Energy, and other answers for BLE developers."),
    LEG: ("HTC OpenSense Legacy APIs", "Index of legacy HTC OpenSense APIs: IR, 3D, Scribe pen, lock screen, common controls and more."),
    LEG + "htc-ir-api/": ("HTC IR API: Consumer Infrared", "Documentation for the HTC IR API, which let apps use a phone's infrared port as a remote control."),
    LEG + "stereoscopic-3d/": ("HTC Stereoscopic 3D API for EVO 3D", "How glasses-free 3D works on the HTC EVO 3D and how to use the Stereoscopic 3D API."),
    LEG + "tablet-pen/": ("HTC Scribe Pen API", "Documentation and samples for the HTC Scribe Pen API: PenMenu, the painting engine and pen events."),
    LEG + "lock-screen/": ("HTC Lock Screen API", "Documentation for building custom HTC Sense lock screens with the Lock Screen API."),
    LEG + "common-controls/": ("HTC Common Controls", "HTC Sense interface controls for Android apps, including date and time pickers, list views and TabPlus."),
    LEG + "sound-enhancer/": ("HTC Sound Enhancer API", "Documentation for adding HTC audio effects to Android apps with the Sound Enhancer API."),
    LEG + "media-link-hd/": ("HTC Media Link HD API", "Documentation for sending media from an HTC phone to a TV with the Media Link HD API."),
    LEG + "video-call/": ("HTC Video Call API", "Documentation for developing Android video calling apps with the HTC Video Call API."),
    LEG + "api-reference/": ("HTC OpenSense API Reference", "Package and class reference for the legacy HTC OpenSense SDK add-on APIs."),
    LEG + "release-notes/": ("HTC OpenSense SDK Release Notes", "Release history for the legacy HTC OpenSense SDK APIs."),
    OSDK + "android-quickguides/": ("Android SDK QuickGuides From HTC", "HTC's early Android SDK setup guide, with command line builds, ADB commands and emulator shortcuts."),
    OSDK + "mdm/": ("HTCpro MDM APIs", "Overview of the HTCpro mobile device management APIs, which HTC offered to selected partners."),
    "resources/": ("Android and HTC Developer Resources", "Archived HTC developer resources: Android and Windows Phone basics, device frames, partner links and FAQs."),
    "resources/android-basics/": ("Android Basics From HTC", "HTC's introduction to Android development and to setting up an Android development environment."),
    "resources/android-links/": ("Android Developer Links", "HTC's list of external Android developer sites, communities and open source references."),
    "resources/links/": ("HTC Partner Resource Links", "HTC's original list of platform, carrier and chipset developer programs."),
    "resources/windows-phone/": ("Windows Phone Basics From HTC", "HTC's Windows Phone 8 developer page, featuring the HTC 8X and 8S. Recovered from a 2015 capture."),
    "resources/market-your-app/": ("Market Your App: HTC Device Frames", "Windows Phone 8X by HTC device frames for app screenshots. Recovered from a 2016 capture."),
    "resources/faq/": ("HTCdev General FAQs", "Archived answers to general questions about HTCdev, HTC devices and the Developer Center."),
    "resources/affiliates/": ("HTC Developer Affiliates", "Developer programs HTC recommended, including Android Developers, NVIDIA Tegra and Snapdragon."),
    "events/": ("HTC Developer Events", "The last developer events listed on HTCdev before it closed."),
    "about/": ("About HTCdev", "HTC's original description of the HTCdev program and what it offered developers."),
    "open-letter/": ("An Open Letter to HTC About Bootloader Unlocking", "A public request to HTC: release an offline bootloader unlock service before HTCdev closes on December 31, 2026."),
    "community/": ("HTC Drivers, S-OFF and Unlock Resources", "HTC USB drivers, ADB and fastboot tools, and community S-OFF and unlock methods by device."),
    "questions/": ("HTCdev Shutdown: Questions and Answers", "Is HTCdev shut down? Where to download HTC kernel source code, and whether you can still unlock an HTC bootloader without HTC's server."),
    "how-it-works/": ("How HTCdev Reborn Works", "What this unofficial archive preserves, how its download catalog works, and why it cannot sign unlock codes."),
    "status/": ("Archive Status and Upload Log", "Live progress of the HTCdev Reborn file archive: what is uploaded to Internet Archive, what is left, and the latest files."),
    "legal/terms/": ("Terms and Non-Affiliation Disclaimer", "HTCdev Reborn is an independent archive and is not affiliated with HTC Corporation. Read the terms of use."),
    "legal/privacy/": ("Privacy Policy", "HTCdev Reborn has no accounts, ads, trackers or analytics. Read the privacy policy."),
    "terms/": ("Original HTCdev Terms of Use (2013)", "HTC's original HTCdev website terms of use, dated October 23, 2013, kept for reference."),
    "register/": ("No Account Required", "HTCdev Reborn needs no account. Browse all archived pages and downloads without signing in."),
    "register/bootloader/": ("No Account Required", "HTCdev Reborn needs no account. Browse all archived pages and downloads without signing in."),
    "404.html": ("Page Not Found", "This page is not in the HTCdev Reborn archive."),
    "myapp/": ("HTCdev Reborn: Unofficial HTC Developer Archive", "Unofficial community archive of htcdev.com."),
}
DEVICE_DATA = {}
CANONICAL = {"myapp/": "", "register/bootloader/": "register/"}
QUESTIONS = [
    ("Is HTCdev shut down?",
     'HTC scheduled HTCdev (htcdev.com), its developer site, to close on December 31, 2026. HTCdev Reborn is an unofficial archive that keeps its guides, SDK documentation and downloads available. '
     'It is not run by or affiliated with HTC.'),
    ("Where can I download HTC kernel source code now?",
     'From the <a href="/devcenter/downloads/devices/">list of HTC devices</a> on this site. Choose a phone to see its kernel source files, with carriers, regions, Android versions, software versions and SHA-256 checksums. '
     'You can also <a href="/devcenter/downloads/">search every file</a>. Downloads are free and need no account.'),
    ("Can I still unlock an HTC bootloader after HTCdev closes?",
     'Yes, if you already have the Unlock_code.bin file HTC emailed you for that exact phone. Follow the <a href="/bootloader/unlock-instructions/page-4/">flashing instructions</a>. '
     'Without that file, HTC\'s official method no longer works once its server is offline. Some models have <a href="/community/">third-party S-OFF and unlock methods</a>, which depend on the model and firmware.'),
    ("Can HTCdev Reborn create an Unlock_code.bin file?",
     'No. Only HTC\'s server can create that file, because it signs each one with a private key HTC has never released. Be careful of anyone who claims to sell official HTC unlock codes. '
     'We have <a href="/open-letter/">asked HTC to release an offline unlock tool</a>.'),
    ("Will an Unlock_code.bin file from one phone work on another?",
     "No. Each file is made for one phone, from that phone's own identifier token. Never post your token or Unlock_code.bin publicly."),
    ("How much of HTC's download catalog was saved?",
     'We saved 1,689 of the 1,702 files in the catalog. HTC\'s server no longer had nine kernel source packages, and four catalog entries never named a file. '
     'The <a href="/status/#needed">missing files are listed here</a>, in case you have a copy.'),
    ("Does the archive include RUUs or stock ROMs?",
     'Only a few. HTC\'s developer catalog was almost entirely kernel source code, which is used to build a kernel and is not a ready-to-flash ROM. '
     'Files marked RUU, Stock UI or Framework can be found with the <a href="/devcenter/downloads/">file search</a>.'),
    ("How do I know a download is complete and unchanged?",
     "Compare its SHA-256 checksum with the one shown under the file on its device page. Each device page has the command for Windows, Mac and Linux."),
    ("Is the HTC OpenSense SDK documentation still available?",
     'Yes. The archive has the <a href="/devcenter/opensense-sdk/">OpenSense SDK guides</a> and the <a href="/devcenter/opensense-sdk/legacy-apis/api-reference/">API reference</a>. '
     'Some reference pages, including Media Link HD and DLNA, were already gone from HTC\'s server.'),
    ("Who runs HTCdev Reborn?",
     'Kash Cotton runs it as an unofficial community project. The <a href="https://github.com/HTCdev-Reborn">code is on GitHub</a>. Original HTC content belongs to HTC or its licensors.'),
]

REDIRECTS = {
    "bootloader/disclaimer": "bootloader/",
    "bootloader/legal-acceptance": "bootloader/",
    "bootloader/token-submitted": "bootloader/unlock-instructions/page-4/",
}
NOINDEX = {"404.html", "myapp/", "register/", "register/bootloader/"}

_U = "/images/uploads/"
_B = _U + "bootloader/"
_D = _U + "devcenter/"
ALT = {
    "/managed-assets/images/boot-image-bootloader.png": "",
    _U + "ruu_running.jpg": "HTC Android Phone ROM Update Utility welcome screen, warning that the update deletes all data on the phone",
    _U + "hboot.jpg": "HBOOT screen on an unlocked, S-ON phone. Menu: Fastboot, Recovery, Factory Reset, Simlock, Image CRC, Show Barcode",
    _U + "fastboot_unlocked_not_connected.jpg": "Fastboot screen on an unlocked phone with no USB connection. The red label reads FASTBOOT",
    _U + "fastboot_locked_connected.jpg": "Fastboot screen on a locked phone connected over USB. The red label reads FASTBOOT USB",
    _U + "terminal_flashing.png": "Terminal running fastboot oem rebootRUU, then fastboot flash zip with an RUU file, with OKAY results",
    _U + "HtcBleActionLog_Device.png": "BLE Action Log app scanning and listing two devices, a Polar H7 and a COOKOO watch",
    _U + "HtcBleActionLog_Settings.png": "Android Bluetooth settings showing a paired Polar H7 heart rate monitor",
    _U + "HtcBleActionLog_Notifications.jpg": "Sensor circuit board beside an HTC phone that is logging its temperature readings",
    _U + "HtcBleActionLog_Notifications2.jpg": "Hand holding the sensor board while the phone logs a higher temperature reading",
    _U + "BLEcompat.png": "BLE Device Scan app listing an HTC Fetch and a Wahoo heart rate monitor",
    _U + "htc-fetch-logo": "HTC Fetch",
    _U + "htc-fetch.png": "HTC Fetch, a small square black Bluetooth tag",
    _U + "HTCFetchSettings.png": "HTC Fetch settings: Rename, Unpair, Find HTC Fetch, and a proximity alert option",
    _U + "PenEventDemo.png": "PenEvent demo with handwritten text and a color picker wheel",
    _U + "PenMenuDemo.png": "PenMenu demo with handwriting and the round pen menu in the corner",
    _U + "SingleAPKDemo.png": "SingleApkDemo app with Start Typing and Start Drawing buttons",
    _U + "hellopen.png": "HelloPen app with a hand-drawn tic-tac-toe game",
    _U + "penapichoices.png": "Table of choices. PenMenu: HTC's PenMenu or your own menu controls. Painting engine: HtcPaintingView or your own drawing code. PenEvent: HTC's PenEvent motion events or the ICS Pen API motion events",
    _U + "penoverview.png": "PenMenu shows available pens and passes the user's choice to the painting engine. The painting engine draws strokes and saves or loads stroke data. PenEvent, the low level API, manages pen events and pen buttons",
    _U + "penscrollpainting.png": "Scroll painting demo with handwriting and a menu: Pen, Color, Width, Eraser, Undo, Clear",
    _U + "VideoCall.png": "", _U + "ir.png": "",
    _U + "Dual_Flash.jpg": "Back of the HTC One (M8) showing its two cameras and dual flash",
    _U + "bokeh2.png": "The same group portrait twice: everything in focus, then with a blurred background",
    _U + "dimension_plus_700_1.png": "Dimension Plus photo of a seated woman and a standing man, seen from one angle",
    _U + "dimension_plus_700_2.png": "The same photo seen from a slightly different angle",
    _U + "foregrounder2.png": "Original beach photo above the Foregrounder version, where the background becomes a pencil sketch",
    _U + "ufocus2.png": "The same photo focused on the man in the foreground, then on the woman in the background",
    _U + "duallensvideo.png": "HTC One (M8) dual cameras projecting layered images",
    _U + "DimensionPlusDemo.png": "DimensionPlus Demo app showing a beach photo",
    _U + "DualLensDemo.png": "DualLens Demo app showing a color depth map above the original photo of two people",
    _U + "DualSDKPackage.png": "HTCDualLensSDKPreview folder: DependencyLibs with armeabi-v7a, htcduallens.jar, htccustomization.jar and libMatrix.jar; samples with DimensionPlusDemo and DualLensDemo; README.txt; docs",
    _U + "bootloader_screen.png": "Bootloader screen labeled UNLOCKED on the first line and S-ON at the end of the second line",
    _B + "Unlock_2.png": "Hold Volume Down and press Power",
    _B + "Unlock_3b.png": "Fastboot menu with Bootloader highlighted, above Reboot, Reboot Bootloader and Power Down. Volume keys move the selection",
    _B + "Unlock_4.png": "Phone connected to a laptop by USB",
    _B + "Unlock_Process.png": "Unlock process. 1: the user runs a fastboot command from a PC to request the device identifier token. 2: the token appears on the PC. 3: the user submits it to HTC. 4: HTC's key generator emails back an unlock file. 5: the user flashes the file to unlock the device",
    _B + "step8.png": "Command prompt running fastboot oem get_identifier_token",
    _B + "pict_6a.png": "Token output where every line starts with INFO. Only the text after INFO is highlighted for copying",
    _B + "pict_6b.png": "Token output where every line starts with (bootloader). Only the text after that prefix is highlighted for copying",
    _B + "pict7.png": "Token field filled with a complete token, from the Identifier Token Start line to the Identifier Token End line",
    _B + "step12.png": "Command prompt running fastboot flash unlocktoken Unlock_code.bin and reporting: unlock token check successfully",
    _B + "step13.jpg": "Unlock bootloader screen on the phone. It warns that unlocking may void the warranty and deletes all personal data. Volume keys choose Yes or No and Power confirms",
    _B + "tabletpen_icon.png": "",
    _D + "Bluetooth-watch-03b.png": "", _D + "common_cnt_icon.png": "", _D + "s3d_icon.png": "",
    _D + "Carousel.png": "TabPlus carousel demo with a row of scrolling icon tabs under an image",
    _D + "TabPlus4.png": "TabPlus for Sense 4.0 with labeled tabs: Family, Location, Shared, Messages, Photos",
    _D + "DatePicker.png": "Date picker with scrolling month, day and year wheels",
    _D + "TimePicker.png": "Time picker with scrolling hour, minute and AM/PM wheels",
    _D + "HtcListViewSimple.png": "HtcListView demo showing a plain list of items",
    _D + "Parrallax_Barrier.png": "Parallax barrier diagram: a slotted barrier above the LCD pixels sends alternate pixels to the left and right eyes, with the backlight below",
    _D + "S3D-03b.png": "Person holding the phone level and centered in front of their eyes",
    _D + "evo3d_rev.png": "Back of the HTC EVO 3D with its two cameras",
    _U + "resources/Android_Header-02.png": "",
    _U + "affiliates/android_dev_live.png": "Android Developers", _U + "affiliates/nvidia.png": "NVIDIA",
    _U + "affiliates/Snapdragon-Developer-Program.png": "Snapdragon Developer Program",
    _U + "blurbs/lock_icon_lrg.png": "", _U + "blurbs/medialink_icon_lrg.png": "", _U + "blurbs/sound_icon_lrg.png": "",
    _U + "resources/HTCHomepageHero.png": "HTC 8X phones in blue, black, red and yellow",
    _U + "resources/AccordBlue-Web.png": "Blue HTC 8X frame with a blank screen for your app screenshot",
    _U + "resources/AccordNeon-Web.png": "Yellow HTC 8X frame with a blank screen for your app screenshot",
    _U + "resources/AccordRed-Web.png": "Red HTC 8X frame with a blank screen for your app screenshot",
    _U + "resources/AccordBlack-Web.png": "Black HTC 8X frame with a blank screen for your app screenshot",
    _U + "resources/sdkavdmgr2.png": "Android SDK and AVD Manager on the Available packages tab, listing the Android Repository, third party and user add-ons",
    _U + "resources/avds.png": "Android SDK and AVD Manager on the Virtual devices tab, listing five emulators from Android 1.6 to 3.0",
    _D + "createavd.png": "Create new Android Virtual Device window, set to name 2.3 and target Android 2.3.3",
    _D + "android_header.png": "", _U + "blurbs/htcpro_apis_icon_lrg.png": "",
    _U + "sidebar/resources_a.png": "Develop in a whole new dimension with HTC's Stereoscopic 3D SDK",
    _U + "sidebar/resources_b.png": "Behold the power of the pen with the HTC OpenSense Pen SDK",
    _U + "sidebar/resources_c.png": "HTC Sense, now open for your business",
    _U + "sidebar/resources_d.png": "User-centric Android development has never made more Sense",
    "/assets/img/sdk/marquee-sdk-box.png": "",
    "/managed-assets/images/homepage-thumb-sdk.png": "",
    "/managed-assets/images/homepage-thumb-bootloader.png": "",
    "/managed-assets/images/homepage-thumb-rom.png": "",
}

WINDOWS_PHONE_PANEL = """<div class="landing_marquee_panel landing_marquee_panel_right">
          <div class="landing_marquee_panel_image_right">
            <img src="/managed-assets/images/resources_windows_device.png" alt="">
          </div>
          <div class="landing_marquee_panel_content">
            <h2>Windows Phone Basics</h2>
            <p>Get to know the Windows Phone<sup>&reg;</sup> platform and find links to help you start developing solutions.</p>
            <a href="/resources/windows-phone" class="green-button"><span>Read More</span></a>
          </div>
        </div>

        <div class="clear"></div>
      </div>
"""
MORE_RESOURCES = """
      <div class="rv-panels">
        <div class="panel rv-panel-1">
          <div class="panel_icon"></div>
          <h3>Android Resource Links</h3>
          <p>Find useful Android resource links to help you start developing solutions.</p>
          <a href="/resources/android-links" class="green-button"><span>See Android Links</span></a>
        </div>
        <div class="panel rv-panel-2">
          <div class="panel_icon"></div>
          <h3>Market Your App</h3>
          <p>Get your app noticed. Frame your app screenshots in the Windows Phone 8X by HTC.</p>
          <a href="/resources/market-your-app" class="green-button"><span>Get Frames</span></a>
        </div>
        <div class="panel rv-panel-3">
          <h3>Partner Resource Links</h3>
          <p>Find developer programs from platform, carrier and chipset partners.</p>
          <a href="/resources/links" class="green-button"><span>See Partners</span></a>
        </div>
        <div class="clear"></div>
      </div>
"""


def restore_resources(t: str, path: str) -> str:
    if path == "resources/":
        t, a = re.subn(r'<div class="landing_marquee_panel landing_marquee_panel_right">.*?(?=\s*<div id="panels">)',
                       lambda _: WINDOWS_PHONE_PANEL, t, count=1, flags=re.S)
        t, b = re.subn(r'(<div id="panel_right"|<div class="panel" id="panel_right")(.*?)(<div class="clear"></div>\s*</div>)',
                       lambda m: m[0] + MORE_RESOURCES, t, count=1, flags=re.S)
        if not (a and b):
            print("[enhance] WARNING: resources page layout changed; panels not restored")
        return t
    item = '<li><a class="{}" href="/resources/{}">{}</a></li>\n                '
    if "navwindows-phone" not in t:
        t = re.sub(r'(?=<li><a\s+class="navfaq")', lambda _: item.format("navwindows-phone", "windows-phone", "Windows Phone&reg; Basics")
                   + item.format("navmarket-your-app", "market-your-app", "Market Your App"), t, count=1)
    return re.sub(r'(<li><a\s+class="navaffiliates".*?</li>)',
                  lambda m: m[1] + "\n                " + item.format("navlinks", "links", "Partner Resource Links").rstrip(), t, count=1, flags=re.S)


_H1_SCOPES = r"#content_header|\.homepage_marquee|\.landing_marquee_panel|\.devcenter \.devBubble"


THEME = pathlib.Path(__file__).resolve().parent / "theme"
THEME_FOLDERS = {".css": "assets/css", ".js": "assets/js", ".png": "assets/img"}
DARK_LINK = ('<link rel="stylesheet" id="rv-dark" href="/assets/css/{}" media="screen and (prefers-color-scheme: dark)">\n'
             '<script type="text/javascript" src="/assets/js/theme.js"></script>\n')

LETTER_BANNER = ('<div class="rv-banner" role="region" aria-label="Open letter to HTC"><strong>HTC is closing HTCdev on December 31, 2026.</strong> '
                 '<span>Help keep bootloader unlocking possible.</span> <span class="rv-banner-links"><a href="/open-letter/">Read our open letter to HTC</a> '
                 '<a href="/open-letter/#help">How you can help</a></span></div>')

DRIVE_FOLDER = "https://drive.google.com/drive/folders/1EaFy0yD7K_uDqdJRWVfm-QhrJ6tB9mb_"
DOWNLOAD_NOTICE = (
    f'<p class="rv-notice"><strong>These are our saved copies, not HTC\'s server.</strong> The green button downloads from Google. For files over 100 MB, Google first says it can\'t scan them for viruses. Click <strong>Download anyway</strong> to continue. '
    f'Each file\'s <strong>SHA-256</strong> link shows its checksum, so you can check your copy. If Google says a file has had too many downloads, '
    f'try again in a day or look for it on <a href="{IA_SEARCH}" target="_blank" rel="noopener">Internet Archive</a>. '
    f'You can also <a href="{DRIVE_FOLDER}" target="_blank" rel="noopener">open the whole folder in Google Drive</a>.</p>\n')


def drive_links(name: str, drive_id: str, icon: bool = False) -> str:
    e = html.escape
    label = f"Download {e(name)}"
    face = f'<img src="/assets/img/search/download.png" style="margin-top: 6px;" alt="{label}">' if icon else f'Download<span class="rv-sr"> {e(name)}</span>'
    return (f'<a href="https://drive.google.com/uc?export=download&amp;id={drive_id}" class="white-button" target="_blank" rel="noopener" title="{label}"><span>{face}</span></a>'
            f'<a href="https://drive.google.com/file/d/{drive_id}/view" class="rv-drive" target="_blank" rel="noopener" title="Open {e(name)} in Google Drive">Drive<span class="rv-sr">: {e(name)}</span></a>')


SAFE_PACKAGE = r'''if(/^\/api\/(?!.*\.\.)[\w\/.\-]+(#[\w.()\-, ]*)?$/.test(packageUrl || '') && $("#api").length){'''


def secure_html(t: str, inline_handlers: bool = False, connect: str = "") -> str:
    t = t.replace('if(packageUrl && $("#api")){', SAFE_PACKAGE)

    def blank(m):
        return m[0] if re.search(r"\srel=", m[0]) else m[0][:-1].rstrip() + ' rel="noopener">'
    t = re.sub(r'<a\b[^>]*target="_(?:blank|new)"[^>]*>', blank, t)
    hashes = ""
    if not inline_handlers:
        found = [body for attrs, body in re.findall(r"<script\b([^>]*)>(.*?)</script>", t, re.S) if "src=" not in attrs and "ld+json" not in attrs]
        digest = lambda b: base64.b64encode(hashlib.sha256(b.replace("\r\n", "\n").encode()).digest()).decode()
        hashes = "".join(f" 'sha256-{h}'" for h in dict.fromkeys(map(digest, found)))
    policy = ("default-src 'self'; script-src 'self' 'unsafe-inline'" + hashes + "; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
              + (f"connect-src 'self' {connect}; " if connect else "") +
              "object-src 'none'; base-uri 'none'; form-action 'none'")
    tag = f'<meta http-equiv="Content-Security-Policy" content="{policy}">\n'
    if '<meta charset="UTF-8">' in t:
        return t.replace('<meta charset="UTF-8">', '<meta charset="UTF-8">\n' + tag.rstrip(), 1)
    return re.sub(r"(<head[^>]*>)", lambda m: m[1] + '\n<meta charset="UTF-8">\n' + tag, t, count=1, flags=re.I)


ANDROID_DOCS = "https://developer.android.com/"
NEW_TAB = ' target="_blank" rel="noopener"'


def fix_api_links(t: str, page: pathlib.Path, api: pathlib.Path, anchors: dict) -> str:
    def link(m):
        before, href, after = m[1], html.unescape(m[2]), m[3]
        away = lambda url: f'<a{before} href="{html.escape(url)}"{after}{NEW_TAB}>'
        plain = f"<a{before}{after}>"
        if re.match(r"(?:https?:)?//", href):
            return away(re.sub(r"^(?:http:)?//(?=(?:developer|d|source)\.android\.com|code\.google\.com)", "https://", href))
        if re.match(r"[a-z]+:|/|#|$", href):
            return m[0]
        if href.startswith("null") or "guide/appendix/api-levels" in href:
            return plain
        path, _, anchor = href.partition("#")
        target = pathlib.Path(os.path.normpath(page.parent / path))
        if not target.is_relative_to(api):
            return plain
        docs = target.relative_to(api).as_posix()
        on_android = re.match(r"guide/|resources/|reference/(?:android|java|javax|org)/", docs)
        if not target.exists():
            return away(ANDROID_DOCS + docs + ("#" + anchor if anchor else "")) if on_android else plain
        if anchor and target in anchors and anchor not in anchors[target]:
            return away(ANDROID_DOCS + docs + "#" + anchor) if on_android else f'<a{before} href="{html.escape(path)}"{after}>'
        return m[0]
    t = re.sub(r'<link\b[^>]*favicon\.ico[^>]*>', '<link rel="shortcut icon" href="/favicon.ico">', t)
    return re.sub(r'<a\b([^>]*?)\shref="([^"]*)"([^>]*)>', link, t)


def api_head(t: str, docs: str, base: str) -> str:
    name = re.sub(r"^reference/|/package-summary$", "", docs[:-5])
    fixed = {"index": ("HTC OpenSense API Reference", "HTC OpenSense SDK add-on API documentation."),
             "packages": ("Packages in the HTC OpenSense API", "Every package in the HTC OpenSense SDK add-on APIs, with a link to its classes."),
             "classes": ("Classes in the HTC OpenSense API", "Every class and interface in the HTC OpenSense SDK add-on APIs, listed by name.")}
    if name in fixed:
        title, desc = fixed[name]
    else:
        dotted = name.replace("/", ".")
        title = f"{dotted} | HTC OpenSense API"
        plain = lambda s: re.sub(r"\s+([.,;:)])", r"\1", re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))).strip()
        found = re.search(r"<h2>Class Overview</h2>(.*?)(?:</div>|<h2)", t, re.S)
        about = plain(found[1]) if found else ""
        kind = "package" if docs.endswith("package-summary.html") else "class"
        desc = f"{dotted}: {about}" if about else f"Reference for the {dotted} {kind} in the HTC OpenSense SDK add-on APIs."
        if len(desc) > 160:
            desc = desc[:157].rsplit(" ", 1)[0].rstrip(".,;:") + "..."
    path = "api/addon-docs/" + re.sub(r"(?:index)?\.html$", "", docs)
    t = re.sub(r"<title>.*?</title>", lambda _: f"<title>{html.escape(title)}</title>", t, count=1, flags=re.S)
    t = re.sub(r'<meta name="description".*?<link rel="apple-touch-icon"[^>]*>', lambda _: preview_tags(title, desc, path, base), t, count=1, flags=re.S)
    return t.replace("</head>", f'<link rel="canonical" href="{html.escape(base + path)}">\n</head>', 1) if base else t


def enhance_api(root: pathlib.Path, base: str = "") -> list[str]:
    api = root / "api/addon-docs"
    if not api.exists():
        return []
    names = []
    pages = {f: f.read_text(encoding="utf-8", errors="replace") for f in sorted(api.rglob("*.html"))}
    anchors = {f: {html.unescape(a) for a in re.findall(r'\b(?:id|name)="([^"]+)"', t)} for f, t in pages.items()}
    for f, t in pages.items():
        docs = f.relative_to(api).as_posix()
        t = api_head(fix_api_links(t, f, api, anchors), docs, base)
        t = t.replace("</head>", '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                      '<link rel="stylesheet" href="/assets/css/api.css">\n' + DARK_LINK.format("api-dark.css") + "</head>", 1)
        f.write_text(secure_html(t, inline_handlers=True), encoding="utf-8")
        rel = f.relative_to(api / "reference").as_posix() if "reference" in f.parts else ""
        if "/" in rel:
            package = f.stem == "package-summary"
            names.append(((rel.rsplit("/", 1)[0] if package else rel[:-5]).replace("/", "."), rel, "package" if package else "class"))
    script = api / "assets/doclava-developer-reference.js"
    if script.exists():
        js = script.read_text(encoding="utf-8", errors="replace")
        script.write_text(js.replace("var full = document.location.pathname;",
                                     "var full = document.location.pathname.replace(/([^\\/])$/, '$1.html').replace(/\\.html\\.html$/, '.html');", 1), encoding="utf-8")
    data = [{"id": i, "label": label, "link": link, "type": kind} for i, (label, link, kind) in enumerate(sorted(names))]
    (api / "reference/lists.js").write_text("var DATA = " + json.dumps(data) + ";\n", encoding="utf-8")
    listed = (f.relative_to(root).as_posix() for f in pages)
    return [p[:-5] for p in listed if p.startswith("api/addon-docs/reference/") and "/reference/android/" not in p]


def patch_css(css: str) -> str:
    def each(m):
        out = []
        for sel in m.group(1).split(","):
            out.append(sel)
            extra = sel
            if re.search(rf"(?:{_H1_SCOPES}) h2\b", sel):
                extra = re.sub(r"\bh2\b", "h1", sel)
            elif ".resources h2.title" in sel:
                extra = sel.replace("h2.title", "h1.title")
            elif "#nav h1" in sel:
                extra = sel.replace("#nav h1", "#nav .rv-logo")
            elif "#downloads-results h1" in sel:
                extra = sel.replace("h1", "h2")
            if extra != sel:
                out.append(extra)
        return ",".join(out) + "{"
    css = re.sub(r"url\('images/(?:light|dark)-(?:left|right)\.png2'\)", "none", css)
    return re.sub(r"([^{}]+)\{", each, css)


def page_path(rel: str) -> str:
    return rel[: -len("index.html")] if rel.endswith("index.html") else rel


def _set_attr(tag: str, name: str, value: str) -> str:
    tag = re.sub(rf"\s{name}=(\"[^\"]*\"|'[^']*')", "", tag)
    return re.sub(r"\s*/?>$", lambda m: f' {name}="{html.escape(value)}"' + (" />" if "/" in m[0] else ">"), tag)


def preview_tags(title: str, desc: str, path: str, base: str) -> str:
    prefix = base or "/"
    image = html.escape(prefix + "assets/img/og-preview.png")
    url = html.escape(prefix + CANONICAL.get(path, path))
    title, desc = html.escape(title), html.escape(desc)
    return "\n".join([
        f'<meta name="description" content="{desc}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{SITE_NAME}">',
        f'<meta property="og:title" content="{title}">',
        f'<meta property="og:description" content="{desc}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{image}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{title}">',
        f'<meta name="twitter:description" content="{desc}">',
        f'<meta name="twitter:image" content="{image}">',
        '<link rel="apple-touch-icon" sizes="180x180" href="/assets/img/apple-touch-icon.png">',
    ])


def _head(path: str, base: str) -> str:
    title, desc = PAGES[path]
    full = title if SITE_NAME in title else f"{title} | {SITE_NAME}"
    e = html.escape
    out = ['<meta charset="UTF-8">', f"<title>{e(full)}</title>", preview_tags(full, desc, path, base),
           '<meta name="viewport" content="width=device-width, initial-scale=1">']
    if path in NOINDEX:
        out.append('<meta name="robots" content="noindex, follow">')
    data = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "inLanguage": "en",
            "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "description": PAGES[""][1]}}
    if path == "":
        out += [f'<meta name="{name}" content="{e(code)}">' for name, code in SITE_VERIFICATION.items() if code]
        data = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "alternateName": "HTC Developer Archive",
                "description": desc, "inLanguage": "en"}
    if base and path != "404.html":
        url = base + CANONICAL.get(path, path)
        out.append(f'<link rel="canonical" href="{e(url)}">')
        data["url"] = url
        if path:
            data["isPartOf"]["url"] = base
        parts = path.strip("/").split("/") if path else []
        trail = ["/".join(parts[:i]) + "/" for i in range(1, len(parts) + 1)]
        crumbs = [p for p in [""] + trail if p in PAGES]
        if len(crumbs) > 1:
            data["breadcrumb"] = {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i, "name": "Home" if not p else PAGES[p][0], "item": base + p}
                for i, p in enumerate(crumbs, 1)]}
        if path == "questions/":
            data["@type"] = "FAQPage"
            data["mainEntity"] = [{"@type": "Question", "name": q, "acceptedAnswer": {
                "@type": "Answer", "text": a.replace('href="/', f'href="{base}')}} for q, a in QUESTIONS]
        if path in DEVICE_DATA:
            data["mainEntity"] = {
                "@type": "Dataset", "name": title, "description": desc, "url": url, "isAccessibleForFree": True, "keywords": DEVICE_DATA[path],
                "creator": {"@type": "Organization", "name": SITE_NAME, "url": base},
                "isPartOf": {"@type": "Dataset", "name": "HTC Kernel Source Code Download Catalog", "url": base + "devcenter/downloads/",
                             "description": PAGES["devcenter/downloads/"][1]}}
        if path == "devcenter/downloads/":
            data["mainEntity"] = {
                "@type": "Dataset", "name": "HTC Kernel Source Code Download Catalog", "url": url, "isAccessibleForFree": True,
                "description": "Catalog of the kernel source code, framework files and ROM updates HTC published on HTCdev, with the device, carrier, "
                               "region, kernel, Android version, size and software version for each release.",
                "keywords": ["HTC", "Android", "kernel source code", "RUU"],
                "creator": {"@type": "Organization", "name": SITE_NAME, "url": base},
                "distribution": {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": base + "assets/data/downloads.json"}}
    out.append('<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>")
    return "\n".join(out)


def enhance_html(t: str, path: str, base: str, root: pathlib.Path, files_url: str = "") -> str:
    if path.startswith("resources/"):
        t = restore_resources(t, path)
    t = t.replace("technology and content.1</p>", "technology and content.</p>")
    t = re.sub(r'<style id="antiClickjack">.*?</style>\s*<script[^>]*>.*?</script>', "", t, count=1, flags=re.S)
    t = re.sub(r'<meta charset="UTF-8"\s*/?>', "", t, flags=re.I)
    t = re.sub(r"<title>.*?</title>", lambda _: _head(path, base), t, count=1, flags=re.S)
    t = t.replace("</head>", '<link rel="stylesheet" href="/assets/css/reborn.css">\n' + DARK_LINK.format("dark.css") + "</head>", 1)
    t = t.replace("</body>", '<script type="text/javascript" src="/assets/js/reborn.js"></script>\n<script type="text/javascript" src="/assets/js/memorial.js"></script>\n</body>', 1)

    t = re.sub(r"(<body[^>]*>)", r'\1\n<a class="rv-skip" href="#main">Skip to main content</a>\n' + LETTER_BANNER, t, count=1)
    t = t.replace('<div id="nav">', '<div id="nav" role="banner">', 1)
    t = t.replace('<div id="main">', '<div id="main" role="main" tabindex="-1">', 1)
    t = t.replace('<div id="footer_container">', '<div id="footer_container" role="contentinfo">', 1)
    t = t.replace('<div id="side_navigation">', '<div id="side_navigation" role="navigation" aria-label="Section">', 1)
    t = t.replace("<h1>Downloads</h1>", "<h2>Downloads</h2>")
    i = t.find('id="main"')
    t = t[:i] + re.sub(r"<h2([^>]*)>(.*?)</h2>", r"<h1\1>\2</h1>", t[i:], count=1, flags=re.S)

    level = 0
    side = re.search(r'id="side_navigation".*?id="side_navigation_border_bottom"', t, re.S)
    side = t[side.start():side.end()] if side else ""

    def heading(m):
        nonlocal level
        if m[0] in side and side.find(m.string[m.start():m.start() + 60]) >= 0:
            return m[0]
        n = int(m[1])
        want = min(n, level + 1) if level else n
        if path in ("", "myapp/"):
            want = min(want, 2)
        level = want
        return m[0] if want == n else f'<h{n} role="heading" aria-level="{want}"{m[2]}>'
    i = t.find('id="main"')
    t = t[:i] + re.sub(r"<h([1-6])\b([^>]*)>", heading, t[i:])

    def link(m):
        p, tail = m[2], m[3]
        if not p.endswith("/") and (root / p.lstrip("/") / "index.html").is_file():
            p += "/"
        return f"{m[1]}{p}{tail}"
    t = re.sub(r'(<a\b[^>]*?\bhref=")(/[^"#?]*)([^"]*")', link, t)
    j, k = t.find('id="side_navigation"'), t.find('id="side_navigation_border_bottom"')
    if 0 < j < k:
        t = t[:j] + t[j:k].replace(f'href="/{path}"', f'href="/{path}" aria-current="page"') + t[k:]
    t = t.replace(' id="license-form"', "")

    t = t.replace('class="resource_slides"', 'class="rv-slides"')
    t = t.replace('href="/contact"', 'href="/community/"')
    t = re.sub(r"<pre\b(?![^>]*tabindex)", '<pre tabindex="0"', t)

    def img(m):
        tag = m[0]
        src = (re.search(r'src="([^"]*)"', tag) or [None, ""])[1].strip()
        if src.endswith("/search/download.png"):
            hrefs = re.findall(r'href="([^"]+)"', t[max(0, m.start() - 600): m.start()])
            return _set_attr(tag, "alt", "Download " + hrefs[-1].rsplit("/", 1)[-1] if hrefs else "Download")
        if src in ALT:
            return _set_attr(tag, "alt", ALT[src])
        return tag if " alt=" in tag else _set_attr(tag, "alt", "")
    t = re.sub(r"<img\b[^>]*>", img, t)

    t = re.sub(r'<select id="supported-devices-menu"([^>]*?)\s+tabindex="1"', r'<select id="supported-devices-menu" aria-label="Supported devices"\1', t)
    for sid, name in (("device", "Device"), ("carrier", "Carrier"), ("region", "Region"), ("android_version", "Android version")):
        t = t.replace(f'id="{sid}" name="{sid}"', f'id="{sid}" name="{sid}" aria-label="{name}"')
    t = t.replace('<label>Filter By</label>', '<label for="device">Filter By</label>')
    t = re.sub(r"<textarea\b(?![^>]*aria-label)", '<textarea aria-label="Device identifier token"', t)
    t = t.replace('<iframe id="api"', '<iframe id="api" title="HTC OpenSense API reference"')
    if path == "devcenter/downloads/":
        t = re.sub(r"(<th\b)(?=[^>]*download_)", r'\1 scope="col"', t)
        t = t.replace("</tr></thead>", '<th scope="col"><span class="rv-sr">Download</span></th>\n    </tr></thead>', 1)
        t = t.replace('<div id="downloads-results">', '<div id="downloads-results">\n<div id="rv-status" class="rv-sr" role="status" aria-live="polite"></div>', 1)

        t = t.replace("<h2>Downloads</h2>", '<h2>Downloads</h2>\n<p class="rv-bydevice"><a href="/devcenter/downloads/devices/">Browse all files by device</a></p>', 1)
        if files_url:
            t = re.sub(r'href="(?:https?:)?//dl4\.htc\.com/', f'href="{files_url.rstrip("/")}/', t)
        else:
            data = root / "assets/data/downloads.json"
            saved = {r["filename"]: r["drive"] for r in json.loads(data.read_text(encoding="utf-8")) if r.get("drive")} if data.exists() else {}

            def cell(m):
                name = re.search(r'href="[^"]*/([^"/]+)"', m[0])
                return (f'<td class="download_link">{drive_links(name[1], saved[name[1]], True)}</td>' if name and name[1] in saved
                        else '<td class="download_link"><a href="/status/#needed">Not saved</a></td>')
            t = re.sub(r"<!--<td class=\"download_link\">.*?-->", "", t, flags=re.S)
            t = re.sub(r'<td class="download_link">.*?</td>', cell, t, flags=re.S)
            t = t.replace('<p class="rv-bydevice">', DOWNLOAD_NOTICE + '\n<p class="rv-bydevice">', 1)
    t = re.sub(r'(<div id="side_navigation_container"[^>]*>)', r'\1<button type="button" class="rv-section" aria-expanded="false">In this section</button>', t, count=1)

    t = t.replace('<ul id="homepage_marquee_nav"', '<ul id="homepage_marquee_nav" aria-label="Featured tools"')
    t = re.sub(r'<li class="(homepage_marquee_\w+)">(.*?)</li>',
               r'<li class="\1"><div class="rv-pick" role="button" tabindex="0" aria-pressed="false">\2</div></li>', t, flags=re.S)
    return secure_html(t, connect=f"{CLOSED_FLAG} {STATUS_FEED}" if path == "status/" else CLOSED_FLAG)


def llms_txt(base: str, entries: list[dict], files_url: str = "") -> str:
    u = base or "/"
    files = len({r["url"] for r in entries})
    devices = len({r["device"] for r in entries if r["device"] not in ("", "N/A")})

    def links(paths):
        return "\n".join(f"- [{PAGES[p][0]}]({u}{p}): {PAGES[p][1]}" for p in paths)
    listed = [p for p in PAGES if p not in NOINDEX]
    pick = lambda pre: [p for p in listed if p.startswith(pre)]
    where = (f"The `url` values point to this archive's copies on {files_url}, with HTC's original paths." if files_url else
             "To download a file, take its `drive` value and open `https://drive.google.com/uc?export=download&id=DRIVE_ID`. "
             "No sign-in is needed. For files over 100 MB, Google first returns a page saying it cannot scan the file for viruses, with a form to confirm the download. Rows without `drive` are files HTC's server no longer had. If Google says a file has had too many downloads, "
             "try again a day later or look for it on Internet Archive. The `url` values are HTC's original addresses, kept as a record. "
             f"SHA-256 checksums are in {u}assets/data/SHA256SUMS.txt.")
    questions = "\n".join(f"- **{q}** " + html.unescape(re.sub(r"<[^>]+>", "", a)) for q, a in QUESTIONS)
    return f"""# {SITE_NAME}

> Unofficial, read-only community archive of htcdev.com, HTC's developer site, which HTC scheduled to close on December 31, 2026. It preserves HTC's bootloader unlock guides, OpenSense SDK documentation, Android resources and the Download Center catalog of kernel source code.

{SITE_NAME} is made by Kash Cotton. It is not affiliated with, endorsed by or operated by HTC Corporation. Original HTC content belongs to HTC or its licensors.

## Key facts

- This site cannot unlock a bootloader. Unlock_code.bin files were signed by HTC's servers with a private key that HTC never released. Only an Unlock_code.bin obtained from HTC for that exact device can be flashed with the archived instructions.
- The token field in the unlock guide only checks the token's format, inside the browser. Nothing is submitted.
- For devices without a saved Unlock_code.bin, the community page lists third-party S-OFF and unlock methods. These depend on model and firmware, and are not HTC tools.
- Unlocking or flashing can erase data, void a warranty or permanently damage a device.
- HTC pages are kept as published. Some instructions, external links and version numbers are out of date.
- There are no accounts, ads, analytics or trackers.

## Common questions

{questions}

## Download catalog

- [Download search]({u}devcenter/downloads/): Filter by device, carrier, region, Android version, type or keyword.
- [Catalog data (JSON)]({u}assets/data/downloads.json): The full catalog as one JSON array, {len(entries):,} rows covering {files:,} unique files and {devices} devices.
- [Files by device]({u}devcenter/downloads/devices/): One plain HTML page per device, with every file HTC listed for it. Addresses follow the device name, for example {u}devcenter/downloads/one-m8/ or {u}devcenter/downloads/desire-hd/. Start here for a question about one phone.

For the full catalog, prefer the JSON (about 2 MB) to the search page, which shows 15 rows at a time using JavaScript. Fields in each row:

- `device`, `carrier`, `region`: may be empty or hold several values separated by commas
- `type`: HTC's release label, such as CRC, MR, RUU or Framework Support Files
- `kernel`, `android_version`: for example `3.10.49` and `v6.0`
- `description`: usually the software version number
- `size_label`: size as HTC displayed it. `size_bytes_est` is an estimate and may be null
- `filename`, `url`: the file name and HTC's address for it
- `drive`: the ID of this archive's copy on Google Drive
- `sha256`: the SHA-256 checksum of the saved file
- `page`: this site's page for the device
- `saved_as`: the real file name, where HTC's catalog had it wrong

{where}

## Bootloader

{links(pick("bootloader/"))}

## OpenSense SDK

{links(pick(OSDK))}

## Android resources

{links(pick("resources/"))}

## About this archive

{links(["questions/", "how-it-works/", "status/", "open-letter/", "community/", "legal/terms/", "legal/privacy/"])}

## Optional

{links(["devcenter/", "about/", "events/", "terms/"])}
"""


def page_dates(root: pathlib.Path, paths: list[str]) -> dict[str, str]:
    record = pathlib.Path(__file__).resolve().parent / "archive/inventory/page_dates.json"
    old = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
    new = {}
    for path in paths:
        f = root / (path + "index.html" if not path or path.endswith("/") else path + ".html")
        t = f.read_text(encoding="utf-8")
        start, end = t.find('id="main"'), t.find('id="footer_container"')
        body = t[start:end] if 0 <= start < end else t[t.find("<body"):]
        text = re.sub(r"\s+", " ", re.sub(r"<script\b.*?</script>|<[^>]+>", " ", body, flags=re.S))
        digest = hashlib.sha256(text.encode()).hexdigest()[:16]
        new[path] = old[path] if old.get(path, [""])[0] == digest else [digest, datetime.date.today().isoformat()]
        f.write_text(re.sub(r'(<script type="application/ld\+json">.*?"inLanguage": "en")', rf'\1, "dateModified": "{new[path][1]}"', t, count=1, flags=re.S), encoding="utf-8")
    record.write_text(json.dumps(new, indent=0) + "\n", encoding="utf-8")
    return {path: day for path, (_, day) in new.items()}


def enhance_site(root: pathlib.Path, base_url: str = "", files_url: str = "") -> None:
    base = base_url.rstrip("/") + "/" if base_url else ""
    for f in root.glob("index__q_*.html"):
        f.unlink()

    for f in (root / "assets/css").rglob("*.css"):
        f.write_text(patch_css(f.read_text(encoding="utf-8", errors="replace")), encoding="utf-8")
    for f in THEME.iterdir():
        if f.is_file() and f.name != ".DS_Store":
            shutil.copyfile(f, root / THEME_FOLDERS.get(f.suffix, "") / (".htaccess" if f.name == "htaccess" else f.name))
    api_pages = enhance_api(root, base)

    for f in root.rglob("*.html"):
        rel = f.relative_to(root).as_posix()
        if rel.startswith("api/"):
            continue
        path = page_path(rel)
        if path not in PAGES:
            print(f"[enhance] WARNING: no title or description for /{path}; add it to PAGES")
            continue
        f.write_text(enhance_html(f.read_text(encoding="utf-8"), path, base, root, files_url), encoding="utf-8")

    for old, new in REDIRECTS.items():
        dest = root / old / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(
            f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n<title>Page moved | {SITE_NAME}</title>\n'
            f'{preview_tags("Page moved | " + SITE_NAME, PAGES[new][1], new, base)}\n'
            f'<meta name="robots" content="noindex, follow">\n<meta http-equiv="refresh" content="0;url=/{new}">\n</head>\n'
            f'<body>\n<p>This page has moved to <a href="/{new}">{html.escape(PAGES[new][0])}</a>.</p>\n</body>\n</html>\n',
            encoding="utf-8")

    data = root / "assets/data/downloads.json"
    entries = json.loads(data.read_text(encoding="utf-8")) if data.exists() else []
    (root / "llms.txt").write_text(llms_txt(base, entries, files_url), encoding="utf-8")

    robots = "User-agent: *\nAllow: /\n"
    if base:
        robots += f"\nSitemap: {base}sitemap.xml\n"
        dates = page_dates(root, [p for p in PAGES if p not in NOINDEX] + api_pages)
        urls = "\n".join(f"  <url><loc>{html.escape(base + p)}</loc><lastmod>{day}</lastmod></url>" for p, day in dates.items())
        (root / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + urls + "\n</urlset>\n", encoding="utf-8")
    else:
        print("[enhance] No --base-url given: skipped sitemap.xml and canonical links")
    (root / "robots.txt").write_text(robots, encoding="utf-8")
