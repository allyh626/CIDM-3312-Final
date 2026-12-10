# Free or cheap production Postgres for the Django app on Render free

Researched 2026-12-10. Primary sources are linked inline and listed under [Sources](#sources). **UNCONFIRMED** marks anything not settled by a primary source. Prices are in USD per month.

## Verdict

**Use Neon's Free plan.** It is the only option that is free, needs no card, and neither expires nor pauses. Neon's pricing page says: "Neon doesn't pause Free projects for inactivity, and there's no restore step", and about the limits: "None of these limits delete your data" ([Neon pricing][neon-price], [Neon plans][neon-plans]).
- The compute scales to zero after 5 idle minutes and wakes "within a few hundred milliseconds" ([scale to zero][neon-s2z]). That wake-up is tiny next to the roughly one-minute spin-up of the Render free web service.
- 1 GB of storage and 100 CU-hours per month are far more than tens or hundreds of rows need.
- Neon has AWS regions in the same places as all five Render regions: Oregon, Ohio, Virginia, Frankfurt and Singapore.
- One caveat: create the project in an **AWS** region. Neon's Azure regions are deprecated, and free projects there that are "inactive for 90 days or more are subject to deletion as of October 5, 2026" ([Neon regions][neon-regions]).

**Runner-up: Supabase Free.** It works, but it is more fragile:
- "Free projects are paused after 1 week of inactivity" ([Supabase pricing][sb-price]). The data is kept, but the site breaks until someone clicks Restore.
- The daily GitHub Actions call must make a real database query to count as activity. Even then, Supabase only says a few requests a day is "usually enough" ([Supabase FAQ][sb-pause]).
- From Render you must connect through the IPv4 shared pooler, because Render has no outbound IPv6 ([Render article][r-sb]).

**Paid fallback:** Render Postgres `0.1c-256mb` costs $6/month plus storage at $0.30/GB, about $19 for three months. It does not expire and has point-in-time recovery ([Render pricing][r-price]).

**Rejected:**
- Render **free** Postgres. It expires at day 30 and is deleted at day 44 ([Render free][r-free]), well short of a ~3-month grading window.
- A $7 paid web service with a disk and SQLite. It works, but it costs more than paid Postgres and pays to keep a server up that the app does not need.

---

## Comparison table

| | Neon Free | Supabase Free | Render Free Postgres | Render paid Postgres (`0.1c-256mb`) | Render paid web service + disk + SQLite |
|---|---|---|---|---|---|
| **Cost** | $0 | $0 | $0 | $6/mo + $0.30/GB storage | $7/mo (`0.5c-512mb`) + $0.25/GB disk |
| **Card to sign up** | "no credit card required" | Not stated for Free; "Paid plans require a credit card" (**UNCONFIRMED** for Free) | Not stated; Render may ask for a card as an anti-abuse check (**UNCONFIRMED**, community forum only) | Yes (paid) | Yes (paid) |
| **Expiry / pause** | Never pauses or expires; suspends compute only | Paused after 1 week of too little DB activity; data kept; 1-year restore window | Expires 30 days after creation; deleted with all data after a further 14 days | None | None |
| **Storage** | 1 GB/project (20 GB account) | 500 MB DB per project | 1 GB fixed | Expandable, $0.30/GB | Disk size you choose |
| **Cold start** | Suspends after 5 min idle; wakes in "a few hundred milliseconds" | None while active (paused = down until manual restore) | Not stated | Always on | Always on (no spin-down on paid) |
| **Backups** | Up to 6 h instant restore | Not researched | **None** | PITR 3 days (Hobby workspace) + logical backups 7 days | Daily disk snapshot kept 7 days |
| **Django notes** | Direct URL or `-pooler` URL (PgBouncer transaction mode); `sslmode=require` | Use the **session pooler** (port 5432, IPv4); direct is IPv6-only and unreachable from Render | Internal URL from the same region; `sslmode=require` optional | Same as free | `sqlite:////var/data/db.sqlite3`; migrate in the start command |

---

## Neon (Free plan)

**1. Cost and card.**
- "$0/month". The plan is permanent, not a trial, and "no credit card required" ([Neon pricing][neon-price]).
- Neon is now operated under Databricks' terms ([Neon ToS][neon-tos]).

**2. Expiry, deletion, pause.**
- "Neon doesn't pause Free projects for inactivity, and there's no restore step." ([Neon pricing][neon-price])
- If a project uses up its 100 CU-hours or 5 GB of transfer, its compute is suspended until the next billing period. "None of these limits delete your data." ([Neon plans][neon-plans])
- The exception is Azure regions (deprecated; no new projects): "Projects on the Free plan that have been inactive for 90 days or more are subject to deletion as of October 5, 2026." ([Neon regions][neon-regions]) Choose an AWS region.
- The plans page also mentions that Neon "automatically archives inactive branches". What that does to access, if anything, is **UNCONFIRMED**. Neon describes it as billing at the same rate, not as data loss.
- Daily request: activity is not needed to keep the data. It only wakes the compute.

**3. Limits and cold start.**
- Storage: "1 GB of Postgres storage per project, up to 20 GB total across all projects." Once the cap is hit, writes fail ("operations that increase storage (inserts, updates, and deletes) to fail until you free space or upgrade") ([Neon plans][neon-plans]).
- Compute: "100 CU-hours/project" per month, about 400 hours at 0.25 CU. Autoscaling goes up to 2 CU ([Neon pricing][neon-price]). With scale to zero and light daily traffic, usage will be a small fraction of that.
- Scale to zero: "Always enabled on Free (suspends after 5 min, cannot be turned off)" ([Neon pricing][neon-price]). The compute "reactivates automatically within a few hundred milliseconds" ([scale to zero][neon-s2z]).
- Connections: a 0.25 CU compute has 112 `max_connections`, 7 of them reserved. The pooler accepts `max_client_conn=10000` ([pooling][neon-pool]).

**4. Connecting from Django.**
- Format: `postgresql://[user]:[password]@[neon_hostname]/[dbname]?sslmode=require&channel_binding=require` ([Neon Django guide][neon-django]).
- Pooled vs direct: the pooled string is "your direct connection string with `-pooler` added to the endpoint ID", and "Neon uses PgBouncer in transaction mode (`pool_mode=transaction`)" ([pooling][neon-pool]).
- Neon's Django guide uses the pooled URL with `conn_max_age=300`, `conn_health_checks=True` and `disable_server_side_cursors=True`. It recommends `conn_max_age=0` under ASGI ([Neon Django guide][neon-django]).
- Migrations: "Direct connections are typically used for schema migrations" ([pooling][neon-pool]). The guide runs `DATABASE_URL="<direct string>" python manage.py migrate` ([Neon Django guide][neon-django]).
- **Simplest option for this app:** with one Render instance and a handful of connections, put the **direct** string in `DATABASE_URL` for both the app and migrations. This avoids every transaction-mode caveat. That is this document's recommendation, not Neon's stated default.

**5. Region.** Pick the one that matches Render ([Neon regions][neon-regions]):

| Render region | Neon region |
|---|---|
| Oregon | `aws-us-west-2` |
| Ohio | `aws-us-east-2` |
| Virginia | `aws-us-east-1` |
| Frankfurt | `aws-eu-central-1` |
| Singapore | `aws-ap-southeast-1` |

Whether a Free project may choose any region is not stated (**UNCONFIRMED**, but nothing restricts it).

**6. Terms.** The Neon ToS has no free-plan, inactivity or keep-alive clauses. It says "Databricks may make changes to the Agreement, this Schedule, and pricing from time to time" ([Neon ToS][neon-tos]). Nothing found forbids a student app.

---

## Supabase (Free plan)

**1. Cost and card.** "Free - from $0/month" ([Supabase pricing][sb-price]). No page says outright whether the Free plan needs a card; the billing docs say only "Paid plans require a credit card to be on file" ([billing setup][sb-billing]). A card for Free is **UNCONFIRMED**, but most likely not required.

**2. Pause.**
- "Free projects are paused after 1 week of inactivity." and "Limit of 2 active projects." ([Supabase pricing][sb-price])
- Supabase's FAQ says pausing happens when a Free project gets "too little database activity over a week". Opening the dashboard and "sending real requests from your app" count. A few requests per day "is usually enough", though that is not guaranteed. You get a warning email about a week before a pause and another after it. Paused projects keep their data and configuration ([Supabase FAQ][sb-pause]).
- Restore: "When a project is paused, users have a 1-year window to restore the project on the platform from within Supabase Studio." After that window, the backup file can still be downloaded ([upgrading][sb-upgrade]). Some third-party pages cite 90 days; the primary doc says 1 year.
- **Does a once-a-day request count?** Only if it actually queries the database. Whether one request a day is *enough* is **UNCONFIRMED**. A community answer (not staff) says the check is on database reads and writes ([GitHub discussion][sb-disc], secondary). If you choose Supabase, the daily GitHub Action should hit a view that reads or writes a row.

**3. Limits.**
- "500 MB database size per project included", "5 GB egress" ([Supabase pricing][sb-price]).
- Compute is Nano: "Up to 0.5 GB" memory, 60 direct connections, a pooler limit of 200 clients (pool size 15). "Compute resources on the Free plan are subject to change." ([compute][sb-compute])
- There is no scale to zero while the project is active; a paused project is fully down until restored.

**4. Connecting from Django** ([connecting][sb-connect]):

| Mode | Port | String | IP |
|---|---|---|---|
| Direct | 5432 | `postgresql://postgres:[PW]@db.[REF].supabase.co:5432/postgres` | IPv6 by default |
| Session pooler | 5432 | `postgresql://postgres.[REF]:[PW]@[POOLER-HOST]:5432/postgres` | IPv4 |
| Transaction pooler | 6543 | `postgresql://postgres.[REF]:[PW]@[POOLER-HOST]:6543/postgres` | IPv4 |

- "Render doesn't support outbound IPv6, so a Render service can't reach an IPv6-only host." ([Render article][r-sb]) Supabase lists Render among platforms that "only accept IPv4 connections" ([Supabase IPv4 KB][sb-ipv4]). **The direct connection will not work from Render** without the paid IPv4 add-on.
- **Use the session pooler (port 5432).** Supabase recommends it "as an alternative to a direct connection when you connect from an IPv4-only network" ([connecting][sb-connect]). It supports prepared statements and server-side cursors, so normal Django settings work, and migrations can run over it too.
- The transaction pooler (6543) is aimed at "serverless and edge functions". With Django it needs `DISABLE_SERVER_SIDE_CURSORS=True` and no persistent connections. Render's article suggests transaction mode for web services ([Render article][r-sb]), but for one small Django instance the session pooler is simpler.
- SSL: "Set SSL to `require`", i.e. `sslmode=require` ([connecting][sb-connect]).

**5. Region.** Supabase has `us-west-2` (Oregon), `us-east-2` (Ohio), `us-east-1` (N. Virginia), `eu-central-1` (Frankfurt) and `ap-southeast-1` (Singapore), so every Render region has a match. The region "cannot be changed" later ([regions][sb-regions]).

**6. Terms.**
- The Supabase Terms have no free-plan, inactivity or keep-alive clauses ([Supabase terms][sb-terms]).
- They say the Services are "not primarily directed at personal, family, or household use" (Section 3(e)), which is a framing, not a ban on a class project.
- Section 2(c) bans attempts to "bypass or breach any security device or protection used by the Services". A daily request made by the app's own normal traffic is not that, but whether a keep-alive ping is welcome is not addressed (**UNCONFIRMED**).

---

## Render free Postgres

All quotes are from [Render free][r-free] unless noted.

**1. Cost and card.**
- $0.
- The docs do not say a card is required. Render community-forum staff say a card can be requested as an anti-abuse check, with a $1 charge that is reversed (**UNCONFIRMED**, secondary).
- The pricing page mentions "a $1 USD credit security check" when a card is added ([Render pricing][r-price]).

**2. Expiry.**
- "Free Render Postgres databases expire 30 days after creation."
- "After a Free database expires, you have a grace period of 14 days to upgrade it to a paid compute plan."
- "After the grace period, Render deletes the database (along with all of its data)."
- Activity does not matter: the clock runs from creation, so a daily request does nothing to extend it. **This fails the ~3-month requirement.**

**3. Limits.**
- "Free Render Postgres databases have a fixed storage capacity of 1 GB."
- "Only one Free Render Postgres database can be active for any given workspace."
- "Free Render Postgres databases don't support any form of backups." Also: "Render does not provide recovery capabilities for databases on the Free compute plan" ([backups][r-backups]).
- 100 connections ([Render pricing][r-price]).
- No managed connection pooling. Spin-down is documented for free web services only, not for Postgres.

**4. Connecting.**
- Internal URL `postgresql://USER:PASSWORD@INTERNAL_HOST:PORT/DATABASE` for services in the same region, or the external URL otherwise ([connect][r-connect]).
- Internal connections "optionally support TLS", so `sslmode=require` works but `verify-ca`/`verify-full` do not. External connections reject `sslmode=disable`.
- No pooler, so there are no transaction-mode caveats.

**5. Region.** "To use the internal URL, your connecting service and your database must belong to the same account and region." ([connect][r-connect])

**6. Terms.** Covered by the same acceptable-use policy as the paid options (below).

---

## Render cheapest paid options

### (a) Paid Render Postgres
- **Cheapest plan:** `0.1c-256mb`: "Less than 1 CPU | $6/month | 256 MB RAM | 100 connections", plus "Expandable storage ($0.30/GB)" ([Render pricing][r-price]). Render no longer uses names like "Basic-256mb" or "Starter" on the pricing page.
- **Expected cost:** about $6.30/month with 1 GB. The minimum storage size and whether billing is prorated are **UNCONFIRMED**.
- **Workspace:** the Hobby workspace is "$0/month + compute" ([Render pricing][r-price]).
- **Expiry:** none stated for paid plans.
- **Backups:** Render "continually backs up paid Render Postgres databases". The point-in-time-recovery window is "Past 3 days" on Hobby, and logical backups are kept 7 days ([backups][r-backups]).
- **Connecting:** same as free (internal URL, same region).
- **Upgrade path:** a free database can be upgraded to paid during its 14-day grace period ([Render free][r-free]). So one possible plan is to start free and upgrade only if grading runs past day 30.

### (b) Paid web service with a persistent disk running SQLite
- **Cheapest paid instance:** `0.5c-512mb` at $7/month; the word "Starter" no longer appears on the pricing page. A persistent disk costs "$0.25 per GB per month" ([Render pricing][r-price]).
- "You can attach a persistent disk to a paid Render web service". Free services cannot ([disks][r-disks], [Render free][r-free]).
- **Snapshots:** "Render automatically creates a snapshot of your persistent disk once every 24 hours". They are "available for seven days after creation" ([disks][r-disks]).
- **Drawbacks:**
  - "Adding a disk to a service prevents zero-downtime deploys."
  - A disk allows only a single instance.
  - The disk is not available during builds, pre-deploy commands or one-off jobs, so `migrate` must run in the **start command** ([disks][r-disks]).
- **Total:** about $7.25+/month. It does give an always-on app with no spin-down, but if the goal is only to persist data, paid Postgres plus the free web service is cheaper.

### Terms (all Render options)
- The Acceptable Use Policy has no free-tier or keep-alive clause ([Render AUP][r-aup]).
- The relevant bans are imposing "an unreasonable or disproportionately large load … especially for the purpose of evading payment", and attempts to "bypass, circumvent, or defeat any access or usage restrictions".
- One request a day is not an unreasonable load. Whether a ping meant to avoid spin-down is acceptable is **UNCONFIRMED**. Render decides "in its sole discretion".

---

## Django setup notes

**Pattern (psycopg 3 + dj-database-url).** SQLite is used locally; `DATABASE_URL` is used in production.

```python
# settings.py
import os
import dj_database_url

DATABASES = {
    "default": dj_database_url.config(
        env="DATABASE_URL",
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=60,          # short: Neon suspends after 5 min idle, Render free sleeps after 15
        conn_health_checks=True,  # re-check a reused connection once per request
    )
}

if DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql":
    # Keep any stricter sslmode already in the URL; otherwise require TLS.
    DATABASES["default"].setdefault("OPTIONS", {}).setdefault("sslmode", "require")

    # Only when DATABASE_URL points at a TRANSACTION-mode pooler
    # (Neon "-pooler" host, Supabase port 6543):
    if os.environ.get("DB_TRANSACTION_POOLER") == "1":
        DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
        DATABASES["default"]["CONN_MAX_AGE"] = 0
```

**SSL**
- Neon and Supabase both document `sslmode=require` ([Neon Django guide][neon-django], [Supabase connecting][sb-connect]).
- Render external connections reject `sslmode=disable`, and internal connections accept `require` ([Render connect][r-connect]).
- The `setdefault` form above follows Neon's guide: it keeps a stricter mode such as `verify-full` when the URL sets one.

**Pooler caveats**
- Django's docs: "Using a connection pooler in transaction pooling mode (e.g. PgBouncer) requires disabling server-side cursors for that connection", via `DISABLE_SERVER_SIDE_CURSORS = True` ([Django databases][dj-db]).
- With a transaction-mode pooler, Neon's guide keeps `conn_max_age=300` plus health checks. Setting it to 0 is the conservative choice: the pooler already reuses server connections.
- psycopg 3.1.8+ defaults to client-side binding ([Django databases][dj-db]). That avoids the transaction-pooler limitation on prepared statements, so do **not** set `server_side_binding`.
- Do not combine Django's own `OPTIONS["pool"]` with an external transaction pooler. It is unnecessary at this scale, and Django's docs do not describe its interaction with `CONN_MAX_AGE`.
- Session-mode or direct connections (Neon direct, Supabase session pooler on 5432, Render Postgres) need none of these caveats.

**Migrations on Render free**
- "The pre-deploy command is available for paid web services, private services, and background workers" ([Render deploys][r-deploys]), so it is not available on the free web service.
- Run migrations in the start command: `python manage.py migrate --noinput && gunicorn <project>.wsgi`.
- Migrate over a **direct** or **session** connection. With Neon this means the host without `-pooler`, which is the default if you follow the "direct string everywhere" recommendation. If the app uses the pooled URL, set a second env var such as `DIRECT_DATABASE_URL` and run `DATABASE_URL=$DIRECT_DATABASE_URL python manage.py migrate` in the start command.
- Running migrations in the build command instead depends on the build having network access to the DB. That is **UNCONFIRMED** for Render's internal URL.

**Daily GitHub Actions call**
- Point it at a lightweight view that runs one real query, for example `User.objects.exists()`. That is what keeps Supabase active; for Neon it only proves the database is up.
- GitHub warning: "In a public repository, scheduled workflows are automatically disabled when no repository activity has occurred in 60 days" ([GitHub Actions events][gh-sched]). Over a ~3-month grading window the daily ping can stop on its own unless the repository has a commit within each 60-day period, or the workflow is re-enabled. Scheduled runs "can be delayed" and may be "dropped" under high load. This matters most for Supabase; with Neon a missed ping costs nothing.

---

## Open questions

1. **Supabase:** is one database request a day guaranteed to prevent pausing? The FAQ only says "a few requests per day … is usually enough".
2. **Supabase:** is a card ever asked for at Free sign-up? No primary page says.
3. **Render:** is a card required to create free resources? The docs are silent; forum staff describe a verification step.
4. **Render paid Postgres:** what is the minimum storage size, and is billing prorated if the database runs for only part of a month?
5. **Neon:** what does "automatically archives inactive branches" mean for a Free project's default branch after weeks of low use? Is there any latency when it is first read again?
6. **Neon:** does an idle persistent Django connection (`CONN_MAX_AGE`) stop the compute from scaling to zero? This only affects CU-hours, which are far from the cap here.
7. **Render:** does the build step have network access to a Render Postgres internal URL, as an alternative to migrating in the start command?

---

## Sources
- [neon-price]: https://neon.com/pricing (Free plan: $0, "no credit card required", 1 GB/project, 100 CU-hours, scale to zero after 5 min, "doesn't pause Free projects for inactivity")
- [neon-plans]: https://neon.com/docs/introduction/plans (Free limits, "None of these limits delete your data", 6 h restore window, branch archiving)
- [neon-s2z]: https://neon.com/docs/introduction/scale-to-zero (5-minute suspend, "within a few hundred milliseconds")
- [neon-pool]: https://neon.com/docs/connect/connection-pooling (`-pooler` host, PgBouncer transaction mode, connection limits, direct connections for migrations)
- [neon-django]: https://neon.com/docs/guides/django (connection string, sslmode, conn_max_age, disable_server_side_cursors, migrations over the direct string)
- [neon-regions]: https://neon.com/docs/introduction/regions (AWS region IDs; Azure deprecation and 90-day inactivity deletion)
- [neon-tos]: https://neon.com/terms-of-service
- [sb-price]: https://supabase.com/pricing ("Free projects are paused after 1 week of inactivity", 500 MB, 2 active projects)
- [sb-pause]: https://supabase.com/kb/faqs/platform/free-project-pausing (what counts as activity, warning emails, data kept)
- [sb-upgrade]: https://supabase.com/docs/guides/platform/upgrading (1-year restore window)
- [sb-billing]: https://supabase.com/docs/guides/platform/get-set-up-for-billing ("Paid plans require a credit card to be on file")
- [sb-compute]: https://supabase.com/docs/guides/platform/compute-and-disk (Nano: 0.5 GB, 60 direct / 200 pooler)
- [sb-connect]: https://supabase.com/docs/guides/database/connecting-to-postgres (direct / session / transaction strings, IPv6, sslmode)
- [sb-ipv4]: https://supabase.com/kb/troubleshooting/supabase--your-network-ipv4-and-ipv6-compatibility-cHe3BP (Render listed as IPv4-only)
- [sb-regions]: https://supabase.com/docs/guides/platform/regions
- [sb-terms]: https://supabase.com/terms
- [sb-disc]: https://github.com/orgs/supabase/discussions/51126 (secondary: community answer on what counts as activity)
- [r-free]: https://render.com/docs/free (free Postgres 30-day expiry, 14-day grace, deletion, 1 GB, no backups; free web service spin-down, no disks)
- [r-price]: https://render.com/pricing (Postgres `0.1c-256mb` $6, storage $0.30/GB, web `0.5c-512mb` $7, disk $0.25/GB, Hobby workspace $0)
- [r-connect]: https://render.com/docs/postgresql-creating-connecting (internal/external URLs, TLS, same-region rule)
- [r-backups]: https://render.com/docs/postgresql-backups (PITR 3 days on Hobby; none on Free)
- [r-disks]: https://render.com/docs/disks (paid services only, daily snapshots, single instance)
- [r-deploys]: https://render.com/docs/deploys (pre-deploy command is paid-only)
- [r-regions]: https://render.com/docs/regions (Oregon, Ohio, Virginia, Frankfurt, Singapore)
- [r-aup]: https://render.com/acceptable-use
- [r-sb]: https://render.com/articles/how-to-connect-a-render-service-to-supabase-postgres ("Render doesn't support outbound IPv6")
- Render community forum (secondary, card verification): https://community.render.com/t/web-service-free-tier-credit-card/33811
- [dj-db]: https://docs.djangoproject.com/en/6.0/ref/databases/ (transaction pooling and server-side cursors, CONN_MAX_AGE, CONN_HEALTH_CHECKS, server_side_binding)
- [gh-sched]: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (60-day auto-disable for scheduled workflows in public repos)

[neon-price]: https://neon.com/pricing
[neon-plans]: https://neon.com/docs/introduction/plans
[neon-s2z]: https://neon.com/docs/introduction/scale-to-zero
[neon-pool]: https://neon.com/docs/connect/connection-pooling
[neon-django]: https://neon.com/docs/guides/django
[neon-regions]: https://neon.com/docs/introduction/regions
[neon-tos]: https://neon.com/terms-of-service
[sb-price]: https://supabase.com/pricing
[sb-pause]: https://supabase.com/kb/faqs/platform/free-project-pausing
[sb-upgrade]: https://supabase.com/docs/guides/platform/upgrading
[sb-billing]: https://supabase.com/docs/guides/platform/get-set-up-for-billing
[sb-compute]: https://supabase.com/docs/guides/platform/compute-and-disk
[sb-connect]: https://supabase.com/docs/guides/database/connecting-to-postgres
[sb-ipv4]: https://supabase.com/kb/troubleshooting/supabase--your-network-ipv4-and-ipv6-compatibility-cHe3BP
[sb-regions]: https://supabase.com/docs/guides/platform/regions
[sb-terms]: https://supabase.com/terms
[sb-disc]: https://github.com/orgs/supabase/discussions/51126
[r-free]: https://render.com/docs/free
[r-price]: https://render.com/pricing
[r-connect]: https://render.com/docs/postgresql-creating-connecting
[r-backups]: https://render.com/docs/postgresql-backups
[r-disks]: https://render.com/docs/disks
[r-deploys]: https://render.com/docs/deploys
[r-regions]: https://render.com/docs/regions
[r-aup]: https://render.com/acceptable-use
[r-sb]: https://render.com/articles/how-to-connect-a-render-service-to-supabase-postgres
[dj-db]: https://docs.djangoproject.com/en/6.0/ref/databases/
[gh-sched]: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
