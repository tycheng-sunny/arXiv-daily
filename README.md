# arXiv Daily

Building on the original `pdf-output` branch, which generates a daily arXiv reading list as a PDF using a Python script, this version displays everyday's astro-ph arXiv listings on a webpage for mobile devices. The page is automatically rebuilt every day through GitHub Actions and can be added to your phone's home screen for an app-like reading experience.

## Key Features
- **Daily arXiv updates**: Reads arXiv's daily RSS feed, collecting new papers and cross-lists for easy reading. By default, it displays `astro-ph (galaxies; GA)` papers, but the category can be customised in the script.
- **Holiday fallback**: On a day with no announcement (holidays), it shows the most recent submissions from the arXiv API instead.
- **Mobile-friendly LaTeX rendering**: Mathematical expressions in titles and abstracts are typeset directly on the phone using KaTeX. The layout adapts to screen size, remains sharp when zoomed, and supports dark mode.
- **Titles only mode**: this feature allows user to collapse abstracts and expand them by tapping individual titles. Your preference is saved between visits.
- **Search and filter**: searches can be made by titles, authors and abstracts.
- **Archive**: Retains the last 30 daily listings by default. The retention period can be customised by changing `KEEP_DAYS` in the `CONFIG` section of `build.py`.
- **Offline access**: Once the page has been opened at least once, the latest listing remains available offline.

## Usage

### Quick use
User can access the page directly at [astro-ph daily](https://tycheng-sunny.github.io/astroph-daily/). For convenient access, one can simply add it to your mobile device's home screen:
   - **iPhone (Safari):** Share → *Add to Home Screen*
   - **Android (Chrome):** ⋮ menu → *Add to Home screen* / *Install app*

### Setup under your own GitHub account (about 5 minutes, free)

1. **Create a repository** on GitHub. Make it **Public**: GitHub Pages is free for public repositories. Private repositories need a paid plan.
2. **Upload this folder's contents** to the newly created repository: `build.py`, `requirements.txt`, `README.md`, `docs/` and `.github/`.
   `.github` is a hidden folder. If the web uploader skips it, create `.github/workflows/daily.yml` with "Add file → Create new file" and paste the contents in.
3. **Turn on Pages**: Settings → Pages → *Build and deployment* → Source: **Deploy from a branch** → Branch: `main`, folder: **/docs** → Save.
4. **Allow the workflow to push**: Settings → Actions → General → *Workflow permissions* → **Read and write permissions** → Save.
5. **Run it once now**: Actions tab → *Build arXiv Daily* → **Run workflow**. When it goes green, wait a minute for Pages to update.
6. **Open it on your phone** at `https://<your-username>.github.io/<your-repository-name>`, then add it to your home screen:
   - **iPhone (Safari):** Share → *Add to Home Screen*
   - **Android (Chrome):** ⋮ menu → *Add to Home screen* / *Install app*

After that, it should rebuild itself Monday to Friday upon the update time of arXiv in the US.

### Customisation

Edit the CONFIG block at the top of `build.py`:

| Setting | Default | Meaning |
|---|---|---|
| `CATEGORIES` | `astro-ph.GA` | Comma-separated, e.g. `astro-ph.GA,astro-ph.CO`. Papers listed in several categories appear only once. |
| `INCLUDE` | `new,cross` | Add `replace,replace-cross` to also see revised papers. |
| `FALLBACK_N` | `30` | How many recent papers to show on days without an announcement. |
| `MAX_AUTHORS` | `5` | Authors shown before "+N more". |
| `KEEP_DAYS` | `30` | How many listings the archive keeps. |

### Running it on your computer

```bash
pip install -r requirements.txt
python build.py
python -m http.server -d docs 8000      # then open http://localhost:8000
```

One can also use the `pdf-output` branch to generate PDF file for arXiv daily. 

### Notes 

- GitHub can start scheduled runs late, sometimes by an hour or more at busy times.
- GitHub pauses scheduled workflows in public repositories with no activity for 60 days. The daily commits should count as activity. If the build ever stops, re-enable it in the Actions tab.
- To change the icon displayed on mobile home screen, replace the PNGs in `docs/icons/`.

# Disclaimer
- Data comes from arXiv; this project is not affiliated with arXiv.
- This code uses Claude AI to modify the original `pdf-output` branch, adding functionality that allows users to read the latest updates on mobile devices.
