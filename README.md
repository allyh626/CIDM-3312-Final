# Cat Finder

Search the cats listed for adoption at the Montgomery County Animal Services and
Adoption Center (Derwood, MD), using the county's public "Adoptable Pets" open-data
feed. Built with Django, Tailwind CSS v4 and daisyUI 5.

- Design: `prd/cat-finder.md`
- Build plan: `plans/cat-finder.md`

## Run it locally

1. Install [uv](https://docs.astral.sh/uv/) (Python 3.14 is installed for you).
2. Copy `.env.example` to `.env` and set `DJANGO_SECRET_KEY` (the file says how to
   generate one). Set `DJANGO_DEBUG=true` on your own machine.
3. Create the database and start the server:

   ```
   uv run python manage.py migrate
   uv run python manage.py runserver
   ```

4. Open http://127.0.0.1:8000/.

## Environment variables

| Name | Required | Meaning |
|---|---|---|
| `DJANGO_SECRET_KEY` | yes | Startup stops with a clear error when it is blank. |
| `DJANGO_DEBUG` | no | `true` shows detailed error pages. Leave blank in production. |
| `DJANGO_ALLOWED_HOSTS` | production | Comma-separated host names. Blank means localhost when debugging. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | production | Comma-separated `https://` origins. |
| `DJANGO_HTTPS` | production | `true` behind Render's HTTPS proxy: secure cookies and an HTTPS redirect. Leave blank locally. |
| `DATABASE_URL` | no | Blank means SQLite. In production, Neon's pooled Postgres URL (SSL is required). |
| `SOCRATA_APP_TOKEN` | no | Free county-portal app token. Sent only when set. |
| `RENDER_EXTERNAL_HOSTNAME` | set by Render | Added to the allowed hosts and trusted origins automatically. |

## Styles

The stylesheet `assets/css/site.css` is built and committed. After changing classes
in a template, rebuild it with the standalone Tailwind CLI (no Node needed):

```
uv run tailwindcss -i tailwind/source.css -o assets/css/site.css --minify
```

`tailwind/daisyui.mjs` and `tailwind/daisyui-theme.mjs` are the daisyUI 5.8.3
release bundles.

## JSON API

The browsable API starts at `/api/`.

- `GET /api/cats/` is public and read-only. It takes the same query parameters as the
  Search page (`age`, `sex`, `coat`, `color`, `name`, `sort`, `page`) and returns 24 cats
  per page, each with its `animal_id`.
- `GET /api/cats/<animal_id>/` returns one listed cat, or a 404 when it isn't listed.
- When the county feed is down, both return a 503 with a plain-language `detail`.

The rest needs a signed-in session: sign in on the site's sign-in page, then open `/api/` in
the same browser. Writes need the `X-CSRFToken` header, which the browsable API sends for you. Another
user's records return 404. Lists show 10 per page; a bad page number gives the nearest page.

- `/api/saved-cats/`
  - `GET` lists your saved cats, checked against the shelter's list first. Filters:
    `status` (`available`, `gone`), `collection` (one of your collection IDs) and `sort`
    (`saved-newest`, the default, `saved-oldest`, `name`, `arrived`). If the feed is down the
    stored details are still listed and `check_failed` is `true`.
  - `POST` saves a cat from `animal_id` alone, plus optional `note` and `collections` (IDs).
    The server fills in the cat's details from the feed. A duplicate or a cat that is no
    longer listed is a 400 on `animal_id`.
- `/api/saved-cats/<id>/`
  - `GET` checks the cat against the shelter's list, then returns it (a 503 if the feed is
    down).
  - `PATCH` changes `note` and/or `collections`; only the fields sent change. `note_edited`
    changes only when the note's text does. An `animal_id` sent here is ignored. There is no
    `PUT`.
  - `DELETE` removes it (the shared cat record is kept).
- `/api/collections/` and `/api/collections/<id>/`: list, create, read, rename (`PATCH` or
  `PUT` with `name`) and delete. A name you already use, ignoring case, is a 400 on `name`.
  Deleting a collection keeps its cats saved.

## Deploy (optional: Render + Neon)

The site is meant to be run locally (see "Run it locally"); this section is only needed to
put it on the public internet. It would run on a Render free web service with a Neon Free
Postgres database.
Render's free disk is wiped on every restart, so the data lives in Neon.

1. **Neon:** create a free project in the region nearest your Render region (for example
   AWS US East (Ohio) for Render's Ohio). On the dashboard choose **Connect**, turn on
   **Connection pooling**, and copy the URL (its host contains `-pooler`). It ends in
   `?sslmode=require`; the app also requires SSL.
2. **Render:** choose **New → Blueprint**, pick this GitHub repository, and Render reads
   `render.yaml`. When asked, paste the Neon URL as `DATABASE_URL`, and optionally a
   `SOCRATA_APP_TOKEN`. `DJANGO_SECRET_KEY` is generated for you and `DJANGO_HTTPS` is `true`.
3. Each deploy runs `pip install -r requirements.txt` and `python manage.py migrate`, then
   starts `gunicorn config.wsgi`. Python 3.14 comes from `.python-version`.
4. Open the `https://<name>.onrender.com` address, sign up, and try Search, saving,
   collections and `/api/`. Free services have no Render shell, so to create an admin
   account, run `uv run python manage.py createsuperuser` on your own machine with
   `DATABASE_URL` in `.env` set to the Neon URL (then blank it again).

`requirements.txt` is exported from the uv lock file (which lives in the parent workspace).
After changing dependencies, export it again:

```
uv export --package cidm-3312-final --no-dev --no-hashes --no-emit-workspace --no-header --no-annotate -o requirements.txt
```

The free service sleeps after about 15 idle minutes, so the first visit afterwards takes
about a minute. The cat list is cached in each server process's memory for 10 minutes.

## Tests and linting

```
uv run pytest
uv run ruff check .
uv run ruff format .
```

Tests fake every call to the county feed with `responses`; they never call the real feed.

## Data source

Cat data comes from Montgomery County, Maryland's
[Adoptable Pets dataset](https://data.montgomerycountymd.gov/d/e54u-qx42) and is cached
for 10 minutes. Every page shows the county's required disclaimer. This project is not
affiliated with or endorsed by Montgomery County.
