# Plan: Cat Finder

> Source PRD: `prd/cat-finder.md`

## Architectural decisions

Durable decisions that apply across all phases:

- **Project layout**: one Django project with the settings package `config`, and two apps:
  - `accounts`: sign-up. Sign-in and sign-out use Django's built-in auth views.
  - `cats`: the feed client and cache, filtering, models, page views, the API, templates and tests.
- **URLs** (namespaced `accounts:` and `cats:`; built-in auth views are un-namespaced):
  - `/` — Search (public)
  - `/cats/<animal_id>/` — cat detail (public). Animal IDs are the feed's string IDs, not pks.
  - `/cats/<animal_id>/save/` — save a cat (POST, sign-in required)
  - `/my-collections/` — "Saved Cats": all of the user's saved cats
  - `/my-collections/<pk>/` — one collection's saved cats
  - `/my-collections/new/`, `/my-collections/<pk>/edit/`, `/my-collections/<pk>/delete/` — collection management
  - `/saved-cats/<pk>/` — one saved cat (note, collections, status)
  - `/saved-cats/<pk>/delete/` — remove a saved cat, with a confirmation step
  - `/accounts/signup/`, `/accounts/login/`, `/accounts/logout/`
  - `/api/cats/`, `/api/cats/<animal_id>/` — public, read-only
  - `/api/saved-cats/`, `/api/saved-cats/<pk>/`, `/api/collections/`, `/api/collections/<pk>/` — sign-in required
  - `/admin/`
- **Models** (all in `cats`):
  - `Cat`: unique animal ID; snapshot fields (name, age text, sex, breed, color, photo URL, arrival date); status (Available / No longer listed); last-checked time. Shared by every user and created the first time anyone saves the cat.
  - `SavedCat`: user (FK, cascade), cat (FK, **PROTECT**), note (blank string allowed), note-edited time, date saved. Unique per user and cat.
  - `Collection`: user (FK, cascade), name, M2M to `SavedCat`. A database constraint makes the name unique per user, ignoring case.
  - "Saved Cats" is a view of all of a user's saved cats, not a `Collection` row.
- **Feed**: the Montgomery County "Adoptable Pets" dataset over SODA 2.1. One request fetches every cat. The full list stays in Django's cache for 10 minutes, with no backup copy. There is one HTTP client and one plain-language error type, adapted from `scripts/check_api.py`.
- **Shared logic**: pages and the API call the same service functions (fetch and cache, map a row, filter and sort, check saved cats, save a cat, filter saved cats). Views and viewsets stay thin.
- **Auth**: session authentication for both pages and the API, with a CSRF header on API writes. Every saved-cat and collection queryset is filtered to the requesting user, so another user's rows return 404.
- **Paging**: Search and the cat API show 24 per page (changed from 12 during Phase 1 testing). Saved cats and collections show 10 per page. An out-of-range page clamps to a valid one, and invalid query values are ignored.
- **Defaults settled during planning** (open items from the PRD):
  - The saved-cat status filter defaults to all.
  - Saved-cat sorts are Date saved (newest, the default), Date saved (oldest), Name A–Z, and Arrived at shelter (newest).
  - "Sign in to save" returns to the same cat after sign-in.
  - The API includes the single-cat read.
- **Running it**: the instructor runs the app locally from the GitHub repository with SQLite. Public hosting on Render with Neon was dropped after Phase 9 was built; the deploy files were kept for a later deploy.
- **Testing**: pytest and pytest-django. `responses` fakes every feed call, and tests never call the real feed.

---

## Phase 1: Project skeleton and public Search

**User stories**: 1, 8, 9, 24, 25, 56, 58, 66

### What to build

The thinnest end-to-end path: a visitor opens `/` and sees every adoptable cat from the county feed as a photo card. This phase also builds the foundations every later phase uses:

- The Django project and both apps
- `.env`-driven settings, with a required secret key and `DATABASE_URL` (blank means SQLite)
- Tailwind/daisyUI built through pytailwindcss
- A base layout whose footer has the county's full required disclaimer
- The feed client with its 10-minute cache and plain-language errors
- Row mapping: name, age, sex, coat, color families, the HTTPS photo rewrite, and the 24Petconnect link

Cards are lazy-loaded and fall back to a local placeholder image. When the feed fails, Search shows a plain-language message instead of results. No raw errors are ever shown: there are custom 404 and 500 pages, and `DEBUG` is off outside development.

### Acceptance criteria

- [x] `/` lists every cat in the (faked) feed as cards showing photo, name, age, sex and coat.
- [x] Photo URLs are rewritten from `http://www.petharbor.com` to `https://petharbor.com`. A broken image shows the local placeholder.
- [x] The feed is requested at most once per 10 minutes, and tests prove the cache is used.
- [x] A timeout or connection failure, 429, 403, 400, 404, 5xx, or a response that isn't a list each produce the PRD's plain-language message on Search. A 400 is also logged.
- [x] An app token header is sent only when `SOCRATA_APP_TOKEN` is set.
- [x] Startup fails with a clear error when the secret key is missing. `.env.example` is committed with blank values.
- [x] The full county disclaimer appears in every page's footer.
- [x] The color-family function is unit-tested with real color values from the feed.
- [x] Ruff passes.

---

## Phase 2: Search filters, sorting and paging

**User stories**: 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22

### What to build

Add filters to Search:

- age group
- sex (Male matches M and N; Female matches F and S)
- coat
- color family (a cat can match several)
- name, contains-match ignoring case and the `*`

The four sorts are Newest arrivals (default), Longest at shelter, Youngest and Oldest. Unknown ages sort last, and every sort ends with the animal ID. Results show 24 per page with "Showing X–Y of Z" (paging itself was built in Phase 1; this phase keeps the page in the query string alongside the filters). All state lives in the query string. One pure filter-and-sort function does the work, so the API can reuse it later.

### Acceptance criteria

- [x] Each filter narrows results correctly, and filters combine.
- [x] A cat with mixed colors (for example brown tabby and white) appears under each of its color families.
- [x] A name search ignores case and the leading `*`.
- [x] Each sort orders correctly, with unknown ages last and the animal ID breaking ties.
- [x] Pages hold 24 cards, show page controls and "Showing X–Y of Z", and an out-of-range page clamps.
- [x] Filters, sort and page survive in the URL, and bookmarking a URL reproduces the results.
- [x] Invalid query values are ignored without errors.
- [x] When nothing matches, a helpful message and a "Clear filters" link appear.

---

## Phase 3: Cat detail page and accounts

**User stories**: 2, 3, 4, 5, 27, 28, 29, 30

### What to build

`/cats/<animal_id>/` reads the cat from the cached list and shows:

- the photo, with the fallback
- name, age, age group, sex, breed and coat, color, and arrival date
- a "View at shelter" 24Petconnect link
- the shelter box: MCASAC's name, address and phone number, and the How-to-Adopt link

Search cards link here. A cat that isn't in the list gets the plain "no longer listed" message and a link back to Search, with no 24Petconnect link. A feed failure shows the plain-language error.

Accounts arrive in the same slice:

- Sign-up with a username and password through the `accounts` app, signing the user in right after sign-up.
- Sign-in and sign-out through Django's auth views, with the navigation reflecting signed-in state.
- Visitors on the cat detail page see a "Sign in to save" button that returns them to the same cat after sign-in. Saving itself comes in Phase 4.

### Acceptance criteria

- [x] A listed cat's page shows every mapped field and the arrival date.
- [x] The "View at shelter" link points to the cat's 24Petconnect URL.
- [x] The shelter box shows the correct name, address, phone number and How-to-Adopt link.
- [x] An unknown animal ID shows "This cat is no longer listed at the shelter. It may have been adopted." and a Search link, with no 24Petconnect link.
- [x] A feed failure shows a plain-language message, not an error page.
- [x] A visitor can sign up and is signed in immediately.
- [x] Sign-in and sign-out work, and the navigation changes accordingly.
- [x] "Sign in to save" on a cat page goes to sign-in, then returns to that cat's page.
- [x] Invalid sign-up and sign-in attempts show clear form errors.

---

## Phase 4: Saving a cat and its note

**User stories**: 6, 7, 23, 31, 32, 34, 35, 36, 37, 38, 43, 44, 45, 46

### What to build

Introduce the `Cat` and `SavedCat` models and their migration. A signed-in user can save a cat from its detail page through a shared save function. The function:

1. Looks the animal ID up in the cached list, and refuses if it isn't there.
2. Refuses if the user has already saved the cat.
3. Gets or creates the `Cat` and refreshes its snapshot.
4. Creates the `SavedCat`.

A confirmation message links to the saved copy.

**Pages:**

- `/my-collections/` lists all of the user's saved cats as "Saved Cats", with a basic list for now.
- `/saved-cats/<pk>/` shows the snapshot and one editable note with its last-edited date. The date changes only when the note changes.
- Remove is a confirmation step that warns the note and collection links will be lost.

**Elsewhere:**

- The detail page shows "Already saved" with a link to the saved copy, instead of the Save form.
- Search cards show "Saved" for the user's saved cats.
- A gone cat's detail page links a user who saved it to their saved copy.
- All saved-cat pages require sign-in and are scoped to the user.

### Acceptance criteria

- [x] Saving creates one `Cat` (shared across users) and one `SavedCat`, then shows a confirmation with a link.
- [x] Saving an already-saved cat, for example from an old tab, shows a clear message and adds nothing.
- [x] Saving a cat that has left the list shows a clear "no longer listed" message.
- [x] The detail page shows "Already saved" with a link for saved cats, and Search cards show "Saved".
- [x] The saved-cat page shows the snapshot details, even if the feed no longer lists the cat.
- [x] Editing the note updates its edited time. Saving the form without a note change leaves that time alone.
- [x] Remove asks for confirmation, then deletes only the `SavedCat`. The `Cat` row is kept.
- [x] A `Cat` referenced by a `SavedCat` can't be deleted (PROTECT).
- [x] Visitors opening `/my-collections/` or `/saved-cats/<pk>/` are redirected to sign-in.
- [x] Another user's saved cat returns 404 for view, edit and delete.

---

## Phase 5: Collections

**User stories**: 33, 39, 40, 41, 42, 52

### What to build

Add the `Collection` model with a case-insensitive unique-per-user name constraint, plus its migration. Users can create, rename and delete collections, and deleting asks for confirmation and keeps the cats saved. The Save form on the cat detail page gets an optional multi-select of the user's own collections. The saved-cat page gets collection checkboxes to change membership. `/my-collections/` shows "Saved Cats" plus navigation to each collection's view at `/my-collections/<pk>/`.

### Acceptance criteria

- [x] Create, rename and delete work, and delete asks for confirmation first.
- [x] A name matching an existing one, ignoring case, is rejected with a form error. The database constraint also enforces it.
- [x] Saving with zero, one or several collections works.
- [x] A saved cat's collections can be changed later from its page.
- [x] Deleting a collection leaves its cats in "Saved Cats".
- [x] Pickers offer only the user's own collections. Another user's collection returns 404.
- [x] "Saved Cats" can't be renamed or deleted.

---

## Phase 6: Automatic status checks

**User stories**: 26, 47, 48, 49, 50, 51, 57

### What to build

A shared check function compares the user's saved cats with the cached list:

- Listed cats get refreshed snapshots, status Available, and a new last-checked time.
- Missing cats become No longer listed with a new last-checked time, and keep their snapshot.
- A cat that reappears flips back to Available.

It runs automatically whenever `/my-collections/`, a collection view, or a saved cat's page opens. There is no refresh button. Saved cats show their status and last-checked time (in US Central). No-longer-listed cats show the app's "Adopted or no longer listed" image. If the feed fails, nothing changes, and the page shows stored data with "Couldn't check the shelter just now".

### Acceptance criteria

- [x] Opening a saved-cat list or page updates statuses and last-checked times, with the feed faked.
- [x] A cat missing from the feed becomes No longer listed and keeps its snapshot.
- [x] A cat that returns under the same ID becomes Available again.
- [x] No-longer-listed cats show the "Adopted or no longer listed" image instead of the hotlinked photo.
- [x] When the feed fails, nothing changes, a "Couldn't check the shelter just now" message shows, and notes and collections still work.
- [x] The last-checked time is displayed in US Central time.

---

## Phase 7: Saved-cat browsing controls

**User stories**: 53, 54, 55

### What to build

Saved-cat lists (Saved Cats and each collection) get:

- a status filter (all by default, Available, No longer listed)
- the sorts Date saved newest (default), Date saved oldest, Name A–Z, and Arrived at shelter newest
- 10 per page with clamping

All of these come from a shared saved-cat filter function the API will reuse. The last query string is kept in the session, so returning from a saved cat's page restores the same filters, sort and page.

### Acceptance criteria

- [x] The status filter and each sort work, and the defaults are all statuses sorted by date saved, newest first.
- [x] Pages hold 10 items, and an out-of-range page clamps.
- [x] Invalid query values are ignored.
- [x] Going to a saved cat and back restores the previous filters, sort and page.

---

## Phase 8: Public cat API

**User stories**: 59, 64 (feed-failure part)

### What to build

Add Django REST Framework. `/api/cats/` is public and read-only, with the same filters, sorts and 24-per-page paging as Search, from the same filter-and-sort function. Each result includes its animal ID and mapped fields. `/api/cats/<animal_id>/` returns one cat, or a 404 when it isn't listed. A feed failure returns a 503 with a plain-language `detail` through a shared API error handler.

### Acceptance criteria

- [x] `/api/cats/` works without signing in and supports every Search filter, sort and page.
- [x] Results match the Search page for the same query.
- [x] Each result includes `animal_id`.
- [x] `/api/cats/<animal_id>/` returns the cat, or a 404 when it isn't listed.
- [x] A feed failure gives a 503 with a readable `detail`.
- [x] Write methods are rejected.

---

## Phase 9: Saved-cat and collection API, and deployment (hosting dropped)

**User stories**: 60, 61, 62, 63, 64, 65

### What to build

**API:** session-authenticated, user-scoped endpoints.

- `/api/saved-cats/`:
  - list with the status and collection filters and sorts, 10 per page
  - create with `animal_id` plus optional `collections` and `note`, through the shared save function
  - read, which runs the automatic check
  - partial update of note and collections
  - delete
- `/api/collections/`: list, create, read, rename and delete.
- Validation returns field-level 400s for a duplicate save, a cat that is no longer listed, and a duplicate collection name. Feed failures return 503.

**Deployment** (prepared, but not carried out: see the note under the acceptance criteria):

- Neon Postgres through `DATABASE_URL`, using the pooled connection with SSL required.
- A Render free web service with static files served and production settings.
- The instructor can sign in with a normal account and exercise every endpoint through the browsable API (now on their own machine).

### Acceptance criteria

- [x] Every saved-cat and collection endpoint requires sign-in, and another user's records return 404.
- [x] Creating a saved cat needs only `animal_id`. The server fills in the snapshot from the feed.
- [x] A duplicate save, or a cat that is no longer listed, gives a 400 on `animal_id` with a plain message.
- [x] A duplicate collection name, ignoring case, gives a 400 on `name`.
- [x] A partial update changes only the fields sent, and the note-edited time changes only when the note changes.
- [x] Reading a saved cat runs the automatic check, and a feed failure gives a 503 `detail`.
- [x] Writes without the CSRF header are rejected.
- [ ] ~~The deployed site runs on Render with Neon, and data survives a restart.~~ Dropped.
- [ ] ~~On the deployed site, Search, saving, collections and the browsable API all work for a normal account.~~ Dropped.
- [x] The README documents the environment variables and deploy steps.
- [x] A fresh clone of the repository runs locally: `uv sync`, `migrate` and the full test suite pass (replaces the two dropped items).

**Hosting dropped (2026-12-11):** the instructor runs the app from the GitHub repository, so no Render or Neon accounts are needed. The deploy files and README steps were kept in case the site is deployed later.
