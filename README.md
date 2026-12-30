# HTCdev Reborn

An unofficial community archive of [htcdev.com](https://www.htcdev.com/), HTC's developer site, which HTC plans to close on December 31, 2026.

**Visit the site: [htcdev-reborn.pages.dev](https://htcdev-reborn.pages.dev/)**

It keeps HTC's bootloader unlock guides, OpenSense SDK documentation, API reference, developer resources and a searchable catalog of every file in the Download Center: 3,974 entries covering 1,702 files.

## Save your unlock file now

This archive cannot unlock a bootloader. Only HTC's server can create the `Unlock_code.bin` file for a phone. If you own an HTC phone, get its file from [HTCdev](https://www.htcdev.com/bootloader/) before December 31, 2026, and keep a copy.

We have asked HTC to release an offline unlock service. Read the [open letter](https://htcdev-reborn.pages.dev/open-letter/) and see [how you can help](https://htcdev-reborn.pages.dev/open-letter/#help).

## Status of the downloads

Download buttons open HTC's own site for now. We are actively archiving every file in the catalog, but that work is not finished. If you need a file, save it from HTC now.

## What is in this repository

This is the code that builds the site. It needs Python 3 and nothing else.

| Path | What it is |
|---|---|
| `hv_mirror.py` | Copies the public pages of htcdev.com |
| `hv_inventory.py` | Builds the download catalog |
| `hv_deep_discover.py` | Looks for pages and files HTC no longer links to |
| `hv_revival.py` | Builds the site |
| `hv_enhance.py` | Adds titles, accessibility fixes, search engine data and security policies during the build |
| `hv_serve.py` | Previews the built site at `http://127.0.0.1:8765/` |
| `publish.sh` | Rebuilds the site and publishes it |
| `theme/` | Everything Reborn adds to HTC's design: phone layout, dark mode, menus and search |
| `status/` | Live upload progress: `report.py` runs on the computer doing the uploads, `worker.js` is the Cloudflare Worker that passes its reports to the status page |
| `archive/inventory/` | The download catalog as JSON and CSV |

The raw copy of HTC's pages is not here. The finished site is in [HTCdev-Reborn.github.io](https://github.com/HTCdev-Reborn/HTCdev-Reborn.github.io).

## Build it yourself

```bash
python3 hv_mirror.py --resume
python3 hv_revival.py --base-url https://your-domain.example
python3 hv_serve.py
```

`hv_mirror.py` only works while htcdev.com is online. A few pages on the published site were recovered from the Wayback Machine, so your own copy will not include them.

Maintainers publish with `./publish.sh "What changed"`. It pushes the built site to its own repository, and each push there updates GitHub Pages and Cloudflare Pages.

Once the download files are hosted, add `--files-url https://files.your-domain.example` and keep HTC's folder names (`/RomCode/...`) there.

## Support the archive

Everything here is free. If you want to help with the time and storage it takes, you can support Kash Cotton, who runs the project:

- [GitHub Sponsors](https://github.com/sponsors/kashcotton)
- [Ko-fi](https://ko-fi.com/kashcotton)

## Disclaimer

HTCdev Reborn is independent and non-commercial. It is not affiliated with, endorsed by or sponsored by HTC Corporation. HTC, HTCdev and OpenSense are trademarks of HTC Corporation. Original pages, images and files belong to HTC or their licensors. Kernel sources remain under their own licenses, including the GNU General Public License.

Made by [Kash Cotton](https://kashcotton.com).
