# PROMPTS.md — AI Usage Log

This file is the record of AI use on this codebase. At the end of every
agent session, direct the agent to write the session log with this prompt:

> Append a session log to PROMPTS.md at the repo root, under today's date,
> newest entry at the top. Record every prompt I gave you this session, in
> order, including any corrections. End the entry with a short summary:
> the outcome, any places where I deviated from a recommended answer or
> asked follow-up questions, and anything that went sideways.

Two rules:

- Entries are added only by that prompt, never unprompted.
- New entries go at the top. Never rewrite or delete an old entry — the
  log is part of your work, and an honest log of a session that went
  sideways is worth more than a tidy one.

Each entry has this shape:

    ## YYYY-MM-DD — <one-line summary>

    ### Prompts
    1. ...

    ### Summary
    - **Outcome:** what was built and what was kept
    - **Deviations:** recommendations overridden, follow-up questions asked
    - **Sideways:** failures, wrong turns, and how they were caught

## 2026-12-11 — Phase 9 Implemented: Saved-Cat and Collection API, and Deployment

### Prompts
1. `/implement @prd/cat-finder.md @plans/cat-finder.md implement phase nine`
2. yes those are good
3. yes
4. yes move on to behavior 2
5. yes make it pass
6. yes move on to behavior 3
7. yes make it pass, and that list approach is fine
8. yes update prompts md please

### Summary
- **Outcome:** `/api/saved-cats/` and `/api/collections/` were added, session-only and scoped to the user, so another user's records return 404 and visitors get 403. Saved cats are created from `animal_id` alone (plus optional `note` and `collections`) through the shared `save_cat`, so the server fills in the snapshot from the feed. A duplicate save or a cat that is no longer listed is a 400 on `animal_id`. `PATCH` changes only the fields sent, and `note_edited` moves only when the note's text changes; `PUT` is not offered and an `animal_id` in a PATCH is ignored. Reading one saved cat runs the automatic check and is a 503 when the feed is down. The list runs the check too, filters by `status` and `collection`, sorts like the pages, and shows 10 per page with clamping. Collections support create, read, rename and delete, and a duplicate name (ignoring case) is a 400 on `name`. Writes without the CSRF header are refused. Three behaviors were built test-first (create by animal ID with field-level 400s, partial update and the note date, check on read with a 503), followed by 18 regular tests. Deployment files: production settings (Render's host name trusted automatically; `DJANGO_HTTPS` for HTTPS-only cookies, an HTTPS redirect and a one-hour HSTS; server-side cursors off for Neon's pooled connection), `render.yaml`, a pinned `requirements.txt`, `.python-version`, gunicorn, and README sections for the API and deploy steps. The full suite is 326 tests, ruff passes, and every endpoint was tried with curl against the real feed. The actual Render and Neon deploy is left for the user to do, so the last three acceptance criteria (running on Render with Neon, data surviving a restart, and checking the deployed site) still need checking.
- **Deviations:** None; every proposed behavior and test was approved as written. One open question was settled when asked: the saved-cat list also runs the check, and when the feed is down it still returns the stored details with `check_failed: true` instead of a 503 (story 57). Decisions made without asking: `requirements.txt` is exported from the parent workspace's `uv.lock`, because Render can't see a lock file outside the repo; HSTS is kept at one hour without subdomains or preload, so two `check --deploy` warnings remain on purpose.
- **Sideways:**
  - Two new tests were wrong on the first run. The paging test compared whole results, but `last_checked` changes on every list read; it now compares animal IDs. The CSRF test expected a JSON GET to set the CSRF cookie; it now gets the cookie from the sign-in page.
  - The first README draft said to create an admin account with Render's shell, which free services don't have; it now says to run `createsuperuser` locally against the Neon URL.
  - The code review found that a PATCH could give a raw 500 if a chosen collection was deleted in another tab mid-request. The update now locks the collections like `save_cat` and returns a 400 on `collections`. A regression test covers it and was shown to fail with the original `IntegrityError` without the fix.

## 2026-12-10 — Phase 8 Implemented: Public Cat API

### Prompts
1. `/implement @prd/cat-finder.md @plans/cat-finder.md implement phase eight`
2. yes that is good
3. ye spass it
4. yes yo can move onto the next behavior
5. yes pass it
6. yes go onto the next tdd phase
7. yes you can make it pass
8. yes continue
9. what is the official name of my external api
10. yes i have verified this, update prompts, commit, and push.

### Summary
- **Outcome:** Django REST Framework was added with session authentication and a shared API error handler. `/api/cats/` is a public, read-only search: it uses the same `parse_query` and `search_cats` functions as the Search page, so filters, sorts and invalid-value handling match. It shows 24 per page, and a page that is out of range or not a number clamps to a valid one. Each result has `animal_id` and every mapped field. `/api/cats/<animal_id>/` returns one cat (case ignored) or a 404 with the detail page's "no longer listed" sentence. A feed failure on either endpoint is a 503 with the same plain-language `detail` as the pages. Write methods get a 405, and the browsable API root at `/api/` is public. Three behaviors were built test-first (the API matches Search, single cat or readable 404, 503 on feed failure), followed by 11 regular tests. The full suite is 303 tests, and ruff passes. A curl check against the real feed (44 cats) matched the API's IDs to the Search page's for two queries. The README gained a JSON API section.
- **Deviations:** None. Every proposed behavior and test was approved as written. Follow-up question: the official name of the external API (Montgomery County, MD "Adoptable Pets" dataset `e54u-qx42`, read through SODA 2.1). Decisions made without asking: the API shows the age and sex as labels (`age`, `sex`) next to the raw `age_months` and `sex_code`; the API root was made public so a signed-out visitor can browse to the cat search.
- **Sideways:**
  - DRF's default lookup can't work on a plain list, so the single-cat test first needed a placeholder `get_object` to fail on an assertion rather than an error.
  - The feed-failure test needed `raise_request_exception = False` so it saw the 500 a real client would get, not a re-raised exception.
  - The first full run showed the API root still required sign-in (the project default); it now uses its own public root view.
  - The code review found that the browsable API reads the cat list a second time while drawing the page, outside the error handler, so an expired cache plus a feed failure could give a raw 500. The search now runs once per request. A regression test covers it and was shown to fail without the fix.

## 2026-12-10 — Phase 7 Implemented: Saved-Cat Browsing Controls

### Prompts
1. `/implement @prd/cat-finder.md @plans/cat-finder.md implement phase seven`
2. yes those are good
3. yes approved
4. yes move on to behavior 2
5. yes approved
6. yes move on to behavior 3
7. yes approved
8. yes continue with the rest of the phase
9. yes i have verified in the browser, update promts commit and push the phase

### Summary
- **Outcome:** Saved Cats and each collection now have a status filter (All by default, Available, No longer listed), four sorts (Date saved newest by default, Date saved oldest, Name A–Z, Arrived at shelter newest, with unknown arrivals last), 10 per page with "Showing X–Y of Z", and clamping of out-of-range pages. Invalid query values are ignored. The filtering and sorting live in a shared `cats/browsing.py` for the Phase 9 API. The session remembers the last list shown (which list, plus its filter, sort and clamped page), and a saved cat's Back link and Remove both return there. Three behaviors were built test-first (status filter, sort order, remembered list), followed by 14 regular tests; the full suite is 289 tests, and ruff and the code review passed.
- **Deviations:** None; every proposed behavior and test was approved as written. Decisions made without asking: unknown arrival dates sort last; the Back link names the collection by its current name and falls back to Saved Cats (same filter and sort, page 1) when that collection has been deleted; Search's paging controls were moved into a shared `_pagination.html`.
- **Sideways:**
  - A first attempt at the "Clear" link removed `status=` from the URL by string replacement, which left a stray `?&`; it was rebuilt from the query before any test ran.
  - The template first used a `get_item` filter that doesn't exist; the view passes the status label instead.
  - The first clamping test accepted either page, which proved little; it was tightened to check which page each value lands on.
  - The manual check used a made-up "Ghost" cat for the No longer listed filter, because the automatic check would have set a real listed cat back to Available. The test account and Ghost were deleted afterward.

## 2026-12-10 — Phase 6 Implemented: Automatic Status Checks

### Prompts
1. `/implement @prd/cat-finder.md @plans/cat-finder.md implement phase six`
2. yes
3. yes make it pass
4. yews *(typo for "yes": move on to behavior two)*
5. yes make it pass
6. yes you can move onto the third behavior
7. yes pass it
8. yes continue with the rest of the phase
9. yes can you confirm the acceptance criteria for the so far completed phases has been accurately met that it be chacked off in the plan
10. yes you can leave them as they are, add this session to prompts.md and commit and push the phase

### Summary
- **Outcome:** Added `cats/checking.py` with `check_saved_cats(user)`, which runs whenever Saved Cats, a collection or a saved cat's page opens. Listed cats get a fresh snapshot (reusing `snapshot_fields` from saving), status Available and a new last-checked time; missing cats become No longer listed and keep their snapshot; a returning cat flips back to Available. A feed failure changes nothing and shows "Couldn't check the shelter just now", while notes and collections still save. Saved-cat cards and pages show the status badge and the last-checked time in Central time, and gone cats show a new "Adopted or no longer listed" image (`assets/img/cat-no-longer-listed.svg`). Three behaviors were built test-first (gone cat keeps its details, returning cat becomes Available, feed failure changes nothing), plus ordinary tests for the rest. 272 tests pass and Ruff is clean. At the user's request, every Phase 1–6 acceptance criterion was matched to a passing test and ticked in `plans/cat-finder.md`.
- **Deviations:** The user asked a follow-up mid-phase to audit and check off the acceptance criteria of all completed phases; the audit found one untested Phase 6 criterion (changing collections during a feed outage), and a test was added. Of four code-review findings, two were fixed (an account with no saved cats no longer contacts the feed; animal IDs match ignoring case). The user chose to leave the other two as they are: pages wait up to the 10-second timeout on each visit while the feed is unreachable (caching failures would reverse the Phase 1 "failures are never cached" decision), and a valid but empty feed response marks every saved cat No longer listed until the next good fetch.
- **Sideways:**
  - Running the full suite after the first behavior showed the older saved-cat tests had no faked feed and were silently calling the real county feed. An autouse guard in `conftest.py` now blocks every real connection, and 12 tests were given an `empty_feed` fixture; one was renamed because its "without the feed" name was no longer true.
  - Behavior 3's first run crashed with an uncaught `FeedError` instead of failing an assertion, so the view was given scaffolding to catch it first. The message then had to move from a view variable into the template, because Django escapes the apostrophe in "Couldn't".
  - A tracebacks display showed what looked like a recursive `check_failed` call; re-reading the file showed the code was correct and the failures were the network guard.
  - The manual check against the real feed first failed on a unique animal ID, because the local database already held that cat; it was rerun with `update_or_create` inside a rolled-back transaction.

## 2026-12-10 — Phase 5 Implemented: Collections

### Prompts
1. `/implement @prd/cat-finder.md @plans/cat-finder.md implement phase five`
2. yes those are good
3. yes you can now make it pass
4. yes move on to behavior two
5. yes you can now make it pass
6. yes move on to behavior three
7. yes you can now make it pass
8. yes go ahead with the rest of the phase
9. yes update prompts, commit and push the phase

### Summary
- **Outcome:**
  - New `Collection` model and migration: user, name, and a many-to-many link to `SavedCat`. A database constraint on `(user, Lower(name))` makes names unique per user, ignoring case.
  - `CollectionForm` checks the user's own names ignoring case, because the form has no user field and Django skips the constraint during validation.
  - `save_cat` takes optional `collections` (zero, one or several), ready for the Phase 9 API. As a safeguard, it raises `ValueError` for another user's collection.
  - Pages:
    - Create at `/my-collections/new/`, rename at `/<pk>/edit/` and delete at `/<pk>/delete/`. Delete asks first and says the cats stay saved.
    - `/my-collections/<pk>/` shows one collection's cats. A row of links switches between Saved Cats (with its count) and each collection. Saved Cats has no Rename or Delete.
    - The cat page's Save form has an optional collection checkbox picker. A saved cat's page has its own collections form, separate from the note form and marked by a hidden `form=collections`, so saving one never changes the other.
    - Every picker offers only the user's own collections. Another user's collection returns 404 for view, rename and delete.
  - TDD covered three behaviors:
    1. A duplicate name, ignoring case, is a form error, while another user can use the same name.
    2. `save_cat` puts a new saved cat in exactly the chosen collections.
    3. The saved cat's page replaces its collections, rejects another user's collection, and leaves the note unchanged.
  - 259 tests pass (21 new) and ruff is clean. A curl walk through the dev server with the live feed passed.
- **Deviations:** None. The user accepted all three proposed TDD behaviors and every step as offered. The saved-cat collections form posts to the existing `/saved-cats/<pk>/` address rather than a new URL, so the plan's URL list is unchanged.
- **Sideways:**
  - Behavior 3 first passed in the database but failed on its error-message assertion, because the template didn't show the collections form yet. Adding the shared checkbox partial meant the collection URLs and views were built early, as part of the rest of the phase.
  - One test assertion relied on the template's exact whitespace and was rewritten with a regex.
  - The manual walk found the delete confirmation saying "1 cat … with their notes". It now says "its note" for one cat.
  - The code review found two race conditions that each gave a 500 page, both fixed with tests:
    - Two tabs creating the same collection name at once: the database constraint's `IntegrityError` now becomes the normal duplicate-name form error.
    - A collection deleted in another tab mid-save: `save_cat` now locks and re-checks the chosen collections inside its transaction, and raises a plain `CollectionGone` warning.
  - The walkthrough created a throwaway account in the local `db.sqlite3`. It was deleted afterwards.

## 2026-12-10 — Phase 4 Implemented: Saving a Cat and Its Note

### Prompts
1. `/implement @prd/cat-finder.md @plans/cat-finder.md implement phase four`
2. yes those are good behaviors
3. yes you can now make it pass
4. yes move on to behavior two
5. yes you can now make it pass
6. yes move on to behavior three
7. yes you can now make it pass
8. yes go ahead with the rest of the phase
9. i have checked this manually, update prompts.md and commit and push this phase

### Summary
- **Outcome:**
  - New `Cat` and `SavedCat` models and their migration:
    - `Cat` is shared by every user and holds a display-ready snapshot (name, age, sex, breed, color, photo, arrival date), a status and a last-checked time.
    - `SavedCat` holds the user, the cat (PROTECT), one note, the note-edited time and the date saved. It is unique per user and cat.
  - A shared `save_cat` function in `cats/saving.py` for the pages now and the API in Phase 9. It looks the cat up in the cached list, refuses a cat that isn't listed or is already saved with plain messages, refreshes the shared `Cat` snapshot, and creates the `SavedCat`.
  - Pages:
    - The cat page has a Save button, "Already saved" with a link to the saved copy, and a saved-copy link on a gone cat's page.
    - Search cards show a "Saved" badge.
    - New: a basic Saved Cats list at `/my-collections/`, a saved cat's page with an editable note and "Last edited" time in Central, and Remove with a confirmation that warns about the note and collection links.
    - The nav has a "My collections" link, and the layout shows confirmation messages.
  - TDD covered three behaviors:
    1. One shared `Cat` per cat and one `SavedCat` per user.
    2. The note-edited time changes only when the note's text changes.
    3. Another user's saved cat returns 404 for view, edit and delete.
  - 238 tests pass (33 new) and ruff is clean. A scripted walk through the dev server with the live feed passed all 14 steps, and the user also checked the phase manually in the browser.
- **Deviations:** None. The user accepted all three proposed TDD behaviors and every step as offered.
- **Sideways:**
  - Behavior 3's test passed straight away, because the scaffolding built for behavior 2 had already limited saved cats to the signed-in user. To show the test could fail, the user filter was removed for the RED run and put back as the GREEN step.
  - After behavior 1, `save_cat` deliberately didn't handle gone or duplicate cats yet. Both refusals were added with the rest of the phase.
  - Two new tests failed at first because of mistakes in the tests, not the app: `responses.replace` needs the HTTP method first, and the template's own apostrophe isn't HTML-escaped.
  - The code review found two real bugs, both fixed with tests:
    - Over-long feed values could crash a save on Postgres, which SQLite never enforces. Animal IDs are now capped at 20 characters during mapping, and snapshot text is trimmed to its column length.
    - The 5000-character note limit was only checked by the browser. The form now enforces it.
  - The review's third finding, that saved cats always show "Available", is Phase 6's automatic status check, so it was left for that phase.
  - The live walkthrough created a throwaway account in the local `db.sqlite3`. It was deleted afterwards.

## 2026-12-10 — Phase 3 Follow-up: Acceptance Audit, Requirement Bugs and Tabby Filter

### Prompts
1. before moving onto the next phase can you change the disclosure heading wording to "all cats located at the ..."
2. can you ensure the acceptance criteria for the phases that have been completed have all been met accurately
3. no thanks, are there any bugs so far that contradict the business requirements of the application?
4. yes fix bugs one through three, keep all tabbies under the tabby filter but take the brown out of the search word as that is confusing, brown tabbies will be included.
5. yes you can update promtps with this session log and commit and push the phase

### Summary
- **Outcome:**
  - The shelter strip on Search now reads "All cats located at the Montgomery County Animal Services and Adoption Center". The test pins the wording.
  - Acceptance audit of Phases 1–3: all 27 criteria are met. One testing gap was closed: the disclaimer was only tested on Search, 404 and 500. New tests cover the cat page, gone-cat page, sign-in, sign-up and signed-in pages.
  - The requirements review profiled the live feed (all 44 cats map cleanly) and probed edge cases. Three bugs were found and fixed with tests written first:
    1. Visitors could see raw Django error pages with no styling or disclaimer (stories 58 and 66):
       - an expired form from an old tab (CSRF 403)
       - opening `/accounts/logout/` directly (blank 405)
       - a bad host name (400)
       - The fix adds friendly `400.html`, `403.html` and `403_csrf.html` pages in the site layout. A new `SignOutView` asks "Sign out of Cat Finder?" on a direct visit, and sends signed-out visitors to Search.
    2. A listed cat's ID in the wrong case (`/cats/a542376/`) claimed it was "no longer listed". The lookup now ignores case and redirects to the shelter's spelling.
    3. The feed's 403 message said "Search is temporarily unavailable" even on a cat page. It now says "The shelter's cat list is temporarily unavailable."
  - The color filter "Brown/Tabby" was renamed **Tabby** (`?color=tabby`). It holds tabbies of every color: 19 live cats (brown, gray, silver, orange). A solid brown cat is no longer a tabby, and would be "Other". PRD story 13 and the color-family rules were updated.
  - 202 tests pass and ruff is clean.
- **Deviations:**
  - The user declined committing after the wording change and the audit, choosing to look for bugs first.
  - For the color filter, I had offered keeping every tabby or limiting it to brown cats only. The user chose to keep every tabby and drop "Brown" from the label instead.
- **Sideways:**
  - The audit found only a testing gap, not a behaviour gap. The disclaimer was already on every page through the shared layout.
  - The bugs were found by a throwaway probe test (deleted afterwards), not by the existing suite, which never posted without a CSRF token or sent a bad host.
  - The first draft of the Tabby page test used `re` without importing it. It was switched to the existing `ids_on` helper before the run.

## 2026-12-10 — Phase 3 Implemented: Cat Detail Page and Accounts

### Prompts
1. `/implement @prd/cat-finder.md @plans/cat-finder.md implement phase three`
2. yes those are good behaviors
3. yes go ahead
4. yes move on to behavior two
5. yes you can now make it pass
6. yes move on to behavior three
7. yes go ahead and make it pass
8. yes go ahead with the rest of phase three
9. okay ive verified the phase in the browser, I would like for the location for adoption to be displayed at the top of the menu by adoptable cats since all of these animals are at the saem shelter
10. could you update prompts.md and commit and push pahse three

### Summary
- **Outcome:**
  - Three behaviors were built test-first, each approved at RED and GREEN:
    1. An unlisted animal ID shows "This cat is no longer listed at the shelter. It may have been adopted." with a Search link, no 24Petconnect link, and status 404.
    2. Signing up signs the user in right away.
    3. "Sign in to save" returns the visitor to the same cat after signing in.
  - The cat detail page at `/cats/<animal_id>/` shows:
    - the photo with the placeholder fallback
    - age, age group, sex, breed and coat, color, and arrival date
    - a "View at shelter" 24Petconnect link
    - a shelter box (name, address, phone, How-to-Adopt link) from the new `cats/shelter.py`
    - a plain-language message when the feed fails
  - Search cards link to each cat's page.
  - Accounts:
    - Sign-up through `accounts`. It honours a `next` address, and only if it stays on this site.
    - Sign-in and sign-out through Django's `LoginView` and `LogoutView`. Sign-out is a POST form.
    - The nav shows "Signed in as …" or Sign in / Sign up.
    - A shared `templates/_form_fields.html` shows each field's errors.
  - Added after the browser check: a strip under the "Adoptable cats" heading on Search with the shelter's name, address, phone and How-to-Adopt link. It shows even when the feed is down.
  - 184 tests pass and ruff is clean.
- **Deviations:**
  - The user asked for the shelter location at the top of Search after verifying the phase. I read "top of the menu by adoptable cats" as under the Search heading, not the nav bar, and said so.
  - I chose a 404 status for the "no longer listed" page and flagged it at the RED step. The user kept it.
- **Sideways:**
  - The sign-up test's first draft loaded Search, which would have called the real feed. I changed it to the sign-up page before showing it.
  - Behavior 3 first errored because the `feed` fixture lived in `cats/tests/conftest.py`. The cache and feed fixtures moved to a root `conftest.py`.
  - A template-editing script read files with the Windows default encoding, so the `·` didn't match and nothing was written. It was re-run with UTF-8.
  - The code review found two real bugs, both fixed with tests:
    - A feed row with a `/` in its animal ID would have crashed Search (NoReverseMatch). `map_row` now skips IDs that aren't letters, digits, `-` or `_`. All 44 live rows still map.
    - Including all of `django.contrib.auth.urls` turned on password-reset pages, which are out of scope and would crash without email. Only login and logout are routed now.
  - In the manual curl check, sign-in seemed to ignore `next`. The cause was Git Bash rewriting `/cats/...` into a Windows path in curl's arguments, not the app. With `MSYS_NO_PATHCONV=1` the redirect worked. The two throwaway accounts were deleted.

## 2026-12-10 — Phase 2 Implemented: Search Filters, Sorting and Paging

### Prompts
1. `/implement @prd/cat-finder.md @plans/cat-finder.md implement phase two`
2. yes those are good behaviors
3. yes go ahead
4. yes move on to behavior two
5. yes go ahead
6. yes move on to behavior three
7. yes
8. yes go ahead
9. yes go ahead and commit and push

### Summary
- **Outcome:**
  - New `cats/search.py`: one pure filter-and-sort function, ready for the Phase 8 public cat API to reuse. It covers:
    - Filters: age group, sex (Female matches F and S; Male matches M and N), coat, color family and name. The name search ignores case and the `*`.
    - Sorts: Newest arrivals (default), Longest at shelter, Youngest and Oldest. Unknown ages and arrival dates go last, and the animal ID breaks ties.
    - `parse_query` reads the address and drops any value it doesn't recognise.
  - The Search page has a form with a name box, four filter menus, a Sort by menu, and Search and Clear buttons.
    - Choices stay in the address and in the page links.
    - The results line names the current sort.
    - A search with no matches shows "No cats match these filters" and a Clear filters link that keeps the sort.
  - Three behaviors were built with TDD, one at a time with approval: mixed-color cats appearing under each of their families, age sorts with unknown ages last and ID tie-breaks, and invalid address values being ignored. 33 more tests cover the rest.
  - 148 tests pass and Ruff passes. Every filter, sort and combination was checked against the real feed (44 cats; Female 25 plus Male 19 covers all of them).
- **Deviations:** None. The user approved all three TDD behaviors and each test as written, and approved the commit.
- **Sideways:**
  - Behavior 3's page test would have passed without any code change, because the view didn't read the address yet. The view was first connected through a `parse_query` that passed values through unchecked, so the test failed on an assertion before the fix.
  - Two new tests at first assumed the link text came straight after `href` and missed the `class` attribute in between. This was a mechanical fix; the template was already correct.
  - Code review was done by hand on the diff rather than with a multi-agent review. It found no problems.
  - Submitting the form puts empty fields in the address (`?name=&age=&…`). Harmless, but untidy.

## 2026-12-10 — Fixed Pagination and the Friendly 404 Page With Debug Off

### Prompts
1. im trying to block the request domain in the network devtools and cant figure out how
2. for number nine i didnt get a friendly error page that i feel users would understand, and i would also like the website to be paginated, showing 24 cats per page
3. yes if you could update prompts.md and then commit and push. can you only commit and push a phase when ive confirmed i approve of the changes. name the commit fixed pagination and name one other thing you fixed with these edits

### Summary
- **Outcome:**
  - **Pagination:** Search shows 24 cats per page, with a "Showing X–Y of Z cats" count and « Previous / page numbers / Next » controls. The page number is in the address. A missing or invalid page shows page 1, and an out-of-range page moves to the nearest valid page. Page links keep the rest of the address, ready for the Phase 2 filters.
  - **Error page:** WhiteNoise now serves the site's CSS and images, so the styled 404 page works with `DJANGO_DEBUG` blank and a plain `runserver`, with no `--insecure`. This also fixes the code review finding that styles would be missing on the live site.
  - The PRD and plan now say 24 per page for Search and the public cat API, instead of 12.
  - 109 tests pass and Ruff passes. Both changes were checked by hand against the real feed (44 cats over 2 pages).
- **Deviations:**
  - The user changed the page size from the PRD's 12 to 24.
  - The user asked for help finding DevTools request blocking (step 5 of the manual checks), and got step-by-step directions plus a simpler fallback.
  - New rule from the user: commit and push a phase only after the user confirms they approve the changes.
- **Sideways:**
  - Step 9's PowerShell-only `$env:` command was fragile. In another terminal, or with the old server still running, it leaves debug mode on and shows Django's developer 404 page. The user's `.env` also had the secret key commented out after step 10, which makes `runserver --insecure` fail with a confusing "unrecognized arguments" error. The user was told; the `.env` was not edited.
  - Django's `get_page()` sends `page=0` to the last page, so clamping was written by hand.
  - A Python edit script saved two files in the Windows default encoding instead of UTF-8, which broke the en dash. It was caught by a test-collection error and the files were re-encoded.
  - The new static-file test failed only when run after a database test, because `response.close()` checks the database connection. The test was marked to allow database access.

## 2026-12-10 — Phase 1 Implemented: Project Skeleton and Public Search

### Prompts
1. `/implement @prd/cat-finder.md @plans/cat-finder.md implement phase one`
2. yes those are good behaviors
3. yes make it pass
4. yes you can move onto the next behavior for tdd
5. yes make it pass
6. yes move onto the next behavior
7. yes make it pass
8. yes go ahead with the rest of phase one

### Summary
- **Outcome:** Phase 1 of `plans/cat-finder.md` is built. The Django project (`config`) has two apps, `accounts` (empty until Phase 3) and `cats`:
  - Settings come from `.env`. Startup stops with a clear error when `DJANGO_SECRET_KEY` is blank, `DEBUG` is off unless turned on, and a blank `DATABASE_URL` means SQLite.
  - `cats/feed.py` is the one client for the county feed. It uses SODA 2.1 with a 10-second timeout and a generic User-Agent, sends the app token only when `SOCRATA_APP_TOKEN` is set, keeps the cat list in Django's cache for 10 minutes, and gives a plain-language message for every failure. A 400 or 403 is also logged.
  - `cats/mapping.py` turns a feed row into display values: name, age (with months and age group), sex, breed and coat, readable color, color families, the HTTPS PetHarbor photo, the 24Petconnect link and the arrival date. The stray `crossing` location is never read.
  - `/` shows every cat as a photo card. Photos lazy-load and fall back to a local placeholder.
  - Tailwind v4.3.5 and daisyUI 5.8.3 are built with pytailwindcss into a committed `assets/css/site.css`.
  - Every page footer shows the county's full disclaimer, copied word for word from the portal's Terms of Use (including its own spelling "WEBISTE").
  - There are custom 404 and 500 pages, and the README covers local setup.
  - 97 tests pass with the feed always faked, and Ruff passes.
- **TDD:** three behaviors were built test-first, each approved at RED and again at GREEN:
  1. the color-family keyword map, tested with all 19 color values in the live feed
  2. the plain-language messages for each feed failure, shown on Search
  3. the 10-minute cache, tested with a fake clock
- **Deviations:** None from the user. The user approved every step as proposed. Choices fixed by the color test: any tabby also counts as Brown/Tabby, cream counts as Orange, and flame point counts as Point only.
- **Sideways:**
  - The web-fetch agent would only paraphrase the county disclaimer, so the Terms of Use page was downloaded with curl and the text copied exactly.
  - Ruff's formatter also changed a Python example inside `docs/research/free-postgres-hosting.md`. That change was undone, and Markdown files are now excluded from Ruff.
  - The existing `scripts/check_api.py` failed Ruff's line-length rule. It was reformatted and given a line-length exception.
  - Code review found that one malformed feed row (for example a number where text belongs) would crash Search with a 500. It was fixed with a test. The review also found that static files aren't served with `DEBUG` off; that is left for Phase 9 (deployment), as the plan says.
  - This repo is a member of the parent `CIDM3312` uv workspace, so `uv.lock` is written outside the repo. Deployment (Phase 9) will need a lock file inside this repo.
  - Names are title-cased as the PRD says, so a name like "KJ" shows as "Kj".

## 2026-12-10 — Implementation Plan Written for Cat Finder

### Prompts
1. `/prd-to-plan` use the prd created in the previous session
2. could you combine steps 10 and 11
3. could you also combine steps three and four
4. okay if you could now update prompts.md with this session and then commit and push the saved plan to github

### Summary
- **Outcome:** `plans/cat-finder.md` was written from `prd/cat-finder.md`. Its header records the durable decisions: the `config` project with the `accounts` and `cats` apps, URL paths, the `Cat`, `SavedCat` and `Collection` models, the feed cache, session auth and paging. The plan has 9 vertical-slice phases:
  1. Project skeleton and public Search
  2. Search filters, sorting and paging
  3. Cat detail page and accounts
  4. Saving a cat and its note
  5. Collections
  6. Automatic status checks
  7. Saved-cat browsing controls
  8. Public cat API
  9. Saved-cat and collection API, and deployment
- **Deviations:**
  - The first proposal had 11 phases. The user merged the saved-cat API with deployment (old 10 and 11), then the cat detail page with accounts (old 3 and 4).
  - The user didn't answer the questions about the PRD's open items, so the recommended defaults were recorded in the plan header:
    - The saved-cat status filter shows all cats by default.
    - Saved cats sort by Date saved (newest, the default), Date saved (oldest), Name A–Z, or Arrived at shelter (newest).
    - Saved cats show 10 per page.
    - "Sign in to save" returns to the same cat.
    - The API has a single-cat read.
- **Sideways:**
  - The PRD didn't fix URL paths, so I chose them (for example `/my-collections/` and `/saved-cats/<pk>/`) and listed them in the plan header for the user to change if needed.
  - No Django code exists yet, so Phase 1 also has to create the project.

## 2026-12-10 — PRD Written for Cat Finder

### Prompts
1. `/to-prd`
2. thank you,yes.  can you log that next prompt in prompts.md please

### Summary
- **Outcome:** `prd/cat-finder.md` was written from all three design sessions and the county API research, with no new interview. It has:
  - a problem statement and a solution
  - 66 user stories, grouped by area: accounts, search, photos, cat detail, saving and collections, notes, automatic checks, saved-cat browsing, errors, API and the county disclaimer
  - implementation decisions (stack, feed client and cache, field mapping, models, save and check behaviour, pages, API)
  - out of scope and further notes
- **Deviations:** None. The user approved committing and pushing the PRD.
- **Sideways:**
  - The interviews never covered a few details, so the PRD filled them in and lists them under Further Notes to confirm during planning:
    - The saved-cat status filter shows all cats by default.
    - Saved cats sort by date saved by default.
    - Saved cats show 10 per page.
    - "Sign in to save" returns to the same cat.
    - The API has an optional single-cat read.
  - The first draft stated the status-filter default as decided and also called it undecided; this was caught and fixed before the PRD was shown.

## 2026-12-10 — Grill Me Session for Cat Finder Design

### Prompts
1. `/grill-me` the cat finder application will have the same tech stack as the gamewish application, and users should be able to search for adoptable cats at the chosen shelter by different search criteria, they will be able to save cats to collections and add notes about saved cats, there will be images of the available cats
2. 1
3. i like the first option
4. i like option one
5. i like option three
6. i like option one
7. i like thie first option
8. i like option one
9. i like option one
10. yes option two
11. i like 2
12. update prompts.md and commit and push to github

### Summary
- **Outcome:** No application code was written. Before asking anything, I read the GameWish project (`../project-two-building-with-apis`: `CLAUDE.md`, `pyproject.toml`, models, settings), the county API research and `scripts/check_api.py`, so settled decisions were not asked again. A 10-question interview decided:
  1. **Database:** SQLite locally, Neon Postgres when deployed, chosen by `DATABASE_URL` in `.env`.
  2. **Cat list:** the full list is fetched in one request and kept in Django's cache for 10 minutes, then filtered in Python.
  3. **Search filters:** age group, sex, coat, color family (Orange, Black, Gray/Blue, Brown/Tabby, White, Calico/Tortie, Point, Other; a cat can be in several) and a name box. Size is dropped.
  4. **Photos:** hotlinked to `https://petharbor.com/...` with a local fallback. Saved cats that are gone show the app's own "Adopted or no longer listed" image. No image files are stored.
  5. **Results:** sort by Newest arrivals (default), Longest at shelter, Youngest or Oldest (unknown ages last). 12 per page. Filters, sort and page live in the query string, and invalid values are ignored.
  6. **Cat detail:** a public page read from the cache, with a "View at shelter" 24Petconnect link while the cat is listed, a shelter box with the How-to-Adopt link, and Save for signed-in users. A cat that isn't listed gets a plain message.
  7. **Saved cats stay current automatically:** they are checked against the cached list whenever My collections or a saved cat's page opens. The status flips between Available and No longer listed, a "last checked" time is stored, and the stored snapshot is used when the API is down.
  8. **Models:** a shared `Cat` (snapshot and status) plus a per-user `SavedCat` (note, note-edited date, date saved), with `Collection` linked to `SavedCat` through a many-to-many relationship, mirroring GameWish.
  9. **API:** `/api/saved-cats/` and `/api/collections/` need login and are scoped to the user. A public, read-only `/api/cats/` has the same filters as Search. Saving through the API takes an `animal_id`.
  10. **Outages:** no backup list. A failed fetch shows a plain-language message on Search.
  - Recorded without asking because they follow GameWish's patterns or the county's terms: removing a saved cat asks for confirmation, deleting a collection keeps its cats, the full county disclaimer goes in the footer, and county or shelter logos are never used.
- **Deviations:** None; every answer followed the recommendation. No follow-up questions were asked.
- **Sideways:**
  - "Same tech stack as GameWish" conflicted with the earlier deployment decision: GameWish uses SQLite, but Render's free disk is wiped on restart. Question 1 resolved it.
  - The request says "add notes", but the earlier decision of one note per saved cat was kept without being re-asked.
  - The user stories from the first grill-me session still describe ZIP code search and need updating when the PRD is written.

## 2026-12-10 — Script Written for New API Provider

### Prompts
1. okay if you could prototype the ui for the website
2. `/grill-me` please write a short console python script that makes a real request to the chosen provider, the script should verify the api can be accessed befoe building the project. The script must accept user input, make a meaningful request to the external api, use credentials if the provider requires them, display selected results clearly in the console, and handle unsuccessful requests and empty results with useful messages. The script belongs to a future django project that will use uv
3. yes i like option one
4. i like option one
5. i like option two
6. i like the second one
7. i like option two with a useful message in plain language
8. i like the third optiion
9. yes you can write the script
10. okay i ran it in the powershell and it worked fine
11. can you update prompts.md and commit and push to github with the message script written for new api provider, with the proper capitalization

### Summary
- **Outcome:**
  - **UI prototype.** A clickable four-screen design canvas (a claude.ai artifact, not in the repo), using real cats from the county data with drawn placeholder photos: Search with working filters, Cat detail with a collection picker and note, My collections with status and sort filters, and Sign in with an error message. "Cat Finder" is a placeholder site name.
  - **Grill-me decisions:**
    - Project setup: a uv project now, with the script in `scripts/check_api.py`.
    - Input: age group, sex and coat, asked one at a time.
    - Credentials: an optional `SOCRATA_APP_TOKEN` from the environment or `.env`.
    - Output: one block per cat with the rewritten photo link and the listing link, at most 10 shown.
    - Errors: plain-language messages, exit code 0 on success (including no matches) and 1 on failure.
    - Code: one file of functions without `input()` or `print()`, so they can move into Django later.
  - **Script.** `pyproject.toml`, `scripts/check_api.py` and `.env.example` were added. The script was run against the live API for a normal search, a typo, an empty result, a bad token and no network, and each gave the right message and exit code. The user also ran it in PowerShell successfully.
- **Deviations:** None; every grill-me answer followed the recommendation. Option 2 for errors was chosen with an emphasis on plain-language messages.
- **Sideways:**
  - The first prototype estimate cut off the Search and Cat detail screens, so their heights were raised in a second publish.
  - `uv init` added this repo as a member of the parent `CIDM3312` uv workspace, so `uv.lock` and the virtual environment live outside the repo and the parent `pyproject.toml` gained a member line. Left as-is to match the other course projects.
  - The first script run printed "1 cat match" and "Domestic Sh"; both were fixed and re-run.
  - The prototype footer shortens the required county disclaimer with "…"; the full wording is still needed before the site is built.

## 2026-12-10 — API Provider Changed to Montgomery County, MD Open Data

### Prompts
1. can you research the montgomery county md api for the usage of thsi project
2. i would like to use this api instead, instead of searching by zipcode i would like to be able to search by age, breed, etc. and if you could note that i would have to change the link for the phots to display correctly
3. yes if you could update prompts.md with this decision and then commit and push the changes to github noting the api provider was changed due to wait on key assignment

### Summary
- **Outcome:** No application code was written. A background research agent wrote `docs/research/montgomery-county-api.md`, covering the Montgomery County, MD "Adoptable Pets" Socrata dataset (`e54u-qx42`): free, no key, public domain, refreshed every two hours, 46 cats on 2026-12-10. **Decision: the app's provider changes from RescueGroups v5 to the Montgomery County dataset, because the RescueGroups API key had still not been issued.** ZIP code + distance search is dropped, because every cat is at one shelter (MCASAC, Derwood, MD). Search now filters by age, breed (coat length), sex, size, color and name, applied in the app over a cached list. A note was added that the stored photo links (`http://www.petharbor.com/...`) return 404 and must be rewritten to `https://petharbor.com/...` to display.
- **Deviations:** Chose this dataset over waiting for a RescueGroups key, which the earlier research had recommended. Replaced the earlier ZIP + distance decision (Question 6 of the grill-me session) with attribute filters.
- **Sideways:**
  - Research found more limits: the data has no per-cat listing link, so the app must build a 24Petconnect URL whose pattern is undocumented; photos turn into a placeholder once a cat leaves; the portal terms require a fixed disclaimer on the site; and whether PetHarbor allows hotlinking its photos is unconfirmed.
  - The user stories from the grill-me session still describe ZIP search and need updating before planning.

## 2026-12-10 — Grill Me and Research Session for API Provider

### Prompts
1. `/grill-me` I would like to create an application allowing a user to search for adoptable cats in a specific area that users will be able to find cats up for adoption through an external API provider with free access sufficient to demonstrate data in such a project. Users should be able to save items (cats) to different lists and enable collections to be made for different spots to save animals as well as the ability to browse saved pets.A user must be signed in to view their saved data. A user can search and browse for adoptable cats without signing into the website. The application will provide its own api allowing listing, creating, updating, and deleting saved entries. Users can also make notes on saved adoption listings. Each adoption listing will have a link to the adoption facility holding the animal. Unsuccessful requests are responded to with a useful message explaining the issue to the user in plain language.
2. i think i will go with option one but havent officially decided yet, after the interview i will invoke the research skill to finalize my decision. do i need to decide now?
3. yes lists and collections are the same thing, a user can create many named collections to save cats to, if the user does not create collections the animal will be saved by default to a "Saved Cats" collection
4. i like option two
5. i like option three with useful messages why a request wasnt fully processed if it is unsuccessful
6. a user should search by zip code and a distance option
7. i like the "sign in to save cats" option
8. i like the third option *(correction: clarified which "sign in to save cats" option was meant)*
9. i like option one
10. yes i like the third option
11. option two
12. session login only
13. yes i know my instructor would need to be able to use the api as well
14. option three is fine
15. park it for research and keep going
16. i like the second option
17. i like the first option
18. option one
19. i like option two
20. option one
21. i like the second option with the two default
22. yes the same tech stack as my gamewish application
23. `/research` the above checklist to determind if rescuegroups is an efficient api to use for this application
24. i like your reccomendation
25. yes can you run a research pass on the free tiers please
26. if i choose option one will i need to input card details for usage of the api?
27. okay those choices are fine
28. if you could append to prompts.md the contents of this session and title it grill me and research session for api provider
29. with capitalization of course

### Summary
- **Outcome:** No application code was written. A 22-question grill-me interview produced a full design for a cat-adoption search app: Django + DRF with the GameWish stack, search by ZIP code and distance, named collections with "Saved Cats" as a view of every saved cat, one note per cat with an edited date, snapshot saves with refresh, full CRUD API for saved cats and collections with session login only, plain-language error messages, a ~10-minute search cache, and public deployment. Two research files were written (not committed): `docs/research/rescuegroups-api.md` (RescueGroups v5 confirmed as the provider; Petfinder's API shut down after 2025-12-02) and `docs/research/free-postgres-hosting.md` (Render free web service + Neon Free Postgres chosen).
- **Deviations:** Chose a deployed public site over the recommended local-ready build with a sample-data mode (sample data dropped). Chose an optional collection picker on Save over the recommended one-click save. Chose blocking duplicate saves with a message over the recommended hiding the picker for saved cats. Chose sort and status filters on saved cats over the recommended simpler list. Every other answer followed the recommendation. Follow-up questions: whether the provider had to be decided before research (deferred to research); a research pass on free database tiers; whether any service needs card details (Neon and RescueGroups don't; Render may ask for a $1 reversed verification charge, unconfirmed).
- **Sideways:**
  - The answer "sign in to save cats" matched two options, so I asked which was meant (option 3).
  - "My instructor would need to be able to use the api" reopened the hosting question and led to deployment.
  - Research overturned two earlier decisions. RescueGroups' terms require refreshing cached data at least weekly, which broke the refresh-only-on-request design (Question 4); it now adds a refresh on page view for snapshots over 7 days old and a daily GitHub Actions call. My from-memory hosting claims were also wrong or out of date: PythonAnywhere's free tier can't reach the API and lacks Python 3.14, Render free Postgres can't last 3 months, and Render no longer uses the "Starter" name.
  - Research also found that GitHub disables scheduled workflows after 60 days without repository activity (handled with a README note and a calendar reminder).
  - Petfinder's shutdown wording was confirmed only through search-index text, because its pages blocked direct fetching.
  - Several API behaviors stay unconfirmed until a key is issued.
