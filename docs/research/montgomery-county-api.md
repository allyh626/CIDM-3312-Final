# Montgomery County, MD "Adoptable Pets" open-data API: deep dive for the cat-adoption app

Researched 2026-12-10. Primary sources are linked inline and listed under [Sources](#sources). **UNCONFIRMED** marks anything not settled by a primary source. Every query result below was observed live with `curl` on 2026-12-10 (around 18:00 UTC) using a generic User-Agent and no app token. Companion to [alternative-adoption-apis.md](alternative-adoption-apis.md), where this dataset is cited as [mc], and [rescuegroups-api.md](rescuegroups-api.md).

## Decision (2026-12-10)

**The app uses this dataset as its cat source in place of RescueGroups.**
- **No ZIP + distance search.** Every cat is at one shelter, so distance adds nothing. Users filter by **age, breed, sex, size and color**, plus a name search instead (see [§10 Search filters](#search-filters)).
- **Photo links must be rewritten before they are shown.** The stored `url.url` value (`http://www.petharbor.com/...`) returns 404. Replace the host so the link starts with `https://petharbor.com/...`, and the same photo loads. Do this in one place, when an API row is mapped to the Cat model (see [§7](#7-photo-urls)).

## Verdict

**The dataset is a workable fallback: free, no key, CORS-enabled, public domain, and refreshed every two hours. Its limits are hard ones, though: one shelter, no listing link and no coordinates in the data.**
- **One request covers the job.** `GET https://data.montgomerycountymd.gov/resource/e54u-qx42.json?animaltype=CAT` returns every adoptable cat. That was **46 cats out of 105 animals** on 2026-12-10, so paging is barely needed ([metadata][meta], live query).
- **It is a full snapshot, replaced each refresh.** Every row has the same `:created_at` (`2026-12-10T17:00:47.124Z`), so the table is reloaded wholesale. Adopted animals simply **disappear**. A saved cat is "no longer listed" when `?animalid=<id>` returns `[]`.
- **`animalid` is the stable key** (for example `A542376`). It is the shelter's lifetime animal number, so it can come back: one animal ID appears in three separate stays in the county's Outcome dataset ([outcome][outcome]).
- **The data has no listing URL and no coordinates.** The `url` column holds a **photo** URL, not a page. A per-animal page exists on 24Petconnect (the vendor's site that the county embeds), and the app has to build that link itself. Shelter address, phone and website come from the county site. Lat/long comes from the Census geocoder.
- **The photo URLs as stored are broken.** `http://www.petharbor.com/...` returns **404**. Swap the host to `https://petharbor.com/...` and the same URL returns a 200 JPEG. Once the cat leaves, the photo URL redirects to a generic "no picture" image, so **store a copy of the photo or a placeholder with the snapshot**.
- **The terms require a fixed disclaimer** to be shown on the site. There is no fee and nothing to sign ([terms][terms]).
- **Do not use SODA3 (`/api/v3/...`) without a token.** It returns `403 authentication_required`. Stay on SODA 2.1 `/resource/...`, which works anonymously.

---

## 1. Datasets and endpoints

| What | ID | Type | Use for the app? |
|---|---|---|---|
| **Adoptable Pets** | `e54u-qx42` | dataset (live list) | **Yes: the source** |
| Adoptable Cats | `s5gi-izpu` | filtered view of `e54u-qx42` | Optional: returns only `CAT` (46 rows) |
| Adoptable Dogs / Birds / Other | `r7xu-imiw`, `dub7-k6n2`, `mxy4-2p9j` | filtered views | No |
| OAS - Animal Outcome | `e2zi-m2b7` | dataset (history) | Optional: explains *why* a saved cat vanished |
| OAS - Animal Intake | `kme5-zqck` | dataset (history) | No |
| OAS - Animal Impound / Shelter Pathway / Live Release Rate / Wildlife Intake | `6nf9-ewgt`, `hsz7-ef2y`, `hff6-v6rg`, `iy6k-5g2a` | datasets (history/statistics) | No |

Source: the portal catalog API, `https://data.montgomerycountymd.gov/api/catalog/v1?domains=data.montgomerycountymd.gov&q=animal` ([catalog][catalog]).

**Endpoints for `e54u-qx42`:**
- Dataset page: `https://data.montgomerycountymd.gov/d/e54u-qx42` ([dataset][mc])
- Metadata: `https://data.montgomerycountymd.gov/api/views/e54u-qx42.json` ([metadata][meta])
- **SODA 2.1 (use this):** `https://data.montgomerycountymd.gov/resource/e54u-qx42.json` (also `.csv` and `.geojson`, which both return 200)
- SODA3: `POST https://data.montgomerycountymd.gov/api/v3/views/e54u-qx42/query.json` with body `{"query":"SELECT ..."}`. Per Tyler, "Query requests must be either authenticated by a user or marked with a valid application token" ([SODA endpoints][endpoints]). Observed **without** a token: `403 {"code":"authentication_required", "message":"This request must be authenticated or have an application token"}`. SODA 2.1 still answers anonymously. When it will be retired is **UNCONFIRMED** (no date found).

Metadata facts ([metadata][meta]):
- Name "Adoptable Pets", attribution "Montgomery County, MD", `license: Public Domain` (`PUBLIC_DOMAIN`), `provenance: official`.
- Description: "a list of shelter animals that are ready to be adopted from the Montgomery County Animal Services and Adoption Center at 7315 Muncaster Mill Rd., Derwood MD 20855 … Update Frequency : Every two hours".
- Custom fields: department "Police, Department of" and update frequency "Multiple Times Daily".
- Default sort is `indate` descending.

---

## 2. Field schema

Types are from the response headers `X-SODA2-Fields` and `X-SODA2-Types`. Descriptions are the publisher's column descriptions in the metadata. Samples are live cat rows.

| Field | Type | Publisher description | Sample values (cats) | App use |
|---|---|---|---|---|
| `animalid` | text | "Animal ID Number" | `A542376`, `A551804` | **Primary key / external ID** |
| `intype` | text | "Intake type for strays & surrenders" | `OWNER SUR` (27), `STRAY` (14), `RETURN` (4), `BOARDING` (1) | Optional |
| `indate` | floating_timestamp | "In date" | `2026-12-10T00:00:00.000` (date only, no zone) | "At shelter since" |
| `petname` | text | "-(\*) means that the Animal Services & Adoption Center named the animal- almost always a Stray Animal." | `*JULIUS`, `STARLIGHT` (24 of 46 cats start with `*`) | **Name** (strip `*`, title-case) |
| `animaltype` | text | *(the description wrongly lists sex codes)* | `CAT`, `DOG`, `BIRD`, `OTHER` | **Species filter** |
| `petage` | text | "Pet Age" | `2 YEARS`, `1 YEAR 6 MONTHS`, `5 MONTHS` (`NO AGE` exists for other species) | **Age** (free text; parse if needed) |
| `petsize` | text | "Pet Size" | `MED` (34), `SMALL`, `KITTE`, `LARGE`, `X-LRG` | Optional |
| `color` | text | "Pet Color" | `ORANGE TAB`, `BRN TABBY / WHITE`, `FLAME PT` | Optional |
| `breed` | text | "Animal Breed" | `DOMESTIC SH` (41), `DOMESTIC LH` (3), `DOMESTIC MH` (2) | **Breed** |
| `sex` | text | "Animal sex (Male, Female, Unknown, Neutered, Spade)" | cats: `N` (20), `S` (26); all animals also `M`, `F` | **Sex**: `N`→Male (neutered), `S`→Female (spayed), `M`, `F`, `U` |
| `url` | url (object) | "URL link will only show if it was added in Pet Harbor" | `{"url":"http://www.petharbor.com/get_image.asp?res=DETAIL&id=A542376&location=MONT"}` | **Photo** (rewrite host, see §7). In CSV it is a plain string. |
| `crossing` | text | "Crossing for strays" | `10500 CONNECTICUT AVE, KENSINGTON MD 20895` (14 cats) | **Do not show.** This is where a stray was found, not the facility. |
| `:@computed_region_*` (5 columns) | number | Council Districts, Councils, Communities, Zip Codes, Municipalities | derived from `crossing` | Ignore (hidden unless selected) |

Notes:
- The column descriptions come from [metadata][meta]. Counts are from live `$group` queries.
- **Animal ID:** `animalid`. **Species:** `animaltype='CAT'`. **Photo:** `url.url`. **Intake date:** `indate`.
- **No facility field.** Every row is at the single county shelter (see §8).
- **No listing/detail URL.** The app must build one (see §8). All 46 cats had a non-null `url` on 2026-12-10.
- **No description or weight.** The 24Petconnect detail page shows weight ("approximately 13.13 lbs") and a sentence-style description, but those values are not in the dataset.
- System fields are available on request: `:id` (row ID, e.g. `row-kdya.v2gg_3xhg`, which changes every reload, so don't use it), `:created_at` and `:updated_at` ([system fields][sysf]).

---

## 3. Live counts and working SoQL

**Counts on 2026-12-10, rowsUpdatedAt 17:00:47 UTC:**
- `?$select=count(*)` → `[{"count":"105"}]`
- `?$select=animaltype,count(*)&$group=animaltype` → BIRD 5, **CAT 46**, DOG 37, OTHER 17
- Cats `indate` range: `2026-06-22` to `2026-12-10`. 17 cats arrived after 2026-12-01.

**Examples.** All were run against `https://data.montgomerycountymd.gov/resource/e54u-qx42.json`. URL-encode them with `curl -G --data-urlencode` or Python `requests` `params=`.

| Purpose | Query string | Result observed |
|---|---|---|
| All cats (simple filter) | `?animaltype=CAT` | 46 rows |
| Cats, chosen fields, newest first | `?$select=animalid,petname,petage,sex,breed,url,indate&$where=animaltype='CAT'&$order=indate DESC&$limit=3` | `A542376 *JULIUS`, `A551804 STARLIGHT`, `A544735 *ROMAN` |
| Paging (stable order) | `?$select=animalid,petname&$where=animaltype='CAT'&$order=animalid&$limit=2&$offset=2` | `A531546 FLOYD`, `A542376 *JULIUS` |
| One animal by ID | `?animalid=A542376` | 1 row |
| ID no longer listed | `?animalid=A454547` | `[]` with HTTP 200 |
| Several saved IDs at once | `?$where=animalid in('A542376','A551804','A454547')&$select=animalid` | 2 rows. The missing `A454547` is the gone cat, so one request refreshes a whole collection. |
| Full-text search | `?$q=tabby&$select=animalid,petname,color` | 11 rows (`CRM TABBY`, `BRN TABBY`, …) |
| Changed since a date | `?$where=animaltype='CAT' AND indate > '2026-12-01'` | 17 rows (as a count) |

Doc notes:
- `$limit` "defaults to 1,000 records per request"; "Version 2.1 and 3.0 endpoints have no maximum" ([LIMIT][limit]).
- When paging, "make sure you provide an `$order` clause or at a minimum `$order=:id`" ([ORDER BY][order]). Because `:id` changes on every reload, order by `animalid` instead.
- `$q` matches whole words: `$q=TAB` matched `ORANGE TAB` and `GRAY TAB` but not `BRN TABBY` (observed). Tyler's old `$q` doc page now returns 404, so the exact semantics are **UNCONFIRMED**.

---

## 4. Refresh cadence, ID stability, "no longer available"

- **Cadence.** The description says "Every two hours" ([metadata][meta]), and the county's How-to-Adopt page says "The website updates every two hours" ([how to adopt][howto]).
  - `rowsUpdatedAt` = `1796922047` = 2026-12-10 17:00:47 UTC.
  - The response header `Last-Modified: Thu, 10 Dec 2026 17:00:50 GMT` matches it. So does `X-SODA2-Truth-Last-Modified`.
  - The derived filter views show `data_updated_at` at 09:00, 13:00 and 15:00 UTC the same day, which fits roughly two-hourly loads ([catalog][catalog]).
- **Full replace.** `min(:created_at) = max(:created_at) = 2026-12-10T17:00:47.124Z` across all 105 rows. Each load replaces the whole table (observed), so:
  - **`:id` is not stable.** Use `animalid`.
  - An animal that is adopted, transferred, reclaimed or otherwise leaves **drops out of the table**. There is no status column and no "adopted" flag.
  - Three IDs in the metadata's stale column cache (`A454547`, `A498159`, `A514149`) now return `[]`. The Outcome dataset shows them as ADOPTION (2019), EUTH (2026-04) and ADOPTION (2026-08) ([outcome][outcome]).
- **ID reuse.** `animalid` identifies the animal, not the stay. `A498159` has three Outcome rows (2023 adoption, 2025 adoption, 2026 euthanasia), and `intype` includes `RETURN`. A saved cat can vanish and later **reappear under the same ID**. Treat a re-appearance as "available again" instead of treating it as a new cat.
- **Explaining a disappearance.** The Outcome dataset (`e2zi-m2b7`, public domain, refreshed daily around 05:10 UTC, latest `out_date` 2026-12-09 18:38) gives `out_type` such as `ADOPTION`, `RTO`, `TRANSFER`, `EUTH` or `DIED`. In November–December 2026 that was 222 ADOPTION, 34 RTO, 30 TRANSFER, 22 EUTH and 1 DIED for cats. **Recommendation:** show the plain "No longer listed at the shelter" to users. Do not surface euthanasia or other outcomes; the extra request isn't worth the sensitivity.

---

## 5. Auth and rate limits

- **No key is needed** for SODA 2.1 reads (observed). Responses carry `Access-Control-Allow-Origin: *`, so browsers can call it too ([response codes][codes]).
- **Throttling without a token:** "requests that aren't using an application token come from a shared pool via IP address. IP addresses that make too many requests during a given period may be subject to throttling" ([app tokens][soc]). No numeric limit is published, and no rate-limit headers were returned (observed). A throttled client gets **429** ([app tokens][soc]).
  - This matters for shared hosts like Render, where the egress IP is shared with other tenants (**UNCONFIRMED** how often that triggers 429).
- **With a token:** "Currently we do not throttle API requests that are using an application token, unless those requests are determined to be abusive or malicious" ([app tokens][soc]). Send it as the `X-App-Token` header ("Using the header is the preferred method"). The doc also says to always use HTTPS.
- **A bad token is worse than none:** `X-App-Token: invalidtoken123` → `403 {"code":"permission_denied","message":"Invalid app_token specified"}` (observed). Only send the header when the env var is set.
- **Getting one:** "Start by logging into your Data & Insights account on any Data & Insights domain … navigate to the "Developer Settings" … Click Create New App Token, then fill in the sections for Name and Description"; the "Application Name must be unique across all registered applications" ([Tyler KB][kb]).
  - The county portal has public sign-up (`/signup` → 200; the login page shows "Sign up now" and an email-verification step).
  - **Free and instant: likely.** No fee is mentioned anywhere and the token is self-generated, but neither price nor timing is stated outright (**UNCONFIRMED**).

---

## 6. License and terms

- **Dataset license: Public Domain** ([metadata][meta]).
- **Portal Terms of Use** ([terms][terms]) apply to "any individual or entity that seeks to use the Data". Key clauses:
  - **Attribution: a required disclaimer.** "Applications using data supplied by data.montgomerycountymd.gov must include the following disclaimers on their sites: "The data made available here has been modified for use from its original source, which is Montgomery County, Maryland ("the County"). THE COUNTY MAKES NO REPRESENTATIONS OR WARRANTIES AS TO THE COMPLETENESS, ACCURACY, OR TIMELINESS OF ANY DATA. … The data is subject to change and possible deletion, temporarily or permanently. It is understood that the information contained in the web feed is being used at one's own risk."" **Put the full text in the site footer or on an About/Data page.**
  - **No endorsement:** "The User must not represent or imply that the County is participating in, affiliated with, or has sponsored, approved or endorsed" the use. "the User must not use the County coat of arms, flag, or seal without the County's prior written consent." **Don't use the county or MCASAC logo.**
  - **Right to stop you:** "The County reserves the right to require the termination of any display, distribution, or use of any of the Data for any reason."
  - Indemnity (§8.2) and Maryland governing law (§9) apply.
- **Storing snapshots:** nothing in the Terms forbids storing or caching data. "Derivative Work" is defined to include "any work that uses any of the Data", which is allowed subject to the terms. Saved-cat snapshots are fine. **No refresh or deletion deadline exists** (unlike RescueGroups' weekly-refresh rule).
- **Photos are a separate matter.** The images are served by HLP Inc.'s PetHarbor, not the county. The 24Petconnect page footer says "© 2026 by HLP Inc, All rights reserved." The public-domain license covers the dataset's values, but whether it covers the image files is **UNCONFIRMED** (see §7).

---

## 7. Photo URLs

| URL tried (cat `A542376`) | Result |
|---|---|
| `http://www.petharbor.com/get_image.asp?res=DETAIL&id=A542376&location=MONT` (as stored) | **404** text/html |
| `https://www.petharbor.com/...` | 307 → `https://petharbor.com/...` → 200 image/JPEG, 33,217 B |
| `https://petharbor.com/get_image.asp?res=DETAIL&id=A542376&location=MONT` | **200 image/JPEG**, `Cache-Control: private` |
| `https://petharbor.com/get_image.asp?res=THUMB&...` | 200, same 33,217 B (no smaller thumbnail) |
| Same URL for a gone or unknown ID (`A454547`, `A000000`) | **302 → `https://petharbor.com/Images/no_pic_d.jpg`** (generic placeholder, 200) |

Notes:
- **Fix:** `photo = row["url"]["url"].replace("http://www.petharbor.com", "https://petharbor.com")`. Browsers would block the stored `http://` URL as mixed content on an HTTPS site anyway.
- **"Gone" photos fail quietly:** they don't 404, they redirect to the placeholder. A saved cat's hotlinked photo turns into "no picture" once it leaves. To keep the snapshot photo, download the JPEG when the cat is saved, or accept the placeholder. Whether copying the image is allowed is **UNCONFIRMED**.
- **Hotlinking:** no referrer check was seen and the image loads cross-origin. But `petharbor.com/robots.txt` says `User-agent: * / Disallow: /`, which also blocks `/images` ([PetHarbor robots][phrobots]). That addresses crawlers, not `<img>` embeds; the county's own dataset publishes these URLs for use. Whether HLP permits third-party embedding is **UNCONFIRMED**.
- **Lowest-risk approach:** hotlink at display time, and use `loading="lazy"` with a local placeholder on error.

---

## 8. Facility info (the "link to adoption facility" requirement)

There is only one facility for every row:

| Field | Value | Source |
|---|---|---|
| Name | Montgomery County Animal Services and Adoption Center (MCASAC) | [about][about], [metadata][meta] |
| Address | 7315 Muncaster Mill Road, Derwood, MD 20855 | [lost & found contact block][lostfound], [how to adopt][howto] |
| Phone | 240-773-5900 (fax 301-279-1063); lost pets at the shelter: 240-773-5666 | [lost & found][lostfound] |
| Adoption email | AdoptMCASAC@MontgomeryCountyMD.gov | [how to adopt][howto] |
| Website | https://www.montgomerycountymd.gov/animal-services-adoption-center (the old `/animalservices/` URLs 301 there) | [home][home] |
| How to adopt | https://www.montgomerycountymd.gov/animal-services-adoption-center/adopt-pet/how-adopt | [how to adopt][howto] |
| Lat/long | **39.149129, -77.147331** | US Census geocoder match "7315 MUNCASTER MILL RD, DERWOOD, MD, 20855" ([Census][census]) |
| Hours | "open six days a week"; "closed for adoptions on Wednesdays". Exact hours **UNCONFIRMED** (not found in the page text). | [home][home], [lost & found][lostfound] |
| Process | Walk-in, "first-come, first-served"; "We do not place animals on holds based on questionnaires"; same-day adoptions | [how to adopt][howto] |

**Per-animal listing link.** The county's "Available Animals" page embeds `https://24petconnect.com/MontgomeryCountyAdoptablePets?at=DOG&sb=days_MaxMin` ([available animals][avail]). Each card on that page calls `Details('MontgomeryCountyAdoptablePets', 'MONT', 'A542376')`, and the page has a "Copy Details Link" feature.
- `https://24petconnect.com/MontgomeryCountyAdoptablePets/Details/MONT/A542376` returned **200**, a page with the name, "Located At : Montgomery County Animal Services and Adoption Center", weight, "Data Updated : … refreshed 41 minutes ago", and the shelter phone and address ([24Petconnect detail][d24]).
- For a gone or unknown ID it returned **500** ("An error occurred while processing your request").
- The path is built from the `Details()` arguments and was confirmed by request. It is **not documented** by HLP (**UNCONFIRMED** as a stable contract).
- **Recommendation:** link "View at shelter" to that 24Petconnect URL while the cat is listed. Link the facility name to the county's How-to-Adopt page, which never breaks. For "no longer listed" cats, link only the facility.

---

## 9. Error behaviour (for plain-language messages)

All observed on 2026-12-10. Bodies are JSON. The documented general shape is `{"code", "error": true, "message", "status", "data"}` ([response codes][codes]).

| Case | Request | Status | Body (abridged) | Suggested user message |
|---|---|---|---|---|
| Malformed SoQL | `$where=animaltype='CAT` (unclosed quote) | 400 | `{"code":"query.compiler.malformed","error":true,"message":"Could not parse SoQL query …"}` | "Something went wrong with our search. Please try again." (app bug: log it) |
| Bad `$limit` | `$limit=abc` | 400 | `query.compiler.malformed` … "Expected an integer" | same |
| Unknown column / unquoted value | `$select=nosuchcol`, `$where=animaltype=CAT` | 400 | `{"message":"Query coordinator error: query.soql.no-such-column; No such column: …"}`. **Note: no `code` or `error` keys here.** | same |
| Unknown query parameter | `?nosuchfield=1` | 400 | `{"error":true,"message":"Unrecognized arguments [nosuchfield]"}` | same |
| Unknown dataset | `/resource/zzzz-zzzz.json` | 404 | `{"code":"dataset.missing","error":true,"message":"Not found"}` | "The shelter's listing service isn't available right now." |
| Unknown dataset (metadata) | `/api/views/zzzz-zzzz.json` | 404 | `{"code":"not_found",…}` | same |
| **ID not listed / invalid ID** | `?animalid=XYZ` or a gone ID | **200** | `[]` | "This cat is no longer listed at the shelter. It may have been adopted." |
| SODA3 with no token | `/api/v3/views/…/query.json` | 403 | `authentication_required` | (don't use) |
| Invalid app token | `X-App-Token: bad` | 403 | `{"code":"permission_denied","message":"Invalid app_token specified"}` | "Search is temporarily unavailable." (config bug) |
| Throttled | (documented, not triggered) | 429 | | "The shelter's listing service is busy. Please try again in a minute." |
| Platform error | (documented) | 500; also 202 "Request Processing … retry" | | "The shelter's listing service is having trouble. Please try again later." |
| Network / timeout | n/a | n/a | | "We couldn't reach the shelter's listing service." |

The status codes come from [response codes][codes]. **Parse defensively:** some 400 bodies lack `code`. Branch on the HTTP status first, then on the body's `message`.

---

## 10. How this project would use it

**Requests:**
1. **Search:** `GET /resource/e54u-qx42.json?$select=animalid,petname,petage,sex,breed,color,petsize,url,indate&$where=animaltype='CAT'&$order=indate DESC&$limit=1000`. One call returns every cat (46 today). Paginate in the app, not the API.
2. **Refresh saved cats:** `GET /resource/e54u-qx42.json?$where=animalid in('A…','A…')`. Any ID missing from the result is "no longer listed".
3. **Single cat:** `GET /resource/e54u-qx42.json?animalid=A542376`.
4. Send `X-App-Token` from an env var if one has been created. Use HTTPS, a timeout of about 10 s, and a generic User-Agent.

**Caching:**
- The data changes at most every ~2 h. Cache the full cat list server-side for **15–30 min**, keyed on nothing (it is one list).
- Optionally revalidate with `If-Modified-Since: <Last-Modified>`. That returned **304** in testing. `If-None-Match` with the ETag did not (it returned 200).
- On an upstream error, serve the last good cache with a "listings may be out of date" note.

### Search filters

These replace ZIP + distance (see [Decision](#decision-2026-12-10)). Only about 50 cats are listed at a time, so **filter the cached list in the app** rather than building SoQL from user input. That keeps the API call fixed and avoids query-injection and malformed-SoQL errors. The values below are the ones seen on 2026-12-10.

| Filter | Field | How to filter |
|---|---|---|
| **Age** | `petage` (free text: `2 YEARS`, `1 YEAR 6 MONTHS`, `5 MONTHS`) | Parse to total months, then bucket: Kitten (< 12 mo), Young (1–2 yr), Adult (3–9 yr), Senior (10+ yr). The bucket edges are this doc's suggestion, not the shelter's. Text that won't parse goes to "Unknown". |
| **Breed** | `breed` | Only `DOMESTIC SH`, `DOMESTIC MH` and `DOMESTIC LH` appear, so this works as a **coat-length** filter: Shorthair / Medium hair / Longhair. Build the options from the values in the current list, so a rarer breed shows up when one arrives. |
| **Sex** | `sex` | Male = `M` or `N`; Female = `F` or `S`. A "spayed/neutered only" checkbox can be an optional extra. |
| **Size** | `petsize` | `KITTE`, `SMALL`, `MED`, `LARGE`, `X-LRG` → Kitten / Small / Medium / Large / Extra large. |
| **Color** | `color` (e.g. `ORANGE TAB`, `BRN TABBY / WHITE`) | Keyword match such as "orange", "tabby" or "black". Normalize abbreviations (`BRN`→brown, `TAB`→tabby, `PT`→point). |
| **Name** | `petname` | Case-insensitive "contains" on the cleaned name. |
| **Sort** | `indate` | Newest arrivals first (default), or longest at the shelter first. |

All filters are optional and combine with AND. When nothing matches, show a plain message such as "No cats match those filters right now. Try removing one." Don't show an error for this case.

**Mapping to the app's Cat model:**

| Cat model field | Source |
|---|---|
| `external_id` | `animalid` |
| `source` | constant `"montgomery_md"`. Keeps a RescueGroups source possible later. |
| `name` | `petname.lstrip("*").title()`, e.g. `*JULIUS` → "Julius" |
| `age_text` | `petage.title()` |
| `sex` | `{"M":"Male","N":"Male (neutered)","F":"Female","S":"Female (spayed)","U":"Unknown"}[sex]` |
| `breed` | `breed` (expand `SH/MH/LH` → "Shorthair/Medium Hair/Longhair") |
| `color`, `size` | `color`, `petsize` (`KITTE` → "Kitten") |
| `photo_url` | `url.url` with the host rewritten to `https://petharbor.com` |
| `listing_url` | `https://24petconnect.com/MontgomeryCountyAdoptablePets/Details/MONT/{animalid}` |
| `intake_date` | `indate` (date only) |
| `facility_*` | constants from §8 (name, address, phone, website, lat/long) |
| `last_seen_at` / `is_available` | set on each refresh; `False` when the ID is missing |

**Limitations:**
- **One shelter.** Every cat is at MCASAC in Derwood, MD. Say so on the search page so users outside the area know.
- **No description, weight or multiple photos.** Fields are uppercase codes that need cleanup.
- Photo hosting by HLP Inc. is outside county control and changes on adoption.
- SODA 2.1 may eventually require tokens like SODA3. **Create a token now** so the switch is a config change.
- `crossing` holds stray-found street addresses. Never display or store it.

---

## Open questions
1. Is the 24Petconnect `/Details/MONT/<id>` URL a stable public link? HLP documents nothing. The "Copy Details Link" button suggests yes.
2. Can a third-party site hotlink or store PetHarbor photos? The dataset is public domain, but the images are HLP's.
3. When will Tyler require app tokens on SODA 2.1 `/resource/` endpoints?
4. What are MCASAC's exact opening hours? They were not in the fetched page text.

---

## Sources
- [mc]: https://data.montgomerycountymd.gov/d/e54u-qx42 (Adoptable Pets dataset page)
- [meta]: https://data.montgomerycountymd.gov/api/views/e54u-qx42.json (dataset metadata: columns, license, rowsUpdatedAt)
- SODA 2.1 endpoint, queried live: https://data.montgomerycountymd.gov/resource/e54u-qx42.json
- [catalog]: https://data.montgomerycountymd.gov/api/catalog/v1?domains=data.montgomerycountymd.gov&q=animal (portal catalog: related datasets and views)
- [outcome]: https://data.montgomerycountymd.gov/d/e2zi-m2b7 (OAS - Animal Outcome; API `/resource/e2zi-m2b7.json`)
- [terms]: https://data.montgomerycountymd.gov/terms-of-use (portal Terms of Use)
- [soc]: https://dev.socrata.com/docs/app-tokens.html (Application Tokens)
- [endpoints]: https://dev.socrata.com/docs/endpoints.html (API Endpoints, SODA3)
- [codes]: https://dev.socrata.com/docs/response-codes.html (Response Codes & Headers)
- [limit]: https://dev.socrata.com/docs/queries/limit.html
- [order]: https://dev.socrata.com/docs/queries/order.html
- [sysf]: https://dev.socrata.com/docs/system-fields.html
- [kb]: https://support.socrata.com/hc/en-us/articles/210138558-Generating-App-Tokens-and-API-Keys (Tyler Data & Insights KB, updated Oct 17, 2025)
- [home]: https://www.montgomerycountymd.gov/animal-services-adoption-center
- [about]: https://www.montgomerycountymd.gov/animal-services-adoption-center/about-mcasac
- [howto]: https://www.montgomerycountymd.gov/animal-services-adoption-center/adopt-pet/how-adopt
- [avail]: https://www.montgomerycountymd.gov/animal-services-adoption-center/adopt-pet/available-animals (embeds 24Petconnect)
- [lostfound]: https://www.montgomerycountymd.gov/animal-services-adoption-center/lost-found-pets (contact block: address, phone, fax)
- [d24]: https://24petconnect.com/MontgomeryCountyAdoptablePets/Details/MONT/A542376 (per-animal page, observed 2026-12-10)
- [phrobots]: https://petharbor.com/robots.txt
- [census]: https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?address=7315+Muncaster+Mill+Rd,+Derwood,+MD+20855&benchmark=Public_AR_Current&format=json

[mc]: https://data.montgomerycountymd.gov/d/e54u-qx42
[meta]: https://data.montgomerycountymd.gov/api/views/e54u-qx42.json
[catalog]: https://data.montgomerycountymd.gov/api/catalog/v1?domains=data.montgomerycountymd.gov&q=animal
[outcome]: https://data.montgomerycountymd.gov/d/e2zi-m2b7
[terms]: https://data.montgomerycountymd.gov/terms-of-use
[soc]: https://dev.socrata.com/docs/app-tokens.html
[endpoints]: https://dev.socrata.com/docs/endpoints.html
[codes]: https://dev.socrata.com/docs/response-codes.html
[limit]: https://dev.socrata.com/docs/queries/limit.html
[order]: https://dev.socrata.com/docs/queries/order.html
[sysf]: https://dev.socrata.com/docs/system-fields.html
[kb]: https://support.socrata.com/hc/en-us/articles/210138558-Generating-App-Tokens-and-API-Keys
[home]: https://www.montgomerycountymd.gov/animal-services-adoption-center
[about]: https://www.montgomerycountymd.gov/animal-services-adoption-center/about-mcasac
[howto]: https://www.montgomerycountymd.gov/animal-services-adoption-center/adopt-pet/how-adopt
[avail]: https://www.montgomerycountymd.gov/animal-services-adoption-center/adopt-pet/available-animals
[lostfound]: https://www.montgomerycountymd.gov/animal-services-adoption-center/lost-found-pets
[d24]: https://24petconnect.com/MontgomeryCountyAdoptablePets/Details/MONT/A542376
[phrobots]: https://petharbor.com/robots.txt
[census]: https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?address=7315+Muncaster+Mill+Rd,+Derwood,+MD+20855&benchmark=Public_AR_Current&format=json
