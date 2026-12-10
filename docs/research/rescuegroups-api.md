# RescueGroups.org v5 API: fit for the cat-adoption app, plus hosting

Researched 2026-12-10. Primary sources are linked inline and listed under [Sources](#sources). **UNCONFIRMED** marks anything not settled by a primary source.

## Verdict

**Use RescueGroups v5. It is the right API for this app, and the only viable one.** One `POST /public/animals/search/available/cats/haspic/` request returns, sorted by distance from a postal code, available cats that have photos, along with each cat's organization (name, city, state, website, Facebook, email, phone) and pictures. You can page through results up to 250 at a time, and `meta.count`/`meta.pages` give the totals ([docs][docs]). The cost is not an obstacle. RescueGroups lists no price for the API, and its Terms say "Organizations share their data with you at no cost" ([ToS][tos]). Petfinder retired its public API after 2 Dec 2025, so it is not an alternative. The real risks are elsewhere:
- **Registration duties.** A public site must register as a non-Private key with a URL and a description, and must publish a privacy policy.
- **Data duties.** Saved-cat snapshots count as cached data. They must be refreshed at least weekly and be removable per organization within one business day.
- **Platform labels.** The docs and service page still say "beta" and "Developer's Preview". Support is best-effort, and no key-approval time is stated anywhere.
- **Hosting.** PythonAnywhere free cannot reach the API without an allowlist request and tops out at Python 3.13. Render free supports 3.14, but it wipes SQLite on every spin-down, and its free Postgres is deleted after 30 + 14 days.

Request the key now, and plan to host on Render with a database that persists.

---

## 1. Access, cost, key request, Terms of Service, rate limits

### Cost
- RescueGroups' own pages show **no fee** for the API. The service page says it is "Completely free of logos or advertisements" and offers "No limitations on total requests, records per request, or the number of results" ([service page][svc]). The Terms' explanation says "Organizations share their data with you at no cost" ([ToS][tos]).
- No RescueGroups page has a line that says, word for word, "the API is free". The [pricing page][pricing] does not list the API at all. Free use is therefore **confirmed by implication**: no charge is listed anywhere, and the Terms describe the data as shared "at no cost".

### Requesting a key
- The docs say: "Request a public API key … You can request one from our website: https://rescuegroups.org/services/adoptable-pet-data-api/" ([docs][docs]). That page says: "If you'd like to receive your own API key please fill out this form" ([service page][svc]). The form is at `https://www.rescuegroups.org/?page_id=1004`.
- The form's fields could not be read, because the page fetched without the form ([form page][form]).
- The docs FAQ says: "Do I need an account with RescueGroups.org to use the public API? No, you only need a public API key." ([docs][docs])
- **Approval time: not stated** on any RescueGroups page (**UNCONFIRMED**). The Terms say "we cannot and do not provide any expectation of support response time" ([ToS][tos]).
- Keys go dormant: "Your API Key may be disabled if it is not used for 90 days" ([ToS][tos]). Keep the deployed site in use until grading is finished.

### What the Terms of Service require for a PUBLIC student project
Source: [API Terms of Service][tos] (effective November 24, 2026).

| Topic | Verbatim Terms text | What the app must do |
|---|---|---|
| Company field | "Your API key should list "Self - educational project" as your company." | Enter exactly that as the company. |
| URL / Private vs public key | "A URL is not required if your project is used only for learning and does not offer any public interface … In that case, you may list "None" as the URL, and your API key may be listed as Private." / "If your project becomes publicly accessible … you must update your API key right away: change its status from Private, and add the URL and an accurate description of your service." | The site is deployed publicly, so the key **must not be Private**. List the real deployed URL and a description of every feature: search, saving to collections, notes, refresh. |
| Accurate description | "Use of the data for any service that provides features other than those described in the API Key will be considered a violation of these terms." | Describe every feature. Update the key if features change. |
| One key per service | "If you provide more than one service you must obtain separate API Keys for each." | Use one key for this site. |
| Key secrecy | "not publishing it in public code repositories or exposing it in client-side code" | Read the key from an env var on the server only. Never commit it. |
| Data deletion | "All data and copies of the data should be deleted when the project is complete." Also: "All copies of the data, including backups … must be immediately removed if your access to the API is terminated." | Plan a teardown step that deletes saved-cat snapshots and the database. |
| Caching / refresh | "If your service caches data from the API, you shall update that data on a schedule. We recommend updating daily, but no less frequently than weekly." | Saved-cat snapshots are cached API data. Add a scheduled refresh, at least weekly. On-demand refresh alone does not meet this. |
| Per-org removal | "You shall have the ability to remove an organization's data within 1 business day on request … independent of the update schedule" | Store the org ID on each snapshot. Add an admin action or management command that purges by org. |
| Attribution of the organization | "When you publicly display an animal or other API data, you must clearly identify the organization it belongs to. Show the organization's name with each animal listing … If the organization has a website, link the name to it." | Show the shelter name on every card and detail page. Link it to `orgs.url` when that field is present. This is in addition to the facility-link fallback. |
| RescueGroups attribution | "RescueGroups.org does not require any attribution or logo … if a link or attribution is included, it should be "Powered by RescueGroups.org"" | Optional. If added, use that exact wording. |
| AI disclosure | "If your service uses API data with any artificial intelligence (AI) tool, any machine learning (ML) tool, or any large language model (LLM), you must disclose this in your API key details. This includes … sending API data to an AI model or third-party AI service for processing." | The app itself uses no AI. Note that pasting real API responses into an AI coding assistant arguably counts as sending API data to an AI service. Either avoid that and use synthetic fixtures, or disclose it (see Open questions). |
| Test vs production | "only production data should be used on production services. You are not permitted to use data you retrieve from the Test servers in publicly accessible services." | The deployed site must use the production base URL `https://api.rescuegroups.org/v5`. The docs mention a Test API but give no URL. |
| Privacy policy | "Your service must provide a privacy policy that describes how you use and share data." | Add a privacy page, since the site has user accounts. |
| Acting for orgs | "Organizations must opt in to any service you provide beyond listing their animals for adoption." | Do not collect inquiries or applications. Link out to the facility only. |
| Images | "You may use image URLs that utilize the RescueGroups.org hosting." | Hotlinking photo URLs is allowed. |

### Rate limits
- No numeric limit is published. The docs say: "Although we do not advertise specific rate limits, the API will return 429 Too Many Requests if we see an abnormal number of requests from your key." ([docs][docs])
- The Terms say: "We ask that you take steps to avoid flooding the API with requests. The API may return an HTTP Status Code of 429 if we detect that your service is flooding our system." ([ToS][tos])
- The service page's "No limitations on total requests, records per request" ([svc][svc]) conflicts with the documented page-size maximum of 250 ([docs][docs]). Trust the docs.
- The app's existing design fits these rules: a ~10-minute search cache, a 15-minute minimum between refreshes of a saved cat, and a 10-second timeout.

---

## 2. Field names, the one-request search, and paging

All names below come from the v5 docs Schema reference ([docs][docs]) and the Playground's public spec ([spec][spec]). Names are case-sensitive.

### Animal fields (`animals`)
| App need | Field | Docs description (verbatim) |
|---|---|---|
| Name | `name` | "Name" |
| Photo (no include needed) | `pictureThumbnailUrl` | "Thumbnail URL" |
| Photo count | `pictureCount` | "Number of pictures … ready-only meta value" |
| Breed | `breedString` (or `breedPrimary`, `breedSecondary`) | "Breed" / "Primary Breed" (read-only) |
| Age group | `ageGroup` | "General age". Values shown as "Baby, Young Adult, Senior". The docs appear to be missing a comma; the real values are presumably Baby, Young, Adult, Senior (**UNCONFIRMED**). |
| Age text | `ageString` | "Age (years/months)" (read-only) |
| Sex | `sex` | "Sex". Values: "Male, Female" |
| Animal's own page | `url` | "Webpage … This is a ready-only meta value." What this URL points to is not documented: it may be the org's page for the animal or a RescueGroups-hosted page (**UNCONFIRMED**). |
| Adoption pending | `isAdoptionPending` | "Adoption pending" (boolean) |
| Adopted date | `adoptedDate` | "Adopted Date" |
| Last updated | `updatedDate` | "Last updated" (read-only) |
| Distance | `distance` (sort key `animals.distance`) | Docs: "The results meta will automatically include distance attribute which is the distance from the provided postal code in the same units as your request". `distance` does not appear in the animals schema. Because of the change log line "All entity meta properties are now returned as entity attributes", it is probably `data[].attributes.distance` (**UNCONFIRMED**). |
| Status | relationship `statuses` → `statuses.name` | Status is not an attribute. `include=statuses` gives `name` ("Available", "Adopted", …) and `description`. |

### Organization fields (`orgs`, via `include=orgs`)
| App need | Field | Docs description |
|---|---|---|
| Shelter name | `name` | "Name" |
| City | `city` | "City" (`citystate` is also available: "City, State", read-only) |
| State | `state` | "State" |
| Website | `url` | "Url" |
| Adoption page (bonus) | `adoptionUrl` | "Adoption Url". Insert it into the fallback chain after the animal's own `url` and before the website. |
| Facebook | `facebookUrl` | "Facebook Url" |
| Email | `email` | "Email" |
| Phone | `phone` | "Phone" |
| Distance | `distance` | "Distance from postal code" (read-only) |

### Picture fields (`pictures`, via `include=pictures`)
| Field | Docs description |
|---|---|
| `small` | "The URL to a small sized variant (thumbnail) of the image." |
| `large` | "The URL to a large sized variant of the image." |
| `original` | "The URL to the original image." |
| `order` | "The picture order, where 1 is the first picture the organization wants to show to the public." |

The schema types these as `string`. The real payload may nest them as objects, for example `large: {url: …}` (**UNCONFIRMED**). Parse both shapes defensively. To save payload size, list cards can use `animals.pictureThumbnailUrl` and skip `pictures` altogether.

### The one search request
- **Endpoint:** `POST https://api.rescuegroups.org/v5/public/animals/search/{viewName}/`, described as "Search animals using views, plus filters and a radius in the body" ([docs][docs]).
- **Views go in the path** and are combined with AND: `available` = "statuses.name equals Available", `cats` = "species.plural equals cats", `haspic` = "animals.pictureCount greaterthan 0" ([docs][docs]). The docs' own example chains them: `views: ["available","cats","haspic"]` ([docs Playground link][docs]). The Playground joins views with `/` ([playground.js][pgjs]).
- **Query string carries** `limit`, `page`, `sort`, `include`, and `fields[type]`. The body carries only `filters`, `filterProcessing`, and `filterRadius`, wrapped in `{"data": …}`. This is how the official Playground builds requests (`return JSON.stringify({ data: data }…)` in [playground.js][pgjs]), and it matches the docs' error pointer `/data/filters/2/fieldName` ([docs][docs]).
- **Headers:** `Content-Type: application/vnd.api+json` ("The only content type supported") and `Authorization: {apikey}`. The raw key goes in that header with no "Bearer" prefix ([docs][docs]).

```http
POST /v5/public/animals/search/available/cats/haspic/?limit=24&page=1&sort=animals.distance&include=orgs,pictures,statuses&fields[animals]=name,breedString,ageGroup,sex,url,pictureThumbnailUrl,distance,updatedDate&fields[orgs]=name,city,state,url,adoptionUrl,facebookUrl,email,phone&fields[pictures]=small,large,order HTTP/1.1
Host: api.rescuegroups.org
Content-Type: application/vnd.api+json
Authorization: <API key from env var>

{
  "data": {
    "filterRadius": { "miles": 25, "postalcode": "79015" }
  }
}
```

- `filterRadius` takes ONE location (`postalcode` = "A valid US or Canadian postal code", `coordinates`, or `lat`+`lon`) and ONE distance (`miles` or `kilometers`) ([docs][docs]). For a postal code, distance is measured from the "center" of the postal code, "which is not as accurate as the two alternative methods" ([docs][docs]).
- Ascending is the default sort direction. "Each sort value must be the full field name"; to give `+` explicitly, it must be sent encoded as `%2B` ([docs][docs]).
- Including `distance` in `fields[animals]` is **UNCONFIRMED** to work. If it causes an error, leave it out of `fields`.
- Related objects come back in a top-level `included` array of `{type, id, attributes}`. Each animal's `relationships.orgs.data` / `relationships.pictures.data` give the `type`/`id` values to join on ([docs][docs]).
- Docs note: "Both views and filters … cannot be used together" in one place, and "You can use views on a POST request and provide additional filters in the POST body" in another. Views combined with `filterRadius` is the documented example, so it is safe.

### Paging
- `limit`: "The maximum limit for most endpoints is 250". "Zero (0) can be used if you want meta data only". A value that is "higher than the max limit … will result in a 400 error" ([docs][docs]). The animals spec says `limitMax: 250` ([spec][spec]).
- `page`: "The page of results to return (starting with 1)". With neither `page` nor `limit` set, "the response will be the first page of 25 results" ([docs][docs]).
- Totals arrive in `meta`: `count` ("The total number of entities that matched query"), `countReturned`, `pageReturned`, `limit`, `pages` ("The total number of pages using the current limit"), and `transactionId` ([docs][docs]).

---

## 3. Single animal, "no longer listed", and batch refresh

- **One animal:** `GET /v5/public/animals/{animals.id}?include=orgs,pictures,statuses`, described as "Get one animal by its ID" ([docs][docs]).
- **How "gone" is signaled (partly UNCONFIRMED):**
  - A generic 404 means: "Your request was processed successfully, but we didn't find the entity you were looking for. The response body will contain an empty data object." ([docs][docs])
  - The plain list endpoint `/public/animals/` covers "animals of every status, including adopted animals" ([docs][docs]). So an adopted or on-hold cat probably **still returns 200**, carrying a non-"Available" `statuses.name` (e.g., "Adopted") and possibly `adoptedDate` or `isAdoptionPending=true` (**UNCONFIRMED**).
  - Whether the single-animal GET returns non-available animals or answers 404 for them is not documented (**UNCONFIRMED**).
  - **App rule:** mark a cat "No longer listed" on a 404, on empty `data`, or when the included status `name != "Available"`. Optionally show "Adoption pending" when `isAdoptionPending` is true.
- **Several animals in one request (UNCONFIRMED):** no multi-ID GET is documented. A likely approach is `POST /v5/public/animals/search/` with no view, which removes the Available-only restriction, and this body:
  `{"data":{"filters":[{"fieldName":"animals.id","operation":"equal","criteria":["123","456"]}]}}`
  - The docs say `equal` is "also used as an "in" operation when the criteria is an array".
  - However, `fieldName` is "the name of any attribute", and `id` is not listed as an attribute. `animals.id` does appear as a sort key in a docs example.
  - **App rule:** test this once with a real key. If it fails, the scheduled refresh falls back to one GET per saved cat, throttled. Any requested ID missing from the results counts as "No longer listed".

---

## 4. Error behavior

### Documented
| Case | Documented behavior |
|---|---|
| Bad request / bad filter / limit > 250 / invalid include | `400`. Body is `{"errors":[{"status":400,"source":{"pointer":…},"title":"Invalid field","detail":"species.name is not a valid filter field"}]}`. "The error detail is generally formatted for end-user consumtion." ([docs][docs]) |
| Missing / insufficient auth | `401`: "The provided authorization was not sufficient for the request." ([docs][docs]) |
| Not found | `404` with an empty `data` object ([docs][docs]) |
| Rate limited | `429`: "We've received too many requests from your system." **No `Retry-After` header is documented** (**UNCONFIRMED** whether one is sent). |
| Server error | `500`, with `meta.transactionId` to quote to support ([docs][docs]) |

### Observed (2 unauthenticated requests, 2026-12-10 ~09:43 UTC)
Each request had no `Authorization` header, User-Agent `generic-research-client/1.0`, `Content-Type: application/vnd.api+json`, and no personal data.

1. `GET https://api.rescuegroups.org/v5/public/animals/search/available/cats/?limit=1`
2. `POST https://api.rescuegroups.org/v5/public/animals/search/available/cats/haspic/?limit=1` with body `{"data":{"filterRadius":{"miles":10,"postalcode":"00000"}}}`

Both returned the same shape:
```
HTTP/1.1 401 Unauthorized
content-type: application/vnd.api+json
x-transaction-id: CNRfpLangEIq
access-control-allow-origin: *

{"errors":[{"status":401,"source":{"header":"Authorization"},"title":"Missing authorization header","detail":"Missing authorization header - apikey authentication required"}],"meta":{"transactionId":"CNRfpLangEIq"}}
```
Request 2 shows that **auth is checked before the postal code**, so the invalid-ZIP response could not be observed without a key.

### Not determinable without a key (all UNCONFIRMED)
- **Bad/revoked key:** expected to be `401` with the same `errors[]` shape (not tested; no key was used, per the rules).
- **Invalid or unknown postal code:** not documented. It could be a `400` pointing at `/data/filterRadius/postalcode` or a `200` with `meta.count: 0`.
- **App rules:**
  - Validate `^\d{5}$` locally before calling the API.
  - Treat a `400` that mentions `filterRadius` or `postalcode` as "We couldn't find that ZIP code".
  - Treat `count: 0` as "No cats with photos within N miles".
  - Map `401` to "The pet search service is misconfigured" and log it.
  - On `429`, honor `Retry-After` if it is present; otherwise back off and show "Too many searches right now, try again in a minute".
  - Map timeouts and `5xx` to "The pet search service isn't responding", and log `transactionId`.

---

## 5. Hosting

### (a) PythonAnywhere free tier
- **Outbound HTTPS to RescueGroups: NOT allowed today.** The official list says "The following sites are allowlisted for free PythonAnywhere accounts. Paid accounts have unrestricted access." ([allowlist][pa-wl]). Searching the full list on 2026-12-10 found `api.petfinder.com` and `.petrescue.com.au`, but **no `rescuegroups.org` entry**. The pricing page describes free internet access as "Specific sites via HTTP(S) only" ([pricing][pa-price]).
- **Adding a site:** submit the Anaconda support form, choosing "Anaconda Notebooks/PythonAnywhere Allow List Request". The site needs an "official, public, documented API". Provide a link to the API documentation that shows the domain, plus the domain(s), including subdomains: `api.rescuegroups.org` with the docs URL. **No turnaround time is stated**; PythonAnywhere only says it will contact you ([allowlist help][pa-req]).
- **Python versions:** the version table tops out at **3.13** on the `innit` image (3.7–3.13). **3.14 is not listed** ([Python versions][pa-py]). Django 6 supports 3.12+, so 3.13 would work, but the project pins Python 3.14.
- **Other free limits:**
  - "1 web app with 1 web worker and 1 month expiry", "100 CPU seconds", "512 MiB of disk space" ([free features][pa-free]).
  - New free accounts no longer get scheduled tasks ([free features][pa-free]; [blog][pa-blog]), so the weekly refresh the Terms require cannot be scheduled there.
  - Direct support has ended for free accounts: "We are no longer able to offer direct support for free accounts." ([blog][pa-blog])
- **Paid** (Developer, "$10/month") gives unrestricted internet access ([pricing][pa-price]). It still lacks 3.14.

### (b) Render free
- **Spin-down:** a free web service spins down after it "goes 15 minutes without receiving any inbound traffic", and spin-up "takes about one minute". The free allowance is "750 Free instance hours" per workspace per month ([Render free][r-free]).
- **Disk is ephemeral:** "Free web services have an ephemeral filesystem." Local changes are lost on redeploys, restarts, or spin-downs, and "Free web services cannot" attach a persistent disk ([Render free][r-free]). **SQLite would lose all users, collections and notes every time the service sleeps.** It cannot be the production database on Render free.
- **Free Postgres expires:** "Free Render Postgres databases expire 30 days after creation", followed by "a grace period of 14 days to upgrade it to a paid compute plan", after which the database is deleted ([Render free][r-free]). That is shorter than most grading windows unless the database is created close to the deadline.
- **Python 3.14: supported.** The default for new services is `3.14.10`. Set the version with `.python-version` or `PYTHON_VERSION`. uv is supported when `uv.lock` is in the root ([Render Python version][r-py]).
- **Outbound access:** the free-tier docs mention no allowlist (absence of a restriction, not an explicit statement).
- **Cron jobs** for the weekly refresh: "There is a minimum monthly charge of $1 per cron job service" ([Render cron][r-cron]). The free alternatives are refreshing lazily on page views, or triggering the refresh from an external scheduler hitting a protected endpoint (**UNCONFIRMED** that this is acceptable under the Terms' "on a schedule" wording).

**Hosting recommendation:** deploy on **Render**, which has Python 3.14, uv support and open outbound HTTPS. Use a database that persists:
- Render free Postgres, created about 30 days before grading (it then expires); or
- a paid Render instance with a disk, or paid Postgres; or
- a third-party free Postgres (not researched; **UNCONFIRMED**).

Keep SQLite for local development only. Use PythonAnywhere free only if (1) RescueGroups gets allowlisted and (2) the project drops to Python 3.13.

---

## 6. Is RescueGroups v5 efficient and adequate? Alternatives and risks

**Adequate: yes. Every requirement maps to a documented field or feature.**
- Search by ZIP and radius, nearest-first sorting, available-only and has-photo filtering, and paging with totals are all documented.
- The org name, website, Facebook, email and phone cover the facility-link fallback chain. `orgs.adoptionUrl` is a bonus link.

**Efficient: yes.**
- One request per search page fetches animal, org and photo data together. Sparse `fields[...]` keeps payloads small, and `pictureThumbnailUrl` can stand in for the `pictures` include.
- gzip is enabled ("Compression (gzip) has been enabled on the API server", [docs change log][docs]).
- Pages can be up to 250, and `limit=0` returns the count alone.

### Alternatives
| Option | Status |
|---|---|
| **Petfinder API** | **Shut down.** Petfinder's help center says the Petfinder API will be decommissioned after 12/2/2025 and recommends the Custom Pet List Widget instead; the "Welcome to the New Petfinder Pro" article lists the API among retired legacy features ([PF maintenance][pf-maint], [PF Pro][pf-pro]). These pages render with JavaScript and could not be fetched directly (petfinder.com/developers returned 403). The wording was confirmed from search-index text of the petfinder.com pages, so treat the exact quote as **UNCONFIRMED** even though the source domain is primary. |
| **Petfinder Custom Pet List widget** | An embeddable widget, not an API ([widget][pf-widget]). It cannot feed Django models or saved collections. |
| **Adopt-a-Pet** | Only a partner API at `partner-apis.adoptapet.com` was found, with no public sign-up (**UNCONFIRMED**; [partner docs][aap]). Not usable. |
| **Scraping** | Unreliable, and likely against the sites' terms. Rejected. |

No other free, public, documented API for adoptable-cat search by area was found. RescueGroups is effectively the only option.

### Blocking risks and mitigations
| Risk | Evidence | What the app should do |
|---|---|---|
| "Beta" / "Developer's Preview" label | The change log speaks of the "beta of our v5 API" ([docs][docs]); the service page says "Developer's Preview of our latest API" ([svc][svc]) | Put all API code behind one service module (`rescuegroups.py`) with fixture-based tests, so schema drift means fixing one place. Parse defensively, since null fields are omitted ("If an attribute … is null, that element will no longer be returned"). |
| Key approval time unknown | Not stated; "no expectation of support response time" ([ToS][tos]) | **Request the key immediately.** Build against recorded/synthetic fixtures behind a `RESCUEGROUPS_API_KEY`-missing fallback, so development isn't blocked. |
| Key registration accuracy | A public site must be non-Private, with a URL and an accurate description ([ToS][tos]) | Register after the deploy URL is known, or update the key right away when it is. Describe every feature, and include a privacy policy page. |
| Cache/refresh duties | Refresh at least weekly; remove an org's data within 1 business day ([ToS][tos]) | Weekly refresh job (management command), store `org_id` on snapshots, and a purge-by-org command. |
| Key dormancy | Disabled after 90 days unused ([ToS][tos]) | Keep the site used until grading ends. Know the reactivation path (email support with the expired key). |
| Unknown error shapes (bad ZIP, 429) | Not documented | Validate ZIPs locally; map 400, 401, 429 and 5xx to plain messages; log `transactionId`. |
| Best-effort availability | "provides the API as best-effort" ([ToS][tos]) | Rely on the 10 s timeout, the cached results, and the plain-language failure messages already in scope. |
| Hosting | See §5 | Render with persistent Postgres; never SQLite on Render free. |

---

## Open questions
Ask RescueGroups support (support@rescuegroups.org, or the [apidev Google Group][group]):
1. What is the typical key-approval time? What fields does the request form ask for?
2. For a publicly deployed class project: is "Self - educational project" plus a public (non-Private) status and the URL right? Must the key be updated when the URL changes from a temporary host?
3. Does pasting sample API responses into an AI coding assistant during development need an AI disclosure on the key?
4. Does `GET /public/animals/{id}` return adopted or hold animals with their status, or a 404? What does a deleted listing return?
5. Is `animals.id` (with an array criteria) a valid filter field for batch refresh?
6. What does an invalid or unknown US postal code in `filterRadius` return?
7. Is `Retry-After` sent with 429? What is the practical request ceiling?
8. Where is `distance` returned in animal search results, and can it be requested in `fields[animals]`?
9. Are picture `small`/`large`/`original` plain URL strings or objects?
10. What is the semantics of `animals.url` ("Webpage")? Is it the org's own adoption page or a RescueGroups page?
11. Does "update that data on a schedule" accept refresh-on-view plus weekly refresh only for saved cats?

Ask PythonAnywhere (only if that host is chosen): turnaround for an allowlist request for `api.rescuegroups.org`, and the plans for Python 3.14.

---

## Sources
- [docs]: https://api.rescuegroups.org/v5/public/docs (RescueGroups v5 public docs: Start Here, Rate limits, Query parameters, Paging, Views, Filters, Radius searches, Responses, Error messages, Endpoint reference, Schema reference, Change Log)
- [spec]: https://api.rescuegroups.org/v5/playground/spec.php?base=public (official Playground spec: animals `limitMax: 250`, includes and include fields)
- [pgjs]: https://api.rescuegroups.org/v5/playground/playground.js (official Playground request builder: `{data: …}` body; views joined in the path; sort, include and fields in the query string)
- Playground UI: https://api.rescuegroups.org/v5/playground/
- [tos]: https://rescuegroups.org/api-terms-of-service/ (API Terms of Service, effective November 24, 2026)
- [svc]: https://rescuegroups.org/services/adoptable-pet-data-api/ (Adoptable Pet Data API service page)
- [form]: https://www.rescuegroups.org/?page_id=1004 (Request an API Key)
- [pricing]: https://rescuegroups.org/services/service-pricing
- [group]: https://groups.google.com/a/rescuegroups.org/forum/#!forum/apidev
- Direct API probes (unauthenticated, 2026-12-10): https://api.rescuegroups.org/v5/public/animals/search/available/cats/ and .../available/cats/haspic/
- [pa-wl]: https://www.pythonanywhere.com/whitelist/
- [pa-req]: https://help.pythonanywhere.com/pages/RequestingAllowlistAdditions/
- [pa-py]: https://help.pythonanywhere.com/pages/PythonVersions/
- [pa-free]: https://help.pythonanywhere.com/pages/FreeAccountsFeatures/
- [pa-price]: https://www.pythonanywhere.com/pricing/
- [pa-blog]: https://blog.pythonanywhere.com/221/
- [r-free]: https://render.com/docs/free
- [r-py]: https://render.com/docs/python-version
- [r-cron]: https://render.com/docs/cronjobs
- [pf-maint]: https://help.petfinder.com/s/article/Petfinder-Site-Upgrade-and-Maintenance-December-2025
- [pf-pro]: https://help.petfinder.com/hc/s/article/Welcome-to-the-New-Petfinder-Pro
- [pf-widget]: https://www.petfinder.com/tools-widgets/custom-pet-list/getting-started/
- [aap]: https://partner-apis.adoptapet.com/api/collections/2253549/RznHHwtr (secondary/partner; not verified)

[docs]: https://api.rescuegroups.org/v5/public/docs
[spec]: https://api.rescuegroups.org/v5/playground/spec.php?base=public
[pgjs]: https://api.rescuegroups.org/v5/playground/playground.js
[tos]: https://rescuegroups.org/api-terms-of-service/
[svc]: https://rescuegroups.org/services/adoptable-pet-data-api/
[form]: https://www.rescuegroups.org/?page_id=1004
[pricing]: https://rescuegroups.org/services/service-pricing
[group]: https://groups.google.com/a/rescuegroups.org/forum/#!forum/apidev
[pa-wl]: https://www.pythonanywhere.com/whitelist/
[pa-req]: https://help.pythonanywhere.com/pages/RequestingAllowlistAdditions/
[pa-py]: https://help.pythonanywhere.com/pages/PythonVersions/
[pa-free]: https://help.pythonanywhere.com/pages/FreeAccountsFeatures/
[pa-price]: https://www.pythonanywhere.com/pricing/
[pa-blog]: https://blog.pythonanywhere.com/221/
[r-free]: https://render.com/docs/free
[r-py]: https://render.com/docs/python-version
[r-cron]: https://render.com/docs/cronjobs
[pf-maint]: https://help.petfinder.com/s/article/Petfinder-Site-Upgrade-and-Maintenance-December-2025
[pf-pro]: https://help.petfinder.com/hc/s/article/Welcome-to-the-New-Petfinder-Pro
[pf-widget]: https://www.petfinder.com/tools-widgets/custom-pet-list/getting-started/
[aap]: https://partner-apis.adoptapet.com/api/collections/2253549/RznHHwtr
