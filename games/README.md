# Board games history

This folder keeps every day's board games page and a catalog of all games.

- `YYYY-MM-DD.html`: that day's board games page, frozen. Its links point up one folder (`../index.html` and so on).
- `catalog.json`: one entry per day with the date, the page path, and each game's name, type and mechanics (taken from the "Mechanics" list on that day's page; an empty list means the page named none).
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
4. Prints `REPEAT:` for any game that already appeared on an earlier day, and `NO MECHANICS ON PAGE:` for any game whose page lists no mechanics.

Commit `boardgames.html` and the whole `games/` folder together. It uses only the Python standard library.
