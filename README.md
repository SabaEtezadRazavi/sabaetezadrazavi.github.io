# Saba's GitHub Pages website

A custom, dependency-free static website. This is a proposed replacement for sabaetezadrazavi.github.io; it has not been deployed.

## Preview and choose a design

Open the accompanying `saba-website-preview.html` in a web browser. Click Observatory, Field Notes or Gallery in the top preview bar to see the same website in three different design directions. Navigation and the publication search work offline. For deployment, set the `theme` value in `settings.json` to `observatory`, `editorial`, or `gallery`. The preview-only style switch is not shown on the published site. Field Notes is the chosen default. Your observatory photograph is in `assets/observatory-portrait.jpg`, displayed inside the original arched, double-lined Field Notes frame; CSS crops the sky and edges slightly, while keeping the original photo file intact.

## Edit the content

The four content pages are Home, Publications, Research and Blog, plus a CV page with the existing academic timeline, research experience, theses, talks and conferences.

### Research

Each category page shows its automatically matched INSPIRE publications first, followed by clickable individual project pages. The category labels and summaries are in `content/research.json`; its three optional Markdown introductions are in `content/research/`.

Edit one Markdown file per project in GitHub's online editor:

**Quantum Fields, Gravity & Cosmology**
- `content/projects/cosmological-correlators.md`
- `content/projects/higher-form-symmetries.md`
- `content/projects/clocks-and-observers.md`

**Large-Scale Structure & Observational Cosmology**
- `content/projects/large-scale-structure-and-machine-learning.md`
- `content/projects/tau-and-igm-temperature-fluctuations.md`
- `content/projects/measuring-h0-with-gravitational-waves.md`

**Quantum Information & Gravity**
- `content/projects/non-locality-in-gravity-mediated-entanglement.md`
- `content/projects/algebraic-locc.md`

The five newer project files have commented starter instructions. The three observational project files contain the migrated research descriptions, with a few minor grammatical corrections and a link to the now-published IGM paper.

You can add headings, paragraphs and figures to any of these files:

    ## My project

    This is a short description of the project.

    ![Caption](/assets/research/my-image.jpg)

    [Related resource](https://example.com)

Upload images to `assets/research/`. To set a project's primary image (displayed both on its card and project page), update its `image` and `image_alt` in `content/research-projects.json`. That same file controls the project title, category, and optional resource links. The existing neural-network diagram and GW posterior plot have been bundled in the source and embedded in the standalone preview.

The old IGM illustration was referenced by `img/IGM.png` on the previous site, but its bytes could not be retrieved. At deployment, if that file exists in the original GitHub repository, the build copies it into the new output automatically. Keep it in the repository, or upload the original figure to `assets/research/IGM.png`. Until then the page attempts the original image URL and displays a clear fallback if it fails.

### Publication tags

The Publications page automatically tags each paper using characteristic title phrases and INSPIRE/arXiv subject classifications. Each research category also displays that automatically filtered list before its project cards. The tags match your three research areas and are filterable together with the search box. A paper that cannot be confidently assigned is labeled Unclassified rather than dropped. The tags are regenerated at every build, including the daily INSPIRE sync. No external AI service or API key is used. The rule-based categorization is approximate.

If a paper needs a different category or multiple tags, edit `content/publication-tag-overrides.json` and add an entry keyed by its INSPIRE record ID. For instance, `{"3248009":["quantum-fields-gravity-cosmology","quantum-information-gravity"]}` would assign two tags to that record. The three recognized values are `quantum-fields-gravity-cosmology`, `observational-cosmology`, and `quantum-information-gravity`. The overrides file starts empty, because all four current papers are correctly classified by the rules.

### Blog and CV

- Home: `content/home.md`.
- Blog introduction: `content/blog.md`. Add or update `goodreads`, `instagram`, and `substack` in `settings.json`. Instagram and Substack are intentionally blank: they display their names without clickable links until you add the URLs.
- Blog articles and thesis entries: `content/writings.json`. Theses appear on the CV; non-physics articles and articles in Farsi appear on the Blog.
- CV: education in `content/background.md`, research positions in `content/experience.json`, and talks in `content/talks.json`. To add a PDF CV, put a PDF in `assets/` and set `cv_pdf` in `settings.json` to the URL path (e.g. `/assets/cv.pdf`); the download link will then appear. No PDF is required.
- For JSON content lists, keep double quotes, commas between objects, and links as arrays of `["Label","https://..."]`.
- Portrait: put a photo in `assets/` and set `portrait` in `settings.json` to its file path (e.g. `assets/portrait.jpg`).
- Publications: do not edit the generated data list; the provided snapshot reflects the four INSPIRE records seen on 2026-12-28. The workflow refreshes it automatically.

## Deploy to your existing URL

1. In your existing GitHub repository, make a backup branch or clone before changing anything. For review, add the new files in a separate branch (do not overwrite your live branch yet). Preserve any assets or old pages you may want later.
2. Unzip this archive and put its contents at the repository root, including the hidden `.github/workflows/pages.yml` directory. Check for old workflows with conflicting deployment steps; retain them in the backup but disable/delete conflicting deploy workflows in the new branch. The builder only publishes `_site`, not the old theme files.
3. In GitHub repository Settings → Pages → Build and deployment → Source, choose **GitHub Actions**. This setting will change the publication source, so do it when ready to deploy the redesign.
4. Merge the reviewed redesign into the repository's default branch (`main` or `master`), then check Actions → Publish website and sync INSPIRE. You can also Run workflow manually. The site stays at the same URL.
5. The workflow runs each morning UTC, fetches every result for the verified INSPIRE author identifier `Saba.Etezad.Razavi.1`, then rebuilds and republishes. A failed or empty API response aborts the build, leaving the prior deployed website intact. Scheduled GitHub Actions can be delayed, or disabled for an inactive public repository; check the Actions tab if updates stop.

The initial data snapshot is for local previews. At deployment time the workflow fetches a fresh snapshot; it does not commit generated data to the repository. No external backend, package dependencies, tokens, or storage service are needed.

## Local build

Requires Python 3.9+ and no third-party packages.

    python scripts/build.py
    python -m http.server 8000 --directory _site

Visit http://localhost:8000. To fetch a fresh INSPIRE publication snapshot before building, run `python scripts/sync_inspire.py` (requires internet access). The build also generates an offline preview file at `preview.html`.

## Migration notes

The website has five navigation items: Home, Publications, Research, Blog, and CV. The previous Outside Physics, Projects, and Talks & Writings pages have been removed from the navigation, and their former routes redirect to relevant pages. The supplied older outside-physics text is preserved in `archive/outside-physics.md` (not published); a short version of its personal interests appears on Home.

The eight talks, two theses, education entries, and original research experience have been moved to the CV. Two non-physics articles and three articles in Farsi appear on the Blog. Two original links pointed back to their own page and were omitted (bachelor's thesis, 2022 JWST article). Existing external link availability has not been verified. The three matching observational project descriptions from the former Research page were migrated into their individual project pages. No new descriptions were fabricated for the five projects without existing text. Papers are visibly tagged on the Publications page; research category pages show the matching records without duplicating the underlying data. Each category links to the individual project pages for your writing.

The category cards have temporary original CSS marks for field modes, cosmic structure, and entanglement. They are also reused on project cards that do not yet have figures. To replace a category mark with your own artwork, upload the file to `assets/research/` and set that category’s `image` field in `content/research.json`. To replace a project card mark with your artwork, set the project’s `image` and `image_alt` in `content/research-projects.json`. The original IGM figure is present in the existing GitHub repository, so the deployment build will copy it automatically. The offline preview may still show the remote-image fallback. No fabricated publication or talk details have been added.
