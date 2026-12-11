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
| `DATABASE_URL` | no | Blank means SQLite. In production, Neon's pooled Postgres URL. |
| `SOCRATA_APP_TOKEN` | no | Free county-portal app token. Sent only when set. |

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
