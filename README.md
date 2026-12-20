# arXiv Daily

Today's arXiv listing as a page made for a phone. It rebuilds every weekday on GitHub and runs from your home screen like an app.

- Reads arXiv's daily RSS listing, so you get the same new papers and cross-lists as the "new" page on arXiv. On a day with no announcement (holidays), it shows the most recent submissions from the arXiv API instead.
- LaTeX in titles and abstracts is typeset on the phone by KaTeX. It reflows, stays sharp when you zoom and follows dark mode.
- **Titles only** button: tap a title to open its abstract. The setting is remembered.
- **Filter** box: searches titles, authors and abstracts.
- **Archive**: keeps the last 30 listings.
- After you've opened it once, the latest listing is available offline.

## Setup (about 5 minutes, free)

1. **Create a repository** on GitHub, e.g. `arxiv-daily`. Make it **Public**: GitHub Pages is free for public repositories. Private repositories need a paid plan.
2. **Upload this folder's contents** to it: `build.py`, `requirements.txt`, `README.md`, `docs/` and `.github/`.
   `.github` is a hidden folder. If the web uploader skips it, create `.github/workflows/daily.yml` with "Add file → Create new file" and paste the contents in.
3. **Turn on Pages**: Settings → Pages → *Build and deployment* → Source: **Deploy from a branch** → Branch: `main`, folder: **/docs** → Save.
4. **Allow the workflow to push**: Settings → Actions → General → *Workflow permissions* → **Read and write permissions** → Save.
5. **Run it once now**: Actions tab → *Build arXiv Daily* → **Run workflow**. When it goes green, wait a minute for Pages to update.
6. **Open it on your phone** at `https://<your-username>.github.io/arxiv-daily/`, then add it to your home screen:
   - **iPhone (Safari):** Share → *Add to Home Screen*
   - **Android (Chrome):** ⋮ menu → *Add to Home screen* / *Install app*

After that, it rebuilds itself Monday to Friday around 03:15 Amsterdam time, after arXiv's evening announcement in the US. Open the app in the morning and it's there.

## Changing what you get

Edit the CONFIG block at the top of `build.py`:

| Setting | Default | Meaning |
|---|---|---|
| `CATEGORIES` | `astro-ph.GA` | Comma-separated, e.g. `astro-ph.GA,astro-ph.CO`. Papers listed in several categories appear only once. |
| `INCLUDE` | `new,cross` | Add `replace,replace-cross` to also see revised papers. |
| `FALLBACK_N` | `30` | How many recent papers to show on days without an announcement. |
| `MAX_AUTHORS` | `5` | Authors shown before "+N more". |
| `KEEP_DAYS` | `30` | How many listings the archive keeps. |

## Running it on your computer

```bash
pip install -r requirements.txt
python build.py
python -m http.server -d docs 8000      # then open http://localhost:8000
```

## Notes

- GitHub can start scheduled runs late, sometimes by an hour or more at busy times.
- GitHub pauses scheduled workflows in public repositories with no activity for 60 days. The daily commits should count as activity. If the build ever stops, re-enable it in the Actions tab.
- To change the icon, replace the PNGs in `docs/icons/`.
- Data comes from arXiv; this project isn't affiliated with arXiv.
