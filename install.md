# Installing PyCard on NucleoOS Cardputer

Prerequisites:
- M5Stack Cardputer (original or ADV) with **NucleoOS** flashed
- A **FAT32** microSD card with the NucleoOS SD payload extracted to its root (`/apps`, `/www`, `/system`, `/data`)
- A browser on the same Wi-Fi (or on the Cardputer's hotspot)

## 1. Get the NucleoOS address

Power on the Cardputer. The screen shows an IP address (e.g. `http://192.168.1.42`) or `http://192.168.4.1/` if it created its own hotspot. Pair your browser once (PIN shown on the Cardputer, press TAB → Web client).

## 2. Install the app on the SD card

The app bundle must live on the Cardputer's microSD card at `/sd/apps/pycard/`:

1. Eject the microSD from the Cardputer and put it in a card reader.
2. Copy the whole `pycard/` folder (the app bundle root, i.e. everything except the `store/` and `tools/` directories) into `/apps/` on the card, so you get:
   ```
   /sd/apps/pycard/manifest.json
   /sd/apps/pycard/manifest.sig
   /sd/apps/pycard/device-icon.txt
   /sd/apps/pycard/www/index.html
   /sd/apps/pycard/www/app.js
   /sd/apps/pycard/www/style.css
   /sd/apps/pycard/www/icon.svg
   /sd/apps/pycard/www/i18n.en.json
   /sd/apps/pycard/www/i18n.it.json
   /sd/apps/pycard/www/i18n.es.json
   /sd/apps/pycard/www/i18n.fr.json
   /sd/apps/pycard/www/i18n.de.json
   ```
3. Safely eject and reinsert the card into the Cardputer.

> The `store/apps/web/pycard/files/` folder is a copy of the same bundle in store-channel layout; you only need one of them on the card.

## 3. Open PyCard

- On the Cardputer: open **ANIMA** and say "open pycard", or find PyCard in the launcher/store.
- From a browser: go to `http://<cardputer-ip>/apps/pycard/`.
- **From Android:** connect your phone to the same Wi-Fi (or the Cardputer's `NucleoOS-xxxx` hotspot), open Chrome, and go to the same address. PyCard runs in your phone's browser.

The first time you click **Run**, the browser downloads Pyodide (~ a few MB) and caches it. After that it works offline.

## Offline / air-gapped use

If the Cardputer has no internet, vendor Pyodide:
1. Download `pyodide.mjs` and the `full/` folder for your Pyodide version from jsdelivr.
2. Put them under `pycard/www/vendor/pyodide/`.
3. In `app.js`, change `indexURL` to `./vendor/pyodide/` and import from `./vendor/pyodide/pyodide.mjs`.

## Notes

- `manifest.sig` is an Ed25519 signature generated with a local developer key. The NucleoOS firmware verifies app signatures before loading; if your firmware requires a store-signed app, enable **Settings → Security → Allow unsigned store apps (developer)** or submit to the real store (see README).
- This is a **web app**: Python runs in the browser, not on the ESP32. It cannot read the Cardputer's battery or buttons directly. For on-device hardware Python, flash MicroPython separately (see `micropython/`).
