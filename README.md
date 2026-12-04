# Neptun Slop

Unofficial browser extension that makes BME Neptun (`neptun.bme.hu/hallgatoi`) dark and thoroughly vibecoded with [Slopstrap](https://slopstrap.mikelacher.com). Not affiliated with BME or the makers of Neptun. It runs only on Neptun's student pages, collects nothing and loads no code from the network.

## Install

**Firefox:** install from [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/neptun-slop/). Updates are automatic.

**Chrome, Edge, Brave:**

1. Download `neptun-slop-chrome.zip` from the [latest release](../../releases/latest) and unzip it.
2. Open `chrome://extensions` and turn on Developer mode.
3. Click Load unpacked and pick the unzipped folder.

Chrome does not update it automatically: for a new version, unzip it over the same folder and click the reload icon on the extension.

## Develop

```sh
npm ci
npm run build
```

Load `dist/chrome` as an unpacked extension, or `dist/firefox/manifest.json` from `about:debugging#/runtime/this-firefox`.

`check.py` crawls every Neptun menu page with the build and flags light surfaces, low-contrast text (also on hover) and nested double corners. Start Chrome with `--remote-debugging-port=9222`, log in to Neptun there, leave the tab alone, then run `uv run check.py`.

## Release

```sh
npm version patch && git push --follow-tags
```

`npm version` bumps `package.json`, commits and creates the annotated tag that triggers the workflow.

The release workflow builds both zips, attaches them to a GitHub release and submits the Firefox build to Firefox Add-ons (repository secrets `AMO_API_KEY` and `AMO_API_SECRET`).
