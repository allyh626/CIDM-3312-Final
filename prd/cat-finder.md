# PRD: Cat Finder (adoptable cats at the Montgomery County, MD shelter)

## Problem Statement

I want to adopt a cat from the Montgomery County Animal Services and Adoption Center (MCASAC) in Derwood, MD, but the shelter's own listing is hard to use when I'm comparing cats:

- I can't easily narrow the list to the kind of cat I want, such as a young orange longhair or a female senior.
- I can't keep a shortlist. I lose track of the cats I liked and why I liked them.
- I want to group cats in my own way (for example "Kittens to visit Saturday" or "Good with kids?") and write notes after a visit or a phone call.
- Cats are adopted quickly and disappear from the listing without warning, so I don't know whether a cat I liked is still there.
- When a website fails, I usually get a confusing error instead of a plain explanation.

## Solution

Cat Finder is a Django web app built on the county's public "Adoptable Pets" open-data feed.

1. **Anyone can search** the shelter's adoptable cats without an account:
   - Filters for age group, sex, coat length, color family and name.
   - Sort by newest arrivals, longest at the shelter, youngest or oldest.
   - Each result shows the cat's photo.
2. **Anyone can open a cat's page:** photos and details, a link to the cat's page on the shelter's listing site, and the shelter's address, phone number and how-to-adopt link.
3. **Signed-in users can save cats:**
   - Save any listed cat, optionally into one or more of their own named collections.
   - "Saved Cats" always shows every saved cat.
   - Each saved cat has one note, with the date it was last edited.
4. **Saved cats stay current on their own.** Whenever a user looks at their saved cats, the app checks them against the shelter's current list:
   - Cats still listed are updated and marked **Available**.
   - Cats that have left are marked **No longer listed**, and their last-known details are kept.
5. **Errors are explained in plain language.** If the shelter's feed is down, Search says so clearly and saved cats still show their stored details.
6. **A JSON API** lets a signed-in user manage their saved cats and collections, and lets anyone search the cats, using the same rules as the pages.

The instructor runs the site from the GitHub repository on their own machine, and can use both the pages and the API there.

## User Stories

### Accounts and access

1. As a visitor, I want to search and browse adoptable cats without creating an account, so that I can look around before committing.
2. As a visitor, I want to create an account with a username and password, so that I can save cats.
3. As a new user, I want to be signed in right after signing up, so that I can start saving immediately.
4. As a user, I want to sign in and sign out, so that my saved cats, collections and notes are private to me.
5. As a visitor viewing a cat, I want a "Sign in to save" button that brings me back to the same cat after I sign in, so that I don't lose my place.
6. As a visitor, I want to be sent to the sign-in page when I open My collections or any saved-cat page, so that it's clear those need an account.
7. As a user, I want to be unable to see, edit or delete another user's saved cats or collections, so that my data stays private. Attempts should behave as "not found".

### Searching for cats

8. As a visitor, I want to see all of the shelter's adoptable cats as photo cards, so that I can browse at a glance.
9. As a visitor, I want each card to show the cat's photo, name, age, sex and coat, so that I can judge it quickly.
10. As a visitor, I want to filter by age group (Kitten under 1, Young 1–2, Adult 3–9, Senior 10+), so that I find cats at the life stage I want.
11. As a visitor, I want to filter by sex (Female or Male), with spayed females counted as Female and neutered males as Male, so that the filter matches what I mean.
12. As a visitor, I want to filter by coat (Shorthair, Medium hair, Longhair), so that I can find the coat I prefer.
13. As a visitor, I want to filter by color family (Orange, Black, Gray/Blue, Tabby, White, Calico/Tortie, Point, Other), so that I don't have to guess the shelter's abbreviations. Tabby includes tabbies of every color (brown, gray, orange and so on).
14. As a visitor, I want a cat with mixed colors (for example brown tabby and white) to appear under each of its color families, so that I don't miss it.
15. As a visitor, I want to search by name, ignoring case and the shelter's "*" marker, so that I can find a cat I heard about.
16. As a visitor, I want to combine filters, so that I can narrow the list to exactly the cats I want.
17. As a visitor, I want to sort by Newest arrivals (default), Longest at shelter, Youngest or Oldest, so that I can see the list the way I need, for example to find cats that have waited longest.
18. As a visitor, I want cats whose age is unknown to appear last when sorting by age, so that they don't confuse the order.
19. As a visitor, I want results split into pages of 24, with page controls and a "Showing X–Y of Z" count, so that long result lists stay manageable.
20. As a visitor, I want my filters, sort and page kept in the address, so that I can bookmark or share a search and come back to it.
21. As a visitor, I want an invalid value in the address to be ignored instead of causing an error, so that a mistyped link still works.
22. As a visitor, I want a helpful message and a "Clear filters" option when nothing matches, so that I can recover from over-filtering.
23. As a signed-in user, I want cards for cats I've already saved to show "Saved", so that I can tell them apart.

### Photos

24. As a visitor, I want every cat to show its photo from the shelter, so that I can see what the cat looks like.
25. As a visitor, I want a friendly placeholder when a photo fails to load, so that the page never shows a broken image.
26. As a user, I want a saved cat that has left the shelter to show an "Adopted or no longer listed" image, so that the change is obvious.

### Cat detail

27. As a visitor, I want a page for each cat showing its photo, name, age, age group, sex, breed and coat, color, and the date it arrived at the shelter, so that I know everything the shelter has published.
28. As a visitor, I want a "View at shelter" link to the cat's page on the shelter's listing site, so that I can see the shelter's own details, such as weight and description.
29. As a visitor, I want a shelter box with the shelter's name, address, phone number and a link to its how-to-adopt page, so that I know how to adopt the cat.
30. As a visitor, I want a plain message ("This cat is no longer listed at the shelter. It may have been adopted.") and a link back to Search when I open a cat that's gone, so that an old link doesn't confuse me.
31. As a signed-in user who saved a cat that's now gone, I want that message to link to my saved copy, so that I can still see my notes.

### Saving cats and collections

32. As a user, I want to save a cat from its detail page, so that I can keep a shortlist.
33. As a user, I want to optionally choose one or more of my collections when saving, so that the cat is organized right away. Choosing none is fine.
34. As a user, I want a confirmation message with a link to the saved cat after saving, so that I know it worked.
35. As a user, I want a cat I've already saved to show "Already saved" with a link to my saved copy instead of a Save form, so that I don't save duplicates.
36. As a user, I want a clear message if I somehow try to save a cat I've already saved (for example from an old tab), so that I understand why nothing new was added.
37. As a user, I want a clear message if I try to save a cat that has just left the shelter, so that I understand why it couldn't be saved.
38. As a user, I want "Saved Cats" to always list every cat I've saved, whatever collections it's in, so that nothing is ever lost.
39. As a user, I want to create, rename and delete my own named collections, so that I can group cats my way.
40. As a user, I want collection names to be unique within my account, ignoring capital letters, so that I don't create confusing duplicates.
41. As a user, I want to add a saved cat to several collections, or none, and change that later, so that one cat can belong to many groups.
42. As a user, I want deleting a collection to leave its cats saved, so that tidying up never loses a cat.
43. As a user, I want to remove a cat from my saved cats after a confirmation step warning that its note and collection links will be lost, so that I don't delete by accident.

### Notes

44. As a user, I want to write and edit one note on each saved cat, so that I remember why I liked it or what the shelter told me.
45. As a user, I want to see when the note was last edited, so that I know how current it is.

### Keeping saved cats current

46. As a user, I want each saved cat to show the details from when I saved it (name, age, photo and so on), so that it still makes sense after the cat leaves the shelter.
47. As a user, I want my saved cats checked against the shelter's current list whenever I open My collections or a saved cat's page, without pressing a button, so that statuses are always up to date.
48. As a user, I want each saved cat marked **Available** or **No longer listed**, so that I know which cats I can still adopt.
49. As a user, I want a saved cat that comes back to the shelter under the same ID to show Available again, so that I don't miss it.
50. As a user, I want to see when each saved cat was last checked, so that I know how fresh its status is.
51. As a user, I want my saved cats to show their stored details with a message such as "Couldn't check the shelter just now" when the shelter's feed is down, so that I can still use my list.

### Browsing saved cats

52. As a user, I want to view my saved cats as "Saved Cats" (all of them) or one collection at a time, so that I can focus.
53. As a user, I want to filter saved cats by status (Available or No longer listed), so that I can hide cats I can no longer adopt.
54. As a user, I want to sort my saved cats, so that I can view them the way I need.
55. As a user, I want my saved-cat lists split into pages, with my filters and sort kept when I change pages or come back from a cat's page, so that I don't have to set them again.

### Errors and outages

56. As a visitor, I want a plain-language message on Search when the shelter's feed can't be reached, is busy or fails, so that I know to try again later.
57. As a user, I want my saved cats, collections and notes to keep working when the shelter's feed is down, so that my own data is always available.
58. As a visitor, I never want to see a raw error or stack trace, so that the app feels reliable.

### API

59. As any API client, I want a public, read-only cat search endpoint with the same filters, sort and paging as the Search page, so that I can find cats and their animal IDs without the website.
60. As an API client using my signed-in session, I want to list my saved cats with the same status and collection filters and sort as the pages, so that the API matches the app.
61. As an API client, I want to save a cat by sending only its animal ID (plus optional collections and note), so that the server fills in trusted details from the shelter's feed.
62. As an API client, I want to read, update (note and collections) and delete my saved cats, so that I can manage them without the pages.
63. As an API client, I want to create, read, rename and delete my collections, so that I can organize cats through the API.
64. As an API client, I want a 503 response with a readable "detail" message when the shelter's feed is down, and validation errors that name the invalid field (for example a cat that's already saved or no longer listed), so that I can handle failures.
65. As the instructor, I want to run the site from the repository and use its browsable API with a normal account, so that I can test every endpoint.

### Data source terms

66. As a visitor, I want the county's required data disclaimer shown on every page, so that I know where the data comes from and that it may change.

## Implementation Decisions

### Stack

- **The same stack as GameWish:**
  - Python 3.14, dependencies managed with uv.
  - Django with server-rendered templates, plus Django REST Framework for a JSON API under `/api/`.
  - Tailwind CSS v4 + daisyUI 5, built locally with the standalone CLI through pytailwindcss. No CDN and no Node toolchain.
  - Settings come from `.env` via python-dotenv, with a committed example file that has blank values. The secret key is required: startup fails with a clear error when it is missing.
  - Dates are stored in UTC and shown in US Central time.
  - pytest + pytest-django, with `responses` faking every call to the county feed. Tests never call the real feed.
  - Ruff for linting and formatting (rules E, F, I, B, UP, DJ; line length 100).
- **Database:** SQLite. A `DATABASE_URL` setting can point at Postgres instead (blank means SQLite), which adds a URL-parsing package and a Postgres driver. The models use nothing that only works in one database.
- **Running it:** the instructor clones the repository and runs it locally, following the README. Public hosting was dropped (see Further Notes). The optional Render and Neon setup stays in the repository for a later deploy.

### Architecture

- One Django project (settings package named "config") with two apps:
  - **accounts:** sign-up. Sign-in and sign-out use Django's built-in auth views.
  - **cats:** the feed client, the cached cat list, filtering, models, page views, the API, templates and tests.
- **Shared logic.** Pages and the API share one set of functions, and views and viewsets stay thin. These functions:
  - fetch and cache the cat list
  - turn a feed row into display values
  - filter and sort search results
  - check saved cats against the list
  - save a cat
  - filter saved cats
- **Authentication and access:**
  - Search, cat detail and the public cat API need no account. Everything about saved cats and collections requires sign-in.
  - Pages and API both use Django session authentication, with the CSRF header on API writes.
  - Every saved-cat and collection queryset is limited to the requesting user, so another user's record returns 404.

### The county feed

- The source is the Montgomery County, MD "Adoptable Pets" Socrata dataset, read through SODA 2.1. The SODA3 endpoint must not be used without a token, because it refuses anonymous requests.
- **One request for everything:** a single request returns every cat (species filtered to CAT, about 50 rows), with only the needed columns, ordered by arrival date. There is no paging against the feed.
- **Outgoing requests:**
  - HTTPS, a 10-second timeout and a generic app User-Agent.
  - An optional app token comes from `SOCRATA_APP_TOKEN` and is sent as a header only when it is set, because an invalid token is rejected where no token would work.
- **Reused code:** the request, error-message and mapping helpers from the existing API-check script move into the app's service layer. There is one HTTP client and one plain-language error type.
- **Caching:**
  - The full cat list is kept in Django's cache for 10 minutes. Search, cat detail, the public API, saving and saved-cat checks all read from it.
  - The first use after the cache expires fetches the list again.
  - There is no backup copy: a failed fetch is an error for that request.
- **Mapping a feed row for display:**
  - **Name:** the leading `*` is stripped and the name is title-cased. "Unnamed" is used when blank.
  - **Age:** shown as the feed's text, made readable. Parsed into months for the age group and age sorts. Unknown ages have no group and sort last.
  - **Sex:** codes become labels. N is Male (neutered), S is Female (spayed), and M, F and U become Male, Female and Unknown. The Male filter matches M and N; the Female filter matches F and S.
  - **Coat:** the breed codes for domestic short, medium and long hair become Shorthair, Medium hair and Longhair.
  - **Color family:** a keyword map over the color text assigns each cat one or more families from Orange, Black, Gray/Blue, Tabby, White, Calico/Tortie and Point. Every tabby is in Tabby as well as its color's family (a gray tabby is Gray/Blue and Tabby). A solid brown cat is not a tabby. Cats that match none are "Other". The map is a small pure function, tested with real color values from the feed.
  - **Photo:** the stored `http://www.petharbor.com/...` link is rewritten to `https://petharbor.com/...` in one place, during mapping. The stored form returns 404.
  - **Listing link:** built from the animal ID as the 24Petconnect details URL. This URL pattern is undocumented.
  - The stray "crossing" location is never shown.
- **Errors become plain-language messages:**
  - A timeout or connection failure says the shelter's listing service couldn't be reached.
  - A 429 says it is busy, try again in a minute.
  - A 403 is a configuration problem shown as "temporarily unavailable".
  - A 400 is an app bug: it is logged, and the user sees a generic "something went wrong with our search".
  - A 404 or 5xx says the service isn't available right now.
  - A response that isn't a list is treated as unavailable.

### Search page

- Filters: age group, sex, coat, color family and a name text box (contains, case-insensitive, ignoring `*`). All filters combine.
- **There is no size filter.**
- Sorts:
  - Newest arrivals (default): arrival date, newest first.
  - Longest at shelter: arrival date, oldest first.
  - Youngest and Oldest: by parsed age, with unknown ages last.
  - Every sort ends with the animal ID so pages are stable.
- 24 cards per page, using Django's paginator over the filtered list. An out-of-range page clamps to a valid one.
- Filters, sort and page live in the query string. Invalid values are ignored, never errors.
- **Shown when:**
  - Signed-in users see a "Saved" marker on cats they have already saved.
  - Nothing matches: a helpful message with "Clear filters".
  - The feed failed: a plain-language message and no results.

### Cat detail page

- The URL contains the animal ID. The page is public and reads from the cached list.
- **When the cat is listed, the page shows:**
  - The photo (lazy-loaded, with a local fallback image if it fails), mapped details and the arrival date.
  - A "View at shelter" link to 24Petconnect.
  - A shelter box: MCASAC's name, 7315 Muncaster Mill Road, Derwood, MD 20855, 240-773-5900, and the county's How-to-Adopt page, which never breaks.
- **Saving on this page:**
  - Visitors: a "Sign in to save" button that returns to this page after sign-in.
  - Signed-in users: a Save form with an optional multi-select of their collections.
  - When already saved: "Already saved" with a link to the saved copy.
- **When the cat is not in the list:** a plain "no longer listed" message, a link back to Search, and, for a user who saved it, a link to their saved copy. No 24Petconnect link is shown, because that page errors for cats that are gone.

### Data model

- **Cat:** one row per cat, shared by every user who saves it. Created the first time anyone saves the cat.
  - Unique animal ID.
  - Snapshot fields: name, age text, sex, breed, color, photo URL, arrival date.
  - Status: Available or No longer listed.
  - Last-checked time.
- **SavedCat:** one user's record of one cat.
  - User, cat, note (one text field, may be blank, stored as an empty string), note-edited time (set only when the note changes), date saved.
  - Unique per user and cat.
  - Its link to Cat is protected: a Cat that saved cats still reference can't be deleted.
- **Collection:** user, name, and a many-to-many link to SavedCat.
  - Name unique per user, ignoring case, enforced by a database constraint. The page form and the API serializer both check it, because neither has a user field.
  - The collection picker on pages offers only the user's own collections.
- **"Saved Cats" is not a Collection row.** It is a view of all of the user's saved cats, so it can't be renamed or deleted.
- **Deletion:**
  - Deleting a user deletes their saved cats and collections.
  - Deleting a saved cat removes only it, its note and its collection links.
  - Deleting a collection removes only it and its links.
  - Cats nobody has saved anymore are kept.

### Saving and checking behaviour

- **Saving a cat:**
  1. Look the animal ID up in the cached list. If it isn't there, refuse with a "no longer listed" message.
  2. Refuse with a clear message if the user has already saved it.
  3. Get or create the Cat and refresh its snapshot from the list.
  4. Create the SavedCat and add any chosen collections.
- **Automatic checks:** opening My collections, a collection, or a saved cat's page runs a check of that user's saved cats against the cached list. There is no manual refresh button.
  - Listed cats: snapshot fields updated, status Available, last-checked time set.
  - Missing cats: status No longer listed, last-checked time set. The snapshot is kept, so the cat's details still show.
  - A cat that reappears under the same ID flips back to Available.
  - If the feed fails, nothing changes and the page shows the stored snapshots with a "Couldn't check the shelter just now" message.
- A cat that is No longer listed shows the app's own "Adopted or no longer listed" image instead of the hotlinked photo.
- There are no scheduled jobs, background workers or management commands for checking.

### My collections pages

- "Saved Cats" (all saved cats) plus one view per collection, with pages to create, rename and delete collections. Deleting asks for confirmation.
- Saved-cat lists:
  - Filter by status, default all.
  - Sort with a date-saved, newest-first default.
  - 10 per page, as in GameWish, with an out-of-range page clamping to a valid one.
  - Invalid query values are ignored.
  - The last query string is remembered in the session, so returning from a saved cat's page restores the same filters and page.
- **The saved-cat page** shows the snapshot, status, last-checked time, the note with its edited date, the collection checkboxes, a link to the public cat page while the cat is listed, and a Remove action with a confirmation step.

### API

- **Public:**
  - Read-only cat search: the same filters, sort and 24-per-page paging as the Search page, from the same filtering function. Each result includes its animal ID.
  - Optionally, a single-cat read by animal ID.
- **Signed-in only, scoped to the user:**
  - **Saved cats:** list (status and collection filters, sort), create by animal ID with optional collections and note, read, update (note and collections; only the fields sent are saved), delete.
  - **Collections:** list, create, read, rename, delete.
  - **Errors:**
    - Duplicate save: a 400 on the animal ID field with a plain message.
    - Cat no longer listed: a 400 on the animal ID field.
    - Duplicate collection name: a 400 on the name field.
    - Feed failure: a 503 with a plain-language `detail`.
- Saved-cat and collection lists are 10 per page, and a bad page clamps, as in GameWish.
- Reading a saved cat through the API runs the same automatic check as the pages.

### Layout and terms

- Every page footer shows the county's full required disclaimer, quoted exactly from the portal's Terms of Use.
- The county seal and the MCASAC logo are never used, and the site never suggests county endorsement.
- "Cat Finder" is a working site name.

## Out of Scope

- Any shelter other than MCASAC, any species other than cats, and ZIP code or distance search.
- A size filter.
- Copying or storing photo files. Photos are always hotlinked.
- A backup copy of the cat list for outages.
- Manual refresh buttons, refresh rate limits, scheduled jobs, background workers and the GitHub Actions refresh from the RescueGroups plan.
- Explaining why a cat left the shelter (adopted, transferred, euthanized) from the county's Outcome dataset. Users see only "No longer listed".
- More than one note per saved cat, and note history.
- Email alerts, adoption applications, holds or any contact with the shelter through the app.
- Token or API-key authentication for the API. Session login only.
- Password reset, email verification and social login.
- Sharing collections between users.
- Public hosting. The site is run locally from the repository.

## Further Notes

- **The provider changed after the first design session.** RescueGroups v5 was replaced by the county dataset because the RescueGroups API key was never issued. User stories from that session that mention ZIP code search are replaced by this PRD.
- **Unconfirmed risks** (from `docs/research/montgomery-county-api.md`):
  - The 24Petconnect per-cat link is undocumented and could change. The shelter box still satisfies the facility-link requirement if it breaks.
  - It is unconfirmed whether PetHarbor allows other sites to embed its photos.
  - SODA 2.1 has no announced retirement date.
  - Render's shared outgoing IP may hit the anonymous rate limit. Creating a free app token fixes this.
  - Exact shelter hours weren't found, so the site doesn't show them.
- **Disclaimer:** the prototype footer shortens the disclaimer with "…". The full text must be copied from the county's Terms of Use before launch.
- **Hosting dropped (2026-12-11):** the first design deployed the site on a Render free web service with Neon Free Postgres, so the instructor could use it by link. After Phase 9 was built, it was decided that the instructor runs the app from the GitHub repository instead, so no hosting accounts are needed. A fresh clone was checked: `uv sync`, `migrate` and the full test suite all work. The Render and Neon files (`render.yaml`, `requirements.txt`, `.python-version` and the production settings) were kept, so the site can still be deployed later. Render's free disk is wiped on restart, which is why a deploy would use Neon.
- **Filled in for this PRD, not decided in the interviews:**
  - The status filter defaulting to all, and date saved (newest first) as the default sort. Any other saved-cat sort options still need choosing.
  - 10 per page for saved cats, the "Sign in to save" return-to-page behaviour, and the optional single-cat API read.
  - Confirm or change these during planning.
- **Reference:** the GameWish project is the pattern for models, the "only my own rows" querysets, collections, paging, the remembered query string, the API error handler and tests.
