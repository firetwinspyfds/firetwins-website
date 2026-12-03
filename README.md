# FireTwins website (static, no framework)

- `site/` is the finished website: plain HTML, CSS and a little JavaScript. Open `site/index.html` in a browser, or preview with
  `python -m http.server 8000 --directory webpage/site` and visit http://localhost:8000.
- `tools/build_site.py` writes every `.html` page, `css/style.css`, `js/main.js`, the logo, `sitemap.xml` and `robots.txt`.
  Edit page text, domain, contact email and repository address there, then run `python webpage/tools/build_site.py`.
- Site layout, one folder per home-page point:
  - `site/simulation/` : consulting page (`index.html`), `gallery.html`, `media/` (animations, WebM and MP4 with a JPG poster, made from our own FDS runs with ffmpeg).
  - `site/validation/` : validation overview (`index.html`), the case pages, `img/` (plots), `files/` (comparison material copied from the project's `validation/` folder).
  - `site/software/` : software and download page (`index.html`), `img/` (editor screenshot).
  - `site/assets/img/` holds only the shared logo and favicon; `about.html`, `contact.html`, `legal.html`, `privacy.html`, `404.html` stay in the root.
- `website_dev_plan/` holds the planning documents.

Not decided yet: hosting. Owner to do before launch: add a short factual biography on `about.html` (marked in the source),
confirm the repository address, run the FireTwins name-clearance check, review the Aalto Woods results comparison.
