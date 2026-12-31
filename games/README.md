# Board games history

This folder keeps every day's board games page and a catalog of all games.

- `YYYY-MM-DD.html`: that day's board games page, frozen. Its links point up one folder (`../index.html` and so on).
- `catalog.json`: one entry per day with the date, the page path, and each game's name, type and mechanics (taken from each game's `<ul class="mechanics">` on that day's page, or from the bold labels in its "Mechanics" list on older pages; an empty list means the page named none).
- `catalog.html`: the catalog page, days newest first, plus a "By mechanic" list.
- `archive.py`: does all of the upkeep below.

## Each daily publish

After the day's `boardgames.html` is in the repository root, run from the root:

```
python3 games/archive.py
```

That script:

1. Reads the edition date from `boardgames.html` and copies the page to `games/YYYY-MM-DD.html`, adjusting its links for the folder.
2. Sets the "Previous day", "Next day" and "Catalog" row on `boardgames.html` (no next day there, since it is the newest) and on every dated page, so the prior day's "Next day" now points to today. A missing day shows as plain grey text, not a broken link.
3. Adds the day to `catalog.json` (replacing that date if it is run twice) and rebuilds `catalog.html`.
4. Makes sure every page has its icons from `icons/`: the tab icon (SVG), the iPhone Home Screen icon (`-180.png`), the Android manifest (`.webmanifest`, with `-192.png` and `-512.png`) and the theme colour. Each page uses one set: `sun` on `index.html`, `pin` on `local.html`, `calendar` on `events.html`, `die` on `boardgames.html` and on every dated `games/YYYY-MM-DD.html` page, and `catalog` on `catalog.html`. So new dated games pages and the catalog keep the die and catalog icons, and a freshly copied `index.html`, `local.html`, `events.html` or `boardgames.html` gets its icons back even if the copy had none. The PNGs and manifests are made by `icons/make_icons.py` (needs Pillow), which only needs running again if the icons change.
5. Prints `REPEAT:` for any game that already appeared on an earlier day, and `NO MECHANICS ON PAGE:` for any game whose page lists no mechanics.

Commit `index.html`, `local.html`, `events.html`, `boardgames.html` and the whole `games/` folder together. It uses only the Python standard library.
