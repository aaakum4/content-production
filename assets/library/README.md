# Media library

Photos and films that may be used in monetised videos. `catalogue.csv` lists every item with its
licence, creator and links; `sheets/` shows a numbered preview of each topic.

- **Use one:** copy its row into `projects/<name>/credits.csv` with a file name, then push. GitHub
  downloads it into the project's `media/` folder.
- **Find more:** add lines to `topics.csv` and push. New finds appear in `found/`. Look at the sheet, then
  keep the good ones with `python3 tools/media/keep.py <topic> 1-3 7`.
- **Sources:** `commons`, `commons-film`, `openverse`, `nasa`, `old-films` (Prelinger archive).

Kept licences: public domain, CC0 and CC BY. CC BY needs the creator named in the video description.
Share-alike, non-commercial and no-derivatives are left out of this library.

**Exception, agreed 31 December 2026:** powertrain episodes 3 to 6 may also use Pexels and non-commercial files,
because the channel earns nothing. Add these by hand and label them in `credits.csv`; replace the non-commercial
ones if the channel ever earns money.

A licence covers the photo, not what is in it. Do not use a logo or a recognisable person in a way that
suggests they support the channel. Open the source page and check the licence before relying on a photo.
