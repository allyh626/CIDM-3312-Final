# Alternatives to RescueGroups v5 for adoptable-cat search

Researched 2026-12-10. Primary sources are linked inline and listed under [Sources](#sources). **UNCONFIRMED** marks anything not settled by a primary source. Companion to [rescuegroups-api.md](rescuegroups-api.md).

## Verdict

**RescueGroups v5 is the only full fit.** No other free, public, self-serve API returns adoptable cats from many shelters and rescues near any US ZIP code. The checks found:
- **Petfinder is gone.** `api.petfinder.com` no longer resolves in DNS (checked 2026-12-10), so its API is dead as well as retired.
- **Adopt-a-Pet would fit technically, but you can't get access.** Its API does ZIP + radius search sorted by distance, plus a single-pet lookup. It is "strictly limited to contractually agreed upon partner organizations", and getting in takes a signed agreement covering "fees", a design review and QA ([AAP partner docs][aap]).
- **Shelter-software APIs only cover one shelter each.** Shelterluv, PetPoint/Petango, Animal Shelter Manager, ShelterBuddy and Chameleon/24Pet issue keys per shelter, and the shelter holds the key. None of them searches across shelters by ZIP.
- **The big portals have no public API.** 24Petconnect/PetHarbor, PetPlace, Petco Love, Best Friends and the ASPCA all lack one. The ASPCA's own adoptable-cats search is "Powered by RescueGroups.org" ([ASPCA page][aspca]).

**Best fallback: live "adoptable pets" datasets on city or county open-data portals (Socrata).** Two were found that list adoptable animals with photos, refresh every few hours, need no key, and are public domain:
- **Montgomery County, MD.** 46 cats in the dataset on 2026-12-10 ([dataset][mc]).
- **King County, WA.** 23 adoptable cats on 2026-12-10 ([dataset][kc]).

Search, save and refresh-by-ID all work on these datasets (requirements 2–5). **What it breaks is requirement 1.** Each dataset covers one agency, so a "ZIP + radius" search only finds cats when the user lives near Derwood, MD or Kent, WA. Texas portals (Austin, Dallas) publish only intake/outcome history, with no photos and no current adoptable list. If RescueGroups never issues a key, the honest fallback is one of these:
- Switch the app to a "regional demo" built on these two datasets (the ZIP still sorts the cats by distance to each shelter).
- Run on recorded fixtures.

**Key approval at RescueGroups: no turnaround is stated anywhere** (docs, service page, Terms). The developer Google Group shows slow or silent responses: a student's Nov 15, 2026 "API Key Request No Response" post had no reply, and a June 2026 request sat for about a month. Staff then explained that the request was missing identifying information and said "The name of your application and a link to where the application is shared (once live) would be sufficient" ([group thread][g-v1n]). **Request the key now, and fill in the app name and URL.**

---

## Comparison table

✅ = meets, ⚠️ = partly, ❌ = breaks. Requirements: **R1** ZIP + radius search of adoptable cats; **R2** name, photo, breed/age/sex, org name + link; **R3** look up one animal by ID / detect "gone"; **R4** free, same-day key, no card; **R5** terms allow a small public student site that saves snapshots.

| Provider | Public API? | R1 | R2 | R3 | R4 | R5 | Key turnaround | Coverage |
|---|---|---|---|---|---|---|---|---|
| **RescueGroups v5** | Yes | ✅ | ✅ | ✅ | ⚠️ free, no card; approval time unknown | ✅ with duties | Not stated; forum reports days to weeks | National (US/CA) |
| Petfinder | **No (shut down)** | ❌ | ❌ | ❌ | ❌ | ❌ | n/a | n/a |
| Adopt-a-Pet | Partner-only | ✅ | ✅ | ✅ | ❌ contract, "fees" | ❌ partners only | Contract + QA; not same day | National |
| Shelterluv | Per-shelter key | ❌ | ⚠️ | ⚠️ | ❌ shelter must issue | ❌ shelter's data | Up to the shelter | One shelter per key |
| PetPoint / Petango (24Pet) | Per-shelter `authkey` | ❌ no ZIP param | ⚠️ | ✅ `AdoptableDetails` | ❌ | ❌ | Up to the shelter | One shelter per key |
| Chameleon / PetHarbor / 24Petconnect (HLP, 24Pet) | No public API found | ❌ | ❌ | ❌ | ❌ | ❌ | n/a | n/a |
| ShelterBuddy | Per-shelter credentials | ❌ | ⚠️ | ⚠️ | ❌ | ❌ | Up to the shelter | One shelter |
| Animal Shelter Manager (extra) | Per-shelter account + key | ❌ | ⚠️ | ✅ | ❌ | ❌ | Up to the shelter | One shelter |
| PetPlace (24Pet) | No public API found | ❌ | ❌ | ❌ | ❌ | ❌ | n/a | n/a |
| Petco Love Adopt / Lost | Partner API for approved partners, aimed at Lost (**UNCONFIRMED**) | ❌ | ❌ | ❌ | ❌ | ❌ | n/a | n/a |
| Best Friends | No public API found (its shelters use Shelterluv) | ❌ | ❌ | ❌ | ❌ | ❌ | n/a | n/a |
| ASPCA | No public API found (its search uses RescueGroups) | ❌ | ❌ | ❌ | ❌ | ❌ | n/a | n/a |
| WeRescue (extra) | No public API found | ❌ | ❌ | ❌ | ❌ | ❌ | n/a | n/a |
| **Montgomery County MD open data** | Yes (Socrata) | ⚠️ one shelter | ✅ | ✅ | ✅ no key | ✅ public domain | None needed | One county shelter |
| **King County WA open data** | Yes (Socrata) | ⚠️ one shelter | ✅ | ✅ | ✅ no key | ✅ public domain | None needed | One county shelter |
| Austin, Dallas, Sonoma, Long Beach, Bloomington open data | Yes | ❌ history, not current listings | ❌ no photo | ⚠️ | ✅ | ✅ / CC BY | None needed | One city each |

---

## Per-provider notes

### Petfinder: shutdown confirmed
- `api.petfinder.com` returns **NXDOMAIN** (DNS lookup on 2026-12-10, "Non-existent domain"). `petfinder.com/developers/` returns `403 Access Denied` to automated fetches.
- Petfinder's help-center notice that the API was decommissioned after 12/2/2025 could not be fetched (the page renders "Sorry to interrupt … CSS Error"). That wording stays **UNCONFIRMED**, as it was in the companion doc. The dead DNS name is direct evidence on its own.

### Adopt-a-Pet: real fit, wrong access model
- Docs: "Use of the Adopt-a-Pet.com syndicated search API is strictly limited to contractually agreed upon partner organizations", and the partner "must have signed partnership agreement with Adopt-a-Pet.com" covering "length, fees and terms" ([AAP partner docs][aap]).
- Onboarding goes: a staging key, then Adopt-a-Pet's review of the design and logo placement plus QA, then a paragraph about your site "shared with shelters, who may opt out", and then a production key ([AAP partner docs][aap]).
- Features: `pet_search` by `city_or_zip` + `geo_range`, sorted by distance; `limited_pet_details?pet_id=` for one pet; photos, breed, age and sex are all present. A "powered by" logo link is required on every page.
- **Verdict:** meets R1–R3 but fails R4/R5 for a student project. The docs are hosted on Postman at `partner-apis.adoptapet.com`, which Adopt-a-Pet controls.

### Shelterluv: per-shelter keys
- Shelterluv's key form: "Use this form to request an API Key for your account that is not one of our official API Integrations." Also: "API Keys provide access to pull data from your Shelterluv account" ([Shelterluv form][sl]).
- Third-party apps run on a key the shelter gives them: "API integrations may be created and maintained by the independent third-party service provider" ([Shelterluv form][sl]). The API spec document arrives by email only after a key is generated.
- **Verdict:** each key is one shelter's account, held by the shelter, and it can expose adopter data. There is no cross-shelter ZIP search. Fails R1, R4 and R5.

### PetPoint / Petango (24Pet)
- The public SOAP/HTTP service at `ws.petango.com/webservices/wsadoption.asmx` lists `AdoptableSearch`, `AdoptableDetails`, `AdoptionList`, lost/found methods and others ([Petango WS][petango]).
- `AdoptableSearch` takes `authkey, speciesID, sex, ageGroup, location, site, onHold, orderBy, …`. **There is no ZIP or radius parameter.** An empty authkey returned `401 Access denied. (No webservice access)` (observed 2026-12-10).
- WeRescue's integration page says the shelter supplies "Your Petango Web Services auth key and, for multi-site accounts, a site ID" ([WeRescue][wr]). The key is per shelter and held by the shelter.
- `www.petango.com` now redirects to `petplace.com/pet-adoption/` (observed).
- **Verdict:** fails R1, R4 and R5.

### Chameleon, PetHarbor, 24Petconnect (HLP Inc. / 24Pet)
- `petharbor.com` now shows "PetHarbor has been adopted! … with a great new name: 24Petconnect" and redirects there. Its `robots.txt` says `Disallow: /` ([PetHarbor][ph]).
- 24Petconnect has a ZIP search with a "Search radius: 1 - 200 miles" and a distance sort, but only as a website. No developer API or documentation was found ([24Petconnect][c24]).
- HLP's product page lists "Auto upload to multiple animal search websites" but no API ([Chameleon products][cham]). Chameleon's integrations are per agency (**UNCONFIRMED**: no public docs found).
- **Verdict:** no usable API. Do not scrape it (robots disallow).

### ShelterBuddy
- ShelterBuddy's Atlassian wiki documents an `/api/animals` resource and a v2 animal-list POST. Its FAQ blames login errors on a username/password that isn't URL-encoded ([ShelterBuddy FAQ][sb]). That points to per-shelter user credentials (**UNCONFIRMED**: the pages were seen only through search snippets).
- Austin Animal Center moved to ShelterBuddy on May 5, 2025 ([Austin outcomes][aus]), but Austin publishes only outcome and intake records.
- **Verdict:** per shelter; fails R1, R4 and R5.

### Animal Shelter Manager (extra candidate)
- The service API needs `account` ("the user's account number") and, for protected methods, "a username and password for a valid ASM user" or "an API key … generated in Publishing → Set Publishing Options → API Keys" ([ASM service docs][asm]). It has `json_adoptable_animals` and `json_adoptable_animal`.
- **Verdict:** per shelter; fails R1, R4 and R5.

### PetPlace (24Pet)
- 24Petconnect advertises "Introducing PetPlace … Search more adoptable pets all in one place." `api.petplace.com` answers `{"statusCode":404,"message":"Resource not found"}` (observed), and no public docs exist.
- **Verdict:** no public API.

### Petco Love Adopt / Lost
- `petcolove.org` and the Lost support site returned 403 to fetches. Search snippets of a Petco Love Lost help article describe a "Petco Love Partner API" for "approved partners", tied to Lost (lost-and-found) (**UNCONFIRMED**).
- No adoptable-pet developer API was found.
- **Verdict:** not usable.

### Best Friends Animal Society
- Its adopt page links its interest forms to `shelterluv.com/matchme/adopt/BKNB/Cat` ([Best Friends adopt][bf]), so its own listings live in Shelterluv. No public API was found.
- **Verdict:** not usable.

### ASPCA
- The adoptable-cats page embeds a RescueGroups toolkit (`rescuegroups.org/j/3/…/toolkit.js`) and says "Powered by RescueGroups.org" ([ASPCA page][aspca]). No ASPCA API was found.
- **Verdict:** not an alternative. It actually confirms RescueGroups as the national data source.

### WeRescue (extra candidate)
- An aggregator that pulls from shelters' Shelterluv, Petango, Adopt-a-Pet and RescueGroups feeds using keys "you can generate and revoke in your ShelterLuv account settings" ([WeRescue][wr]). Its data-access page mentions no public developer API.
- **Verdict:** not usable.

### Government open-data portals (Socrata / OpenDataSoft)
A Socrata catalog search (`api.us.socrata.com/api/catalog/v1`, queries "adoptable", "animal shelter", "shelter animals", "animal services") found the following.

**Live adoptable listings (usable):**
- **Montgomery County, MD: "Adoptable Pets"** (`e54u-qx42`).
  - Description: "a list of shelter animals that are ready to be adopted from the Montgomery County Animal Services and Adoption Center at 7315 Muncaster Mill Rd., Derwood MD 20855 … Update Frequency : Every two hours." License: Public Domain ([dataset][mc]).
  - Fields: `animalid, petname, animaltype, petage, petsize, color, breed, sex, url, indate`. On 2026-12-10 it held 105 rows, 46 of them `CAT`.
  - `url` holds the photo, which is a PetHarbor image link. As stored, `http://www.petharbor.com/get_image.asp?...` returned 404, while the same query on `https://petharbor.com/...` returned a JPEG. **Rewrite the host.**
  - There is no org field. The org is fixed (the county shelter), and its "How To Adopt" page is linked in the description.
- **King County, WA: "Lost, found, adoptable pets"** (`yaai-7frk`).
  - Attribution "Regional Animal Services of King County", Public Domain ([dataset][kc]).
  - Fields include `record_type` (ADOPTABLE/LOST/FOUND), `animal_id`, `animal_name`, `animal_type`, `age`, `animal_gender`, `animal_breed`, `image`, `link` (PetHarbor detail page), `current_location` (e.g., "King County Pet Adoption Center 21615 64TH AVE S KENT, WA 98032") and `memo`.
  - On 2026-12-10: 23 `ADOPTABLE` + `Cat` rows. The image URL returned a JPEG.

**History only (not usable for "adoptable now"):**
- **Austin:** "Austin Animal Center Outcomes" / "Intakes": "each instance of an animal … being updated to an outgoing status", refreshed hourly. No photo, no current-listing flag ([Austin outcomes][aus]).
- **Dallas:** "Dallas Animal Shelter Data Fiscal Year 2023 - 2026", "pulled directly from Dallas Animal Services' Chameleon Database". Intake/outcome/kennel fields, no photo, no name ([Dallas][dal]).
- **Sonoma County:** "Animal Shelter Intake and Outcome", with no photo. Rows with an empty `outcome_date` (56 cats) approximate "still in shelter", but some of those are on legal hold rather than adoptable (**UNCONFIRMED**) ([Sonoma][son]).
- **Long Beach:** "Animal Shelter Data" (OpenDataSoft, CC BY), an intake and outcome record. 150 cats have no outcome date, and there is no photo field ([Long Beach][lb]).
- **Bloomington, IN:** "Animal Shelter Animals", movement history with no photo ([Bloomington][bl]).

**Keys and limits:** Socrata needs no key. Without an app token, "requests … come from a shared pool via IP address" and get "a much lower throttling limit". With one, "we do not throttle API requests that are using an application token" unless abusive ([Socrata app tokens][soc]). Whether a token is free is **UNCONFIRMED**, but it is not needed at class-project volume.

**How each requirement plays out:**
- **R1 ⚠️:** you can geocode the user's ZIP yourself and compute the distance to each shelter. Within one county, though, every cat is at the same distance. Only users near Derwood, MD or Kent, WA see any results.
- **R2 ✅:** name, photo, breed, age, sex and shelter name all come back. The link is the PetHarbor detail page for King County, and the county's adoption page for Montgomery.
- **R3 ✅:** `?animalid=A542376` (Montgomery) or `?animal_id=...&record_type=ADOPTABLE` (King County). An empty result means "no longer listed".
- **R4 ✅** (no key).
- **R5 ✅** (public domain).

---

## Open questions
1. Will RescueGroups answer the key request in time? Ask on the [apidev group][group] or at support@rescuegroups.org if there is no reply within a week. Include the app name and deployed URL ([group thread][g-v1n]).
2. Can Socrata results from Montgomery and King County be shown on a public site with photos hotlinked from PetHarbor/24Pet? The datasets are public domain, but the image alt text says "Image Copyright HLP Inc. 2026" (**UNCONFIRMED** whether hotlinking is allowed).
3. Does the Petco Love Partner API cover adoptable pets, and who qualifies? (Pages returned 403.)
4. Is there a Texas Panhandle shelter with a live adoptable dataset? None was found on Socrata.

---

## Sources
- [aap]: https://partner-apis.adoptapet.com/api/collections/2253549/RznHHwtr (Adopt-a-Pet partner API docs)
- [sl]: https://form.jotform.com/243268533362054 (Shelterluv API key request form)
- [petango]: https://ws.petango.com/webservices/wsadoption.asmx and `?op=AdoptableSearch` (PetPoint/Petango web service; probed 2026-12-10)
- [wr]: https://hub.werescue.pet/data-access/ (WeRescue shelter data-access page)
- [ph]: https://www.petharbor.com/ and https://petharbor.com/robots.txt
- [c24]: https://24petconnect.com/
- [cham]: https://chameleonbeach.com/Products (HLP Inc. Chameleon products)
- [sb]: https://shelterbuddy.atlassian.net/wiki/x/BYASBQ (ShelterBuddy FAQ; seen via search snippet)
- [asm]: https://sheltermanager.com/repo/asm3_help/service.html (Animal Shelter Manager service API)
- [bf]: https://bestfriends.org/adopt
- [aspca]: https://www.aspca.org/adopt-pet/adoptable-cats-your-local-shelter
- [mc]: https://data.montgomerycountymd.gov/d/e54u-qx42 (API: `/resource/e54u-qx42.json`)
- [kc]: https://data.kingcounty.gov/d/yaai-7frk (API: `/resource/yaai-7frk.json`)
- [aus]: https://datahub.austintexas.gov/d/gsvs-ypi7
- [dal]: https://www.dallasopendata.com/d/uyte-zi7f
- [son]: https://data.sonomacounty.ca.gov/d/924a-vesw
- [lb]: https://data.longbeach.gov/explore/dataset/animal-shelter-intakes-and-outcomes/
- [bl]: https://data.bloomington.in.gov/d/up5q-gxym
- [soc]: https://dev.socrata.com/docs/app-tokens.html
- Socrata catalog search: https://api.us.socrata.com/api/catalog/v1?q=adoptable
- [group]: https://groups.google.com/a/rescuegroups.org/g/apidev
- [g-v1n]: https://groups.google.com/a/rescuegroups.org/g/apidev/c/V1N_HOib2kk ("API Key Request No Response", Jun–Oct 2026, staff replies)
- [g-ek]: https://groups.google.com/a/rescuegroups.org/g/apidev/c/EKgAWd-AT5A ("API Key Request No Response", Nov 15, 2026, no reply)
- RescueGroups service page and docs (no turnaround stated): https://rescuegroups.org/services/adoptable-pet-data-api/ , https://api.rescuegroups.org/v5/public/docs
- Petfinder DNS check: `nslookup api.petfinder.com` → Non-existent domain (2026-12-10)

[aap]: https://partner-apis.adoptapet.com/api/collections/2253549/RznHHwtr
[sl]: https://form.jotform.com/243268533362054
[petango]: https://ws.petango.com/webservices/wsadoption.asmx
[wr]: https://hub.werescue.pet/data-access/
[ph]: https://www.petharbor.com/
[c24]: https://24petconnect.com/
[cham]: https://chameleonbeach.com/Products
[sb]: https://shelterbuddy.atlassian.net/wiki/x/BYASBQ
[asm]: https://sheltermanager.com/repo/asm3_help/service.html
[bf]: https://bestfriends.org/adopt
[aspca]: https://www.aspca.org/adopt-pet/adoptable-cats-your-local-shelter
[mc]: https://data.montgomerycountymd.gov/d/e54u-qx42
[kc]: https://data.kingcounty.gov/d/yaai-7frk
[aus]: https://datahub.austintexas.gov/d/gsvs-ypi7
[dal]: https://www.dallasopendata.com/d/uyte-zi7f
[son]: https://data.sonomacounty.ca.gov/d/924a-vesw
[lb]: https://data.longbeach.gov/explore/dataset/animal-shelter-intakes-and-outcomes/
[bl]: https://data.bloomington.in.gov/d/up5q-gxym
[soc]: https://dev.socrata.com/docs/app-tokens.html
[group]: https://groups.google.com/a/rescuegroups.org/g/apidev
[g-v1n]: https://groups.google.com/a/rescuegroups.org/g/apidev/c/V1N_HOib2kk
[g-ek]: https://groups.google.com/a/rescuegroups.org/g/apidev/c/EKgAWd-AT5A
