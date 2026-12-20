# PyCard — tiny Python IDE for NucleoOS Cardputer

A beginner-friendly Python IDE and teaching tool for the M5Stack Cardputer (ESP32-S3) running **NucleoOS**.

## What it is

PyCard is a NucleoOS **web runtime** app. It is served from the Cardputer's microSD card and opened in any browser on your LAN (Android phone, tablet, PC). Python runs **in the browser** via Pyodide (WASM), so:

- ✅ No reflash needed — install like any NucleoOS app
- ✅ Zero RAM cost on the ESP32-S3 (512 KB, no PSRAM)
- ✅ Works from Android, iOS, Windows, Mac, Linux
- ✅ Real Python (Pyodide), not a toy subset
- ✅ Offline-capable once Pyodide is cached (or vendored)

## Files

```
pycard/
  manifest.json          # NucleoOS app manifest ("runtime": "web", "icon": "icon.svg")
  manifest.sig           # Ed25519 signature (app-level, per docs/app-manifest.md)
  device-icon.txt        # 32x32 launcher pixel art for the Cardputer launcher
  www/
    index.html           # editor + output UI
    app.js               # Pyodide loader, run loop, screen preview
    style.css            # beginner-friendly mobile-first styling
    icon.svg             # app icon (square viewBox, plain drawing, <= 16 KB)
    i18n.en.json         # English catalog
    i18n.it.json         # Italiano
    i18n.es.json         # Español
    i18n.fr.json         # Français
    i18n.de.json         # Deutsch
  micropython/           # optional on-device Python (separate MicroPython firmware)
  store/                 # store-channel layout (for submission to the maintainer)
    apps/web/pycard/
      manifest.json      # store metadata manifest (5 languages, etc.)
      files/             # exactly what lands on /sd/apps/pycard/ on the device
        manifest.json
        manifest.sig
        www/...
        device-icon.txt
        package.sig      # ECDSA P-256 signature (store-level, per docs/format.md)
  tools/
    sign_app.py          # Ed25519 manifest.sig signer/verifier
    sign_store.py        # ECDSA P-256 package.sig signer/verifier
    gen_device_icon.py   # generates device-icon.txt
  README.md
  install.md             # deploy instructions
```

## How it works

NucleoOS runs apps without reflashing. Each app is a folder on the SD card with a `manifest.json`. PyCard declares:

- `"runtime": "web"` — the UI runs in the browser
- `"web_route": "/apps/pycard/"` — mounted at that URL
- `"platforms": ["esp32s3"]` — Cardputer only
- `"icon": "icon.svg"` — its own drawn app icon

The browser downloads Pyodide from a CDN on first run, then executes your Python locally. Output is captured and shown in the console. There is also a live "Your Cardputer screen" preview that polls `/api/screen` when you open the page from the Cardputer's own IP.

## Icons & i18n (store rules)

Per NucleoOS store rules (`docs/rules.md`):

- **App icon:** `www/icon.svg` — square `viewBox="0 0 100 100"`, plain SVG drawing (no scripts, no external links), ≤16 KB, unique per app.
- **Launcher icon:** `device-icon.txt` — 32 lines of 32 `#`/`.` characters, hand-drawn pixel art, not blank, not a solid block, unique per app. (141 lit pixels here.)
- **Five languages:** `www/i18n.<lang>.json` for `it en es fr de`, same keys in each.

## Signing

There are two signatures, both generated here with developer keys and both verified:

| Signature | Algorithm | File | What it signs |
|---|---|---|---|
| App-level | Ed25519 | `manifest.sig` | `manifest.json` + SHA-256 of every content file |
| Store-level | ECDSA P-256 | `package.sig` | package header + `sha256 size path` per file |

Generate them:

```bash
# App-level Ed25519 (creates ~/.nucleo/app-signing-key.pem if missing)
python3 tools/sign_app.py sign --app .
python3 tools/sign_app.py verify --app .

# Store-level ECDSA P-256 (creates ~/.nucleo/cardputer-store-signing-key.pem if missing)
python3 tools/sign_store.py sign --package store/apps/web/pycard/files
python3 tools/sign_store.py verify --package store/apps/web/pycard/files
```

### Real store publishing

The actual NucleoOS Cardputer store (`indecenti/nucleoos-cardputer-store`) is signed with the **maintainer's offline ECDSA P-256 key** — the device installs nothing whose signature it cannot verify against compiled-in public keys. You cannot produce a valid store signature yourself.

To get PyCard into the real store:
1. Fork `indecenti/nucleoos-cardputer-store`
2. Add `apps/web/pycard/manifest.json` (store metadata) and `apps/web/pycard/files/` (the payload)
3. Submit a PR; the maintainer builds, signs with their offline key, verifies, and publishes to GitHub Pages
4. Users install via Settings → System update → App store → Store tab → Install

Until then, sideload: copy `pycard/` (the app bundle root) to `/sd/apps/pycard/` on the Cardputer's FAT32 microSD. Unsigned apps may require **Settings → Security → Allow unsigned store apps (developer)**.

## Install on the Cardputer

See `install.md`.

## On-device Python (MicroPython)

NucleoOS Cardputer does not include MicroPython as a built-in runtime. If you want Python running **directly on the ESP32-S3** (touching the screen, keyboard, battery), see `micropython/`.

## License

Your app, your choice. NucleoOS itself is PolyForm Noncommercial 1.0.0.
