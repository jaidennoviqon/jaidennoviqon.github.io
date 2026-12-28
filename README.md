# My essays

## Post an essay

1. Put a file in `posts/`. Its name becomes the web address: `residue.md` becomes `residue.html`.
2. Start it like this, then write:

   ```
   ---
   title: Residue
   subtitle: optional
   date: 2026-12-27
   ---
   ```

3. `git add . && git commit -m "Add residue" && git push`. It is online about a minute later.

You can also do this without a terminal: on GitHub, open `posts/`, then **Add file**.

`draft: true` keeps a post off the site. The file is still readable in the repository if the repository is public.

## Look at it first (optional)

    python -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python build.py --serve

## Put it online the first time

1. On GitHub, make an empty public repository called `YOUR-USERNAME.github.io`.
2. In that repository: **Settings > Pages > Source > GitHub Actions**.
3. In this folder:

       git init -b main
       git add .
       git commit -m "Start the site"
       git remote add origin https://github.com/YOUR-USERNAME/YOUR-USERNAME.github.io.git
       git push -u origin main

4. The site is at `https://YOUR-USERNAME.github.io`. If it isn't, the **Actions** tab says why.

## What each file does

| File | What it is |
| --- | --- |
| `posts/` | your essays, and their pictures in `posts/images/` |
| `about.md` | the About text on the home page. Edit it like an essay; a blank line starts a new paragraph |
| `site.toml` | your name, the line under it, which design, your accounts, your email, and the address used in citations |
| `static/almanac.css`, `static/moon.css` | how each design looks; its colors are at the top |
| `static/frogs/` | the pictures; a frog's head is its own file so it can turn |
| `static/frog.js` | turns the head toward the cursor, marks the section you are in, and marks tonight's moon on the home page |
| `static/moon.svg`, `static/stars.svg`, `scenes/moon.html` | only used by the moon design |
| `build.py` | turns `posts/` into web pages |
| `.github/workflows/publish.yml` | tells GitHub to run `build.py` when you push |

Fonts: Sorts Mill Goudy, Spectral, Shippori Mincho B1 and Excalifont, all under the SIL Open Font License.

Icons: Bootstrap Icons, under the MIT License.
