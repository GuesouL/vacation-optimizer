# Putting the app online

Goal: a real web address, so a link you send (an invite, or a view-only link) opens for anyone,
not just on your computer.

```
Browser ──► Vercel (the Next.js site, signs people in)
               │  15-minute token, same shared secret
               ▼
            Render (the FastAPI container: runs migrations, then serves)
               │  DATABASE_URL
               ▼
            Neon (Postgres)
```

Three small services instead of one big one, because each does one job and has a free tier:
Vercel is built for Next.js, Render runs any container, Neon is managed Postgres.
You trade a few more dashboards for no servers to maintain.

I can't open those dashboards for you, so the field names below may have moved a little.
The values to enter will not change. Do the steps in order: each one produces a value the next needs.

## 0. Make two secrets (and keep them in a password manager)

```
openssl rand -base64 32     # run twice
```
- `API_TOKEN_SECRET`: one value, entered on **both** Render and Vercel. It is the shared badge-printer key.
- `AUTH_SECRET`: the second value, Vercel only. It encrypts the sign-in cookie.

Use different values from the ones on your laptop. A secret you've typed into a chat or a screenshot is a used secret.

## 1. Database: Neon

1. Create a project (Postgres 16). Copy the **direct** connection string (not the "pooled" one).
   Migrations run through it, and the pooler can interfere with them.
2. It looks like `postgresql://user:pass@ep-xxx.neon.tech/neondb?sslmode=require`.
   Keep `sslmode=require`: it encrypts the connection. The app rewrites the start of the URL to name its
   driver (`db.py: normalize_database_url`), so paste it exactly as given.

## 2. API: Render

1. New **Web Service** from the GitHub repo. Set the **Root Directory** to `backend` and the language to **Docker**
   (it finds `backend/Dockerfile`). If the form asks for the Dockerfile path, use the one that points at that file.
2. Health check path: `/health`.
3. Environment variables:

| Name | Value |
|---|---|
| `DATABASE_URL` | the Neon string from step 1 |
| `API_TOKEN_SECRET` | the shared secret from step 0 |
| `ALLOWED_ORIGINS` | your Vercel address from step 3, e.g. `https://vacation-optimizer.vercel.app` (no trailing slash; separate several with commas). Set it after step 3 and redeploy. |

4. Deploy. On every start the container runs `alembic upgrade head`, then the server. Keep it to **one instance**:
   two copies starting at once would both try to migrate.
5. Check `https://<your-api>.onrender.com/health` returns `{"status":"ok"}`.

The free tier sleeps after a quiet spell, so the first request can take about a minute. That's the cost of free.

## 3. Site: Vercel

1. Import the repo. Set the **Root Directory** to `frontend`. The framework is detected as Next.js.
2. Environment variables:

| Name | Value |
|---|---|
| `AUTH_SECRET` | the second secret from step 0 |
| `API_TOKEN_SECRET` | the same shared secret as Render |
| `NEXT_PUBLIC_API_URL` | your Render address, e.g. `https://vacation-optimizer-api.onrender.com` |
| `AUTH_GOOGLE_ID`, `AUTH_GOOGLE_SECRET` | from Google (step 4) |

Do **not** set `AUTH_DEV_LOGIN`. A production build ignores it anyway, but not setting it is the second lock.

`NEXT_PUBLIC_` values are baked into the page when it is built, so after changing `NEXT_PUBLIC_API_URL`
you must redeploy, not just restart.

## 4. Google sign-in

In the Google Cloud console, on the OAuth client you already made:
- Add the **authorized redirect URI** `https://<your-vercel-address>/api/auth/callback/google`
  (keep the localhost one, Google allows several).
- On the consent screen, either add your friends' emails as **test users**, or **publish** the app.
  Our basic scopes (email, profile) don't need Google's full review.

## 5. Go back and close the loop

Set `ALLOWED_ORIGINS` on Render to the real Vercel address, and redeploy Render. Until then the browser
will block the site from calling the API (CORS), and you'll see failed requests in the browser console.

## 6. Prove it works

1. Open the Vercel address in a **private window** and sign in with Google.
2. Add a partner and a kid, and save a trip.
3. Make an invite link, then open it in a different browser signed in as someone else. Accept it.

If the page says it can't reach the server, open the browser console first: a CORS message means step 5,
a 401 means the two `API_TOKEN_SECRET` values differ, a 500 saying the secret isn't set means Render is missing it.

## 7. Monthly reminder email (optional)

On the 25th of each month, people who turned on "Monthly email" in Settings get their PTO left and the best breaks starting next month.

1. **Resend** (resend.com, free tier): create an account, then **API Keys** and **Create API Key**. Until you verify your own
   domain, Resend only sends *from* `onboarding@resend.dev` and only *to* your own signup email, which is fine for a first test.
2. **Render** environment variables on the API: `RESEND_API_KEY` (the key), `REMINDER_FROM` (e.g. `BridgeDay <onboarding@resend.dev>`),
   `CRON_SECRET` (a new random string: `openssl rand -base64 32`), and `APP_URL` (your Vercel address). Redeploy.
3. **GitHub** repository secrets (Settings, Secrets and variables, Actions): `API_URL` (your Render address, no trailing slash) and the same `CRON_SECRET`.
4. Test it: turn the switch on in Settings, then GitHub **Actions**, **monthly reminders**, **Run workflow**. Running it twice in one month
   sends only once (each account remembers its last month).

Why a GitHub schedule and not a timer inside the API: Render's free tier sleeps when idle, and a sleeping server can't keep time.

**Book-by alerts** use the same switch, secrets and Resend setup. Every Monday, `.github/workflows/deadline-alerts.yml` asks the
API for `/internal/send-deadline-alerts`: anyone whose best bridge starts in four weeks (and isn't saved as a trip yet) gets one
email with the date to ask for it off (two weeks before). Most weeks nobody qualifies, and a green run with `"sent": 0` is normal.
Test it with **Actions**, **book-by alerts**, **Run workflow**.

## 7b. Email-code sign-in

Anyone can sign in with a 6-digit code sent to their email, instead of Google. It uses the same Resend setup as reminders, so
it needs `RESEND_API_KEY` and a verified `REMINDER_FROM` domain on Render (step 8.5), or codes only reach your own address.
Nothing to set on Vercel. Optional on Render: `LOGIN_CODES_PER_HOUR` (default 60), a ceiling on codes for everyone per hour
that protects the Resend quota (free plan: 100 emails a day) if someone scripts the form.

## 8. Custom domain (optional)

The live app runs at `bridgeday.app` (bought at Cloudflare Registrar; Cloudflare also hosts its DNS). The `vercel.app`
address still works. The rule for a domain change is **add, don't replace**: put the new address next to the old one
everywhere, prove it works, and only then think about removing the old one.

1. **Vercel**, Settings, Domains: add `bridgeday.app` and `www.bridgeday.app`. Connect `bridgeday.app` to the project and set
   `www` to **redirect (308) to `bridgeday.app`**. Don't let both redirect: Vercel may suggest making www the main one, and then
   sign-in sends Google a `www` address it doesn't know (`redirect_uri_mismatch`).
2. **Cloudflare**, DNS: add the A and CNAME records Vercel shows, with the proxy set to **DNS only** (grey cloud). An orange
   (proxied) record stops Vercel from getting its HTTPS certificate. `.app` only loads over HTTPS, so nothing opens until it's issued.
3. **Google**, the OAuth client: add the redirect URI `https://bridgeday.app/api/auth/callback/google`, and `bridgeday.app`
   as an authorized domain on the consent screen. Keep the old entries.
4. **Render**: `ALLOWED_ORIGINS` = `https://bridgeday.app,https://vacation-optimizer-gilt.vercel.app` (comma, **no spaces**: the
   API splits on the comma without trimming) and `APP_URL` = `https://bridgeday.app`. Redeploy.
5. **Resend**, Domains: add `bridgeday.app` and let it set up the Cloudflare records (MX + SPF TXT on `send`, DKIM TXT on
   `resend._domainkey`; a `_dmarc` TXT of `v=DMARC1; p=none;` is a good extra). Once it's verified, set
   `REMINDER_FROM` = `BridgeDay <reminders@bridgeday.app>` on Render and redeploy. Now reminders reach anyone, not just you.

No code changes: invite links are built from the address you're on, so links made on `bridgeday.app` point there.
The API still lives at its `onrender.com` address; giving it `api.bridgeday.app` would also mean changing
`NEXT_PUBLIC_API_URL` (and rebuilding Vercel) and the GitHub `API_URL` secret.

## 9. School districts and PDF calendars (optional)

**District list.** "Add a kid" searches every US school district. The list comes from the
federal NCES "LEA Directory" file and is loaded by a script, once a year:

1. Download the newest LEA Directory CSV from https://nces.ed.gov/ccd/files.asp and unzip it.
2. From `backend/`: `DATABASE_URL=<Neon direct URL> uv run python scripts/import_districts.py <file>.csv`.
   Safe to re-run: districts are matched on their federal id, so nothing is duplicated.

**Reading scanned PDFs.** PDFs with real text are read for free. Scans and shaded month grids
are read by Claude Haiku (about $0.001 per calendar), and only if a key is set:

1. At https://console.anthropic.com create an API key, add billing, and set a **monthly spend
   limit** (e.g. $5) under Limits. That limit is the hard ceiling: the API stops at it.
2. **Render** environment variable: `ANTHROPIC_API_KEY`. Optional, with their defaults:
   `PDF_AI_DAILY_PER_ACCOUNT=5` (AI reads per account per day) and `PDF_AI_MONTHLY_LIMIT=2000`
   (AI reads per month for everyone). Redeploy.
3. Without the key, everything still works: scanned PDFs just say they can't be read
   automatically yet, and people type the dates in.
4. **Keys expire.** The console sets an expiry date on each key (30 days by default when this
   was written). When it passes, uploads say "the calendar reader is switched off right now"
   and Render's logs show `Anthropic login failed`. Fix: create a new key, paste it into
   Render, redeploy. To stop doing that every month, use OIDC instead (next part).

**Logging in without a key (OIDC). Needs a paid Render workspace.** Render's "Managed Auth
with OpenID Connect" is only on Pro workspaces or higher. On the free/Hobby plan Render never
adds `ANTHROPIC_IDENTITY_TOKEN_FILE`, and the startup log says
`PDF AI reader: OFF, missing ANTHROPIC_IDENTITY_TOKEN_FILE`. Until the workspace is upgraded,
stay on the API key and replace it before it expires (step 4 above). If you upgrade later: Instead of a stored
key, Render proves "I am the BridgeDay server" with a short-lived signed token, and Anthropic
swaps it for a short-lived API token. Nothing long-lived exists to leak, expire or rotate.
Render offers this on the Anthropic key's page ("Use OIDC").

1. Follow Render's "Use OIDC" setup. In the Anthropic console that means registering Render as
   a trusted issuer and creating a federation rule (who may log in, into which workspace).
2. The anthropic library reads these Render variables on its own:
   `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_ORGANIZATION_ID`, and the identity token as
   `ANTHROPIC_IDENTITY_TOKEN_FILE` (a path) or `ANTHROPIC_IDENTITY_TOKEN`. Optional:
   `ANTHROPIC_SERVICE_ACCOUNT_ID`, `ANTHROPIC_WORKSPACE_ID`. If Render names them differently,
   copy their values into these names.
3. **Delete `ANTHROPIC_API_KEY` from Render** (a key, if present, wins over OIDC), redeploy,
   upload a scanned PDF, then delete the old key in the Anthropic console.

The same file is never read twice: what each PDF said is kept by its SHA-256 fingerprint
(table `pdf_read`), never the file itself.

## 10. Nightly backups

`.github/workflows/backup.yml` dumps the whole database every night at 1 AM Pacific,
encrypts it, and keeps it 30 days as a workflow artifact. It skips (with a note) until
both secrets exist.

1. Make a passphrase: `openssl rand -base64 32`. Save it in your password manager first:
   without it the backups can't be opened, by anyone, ever.
2. GitHub > repo > Settings > Secrets and variables > Actions > New repository secret:
   - `BACKUP_PASSPHRASE`: that phrase
   - `BACKUP_DATABASE_URL`: Neon's **direct** connection string (the one Render uses),
     but starting `postgresql://` (drop the `+psycopg` part if it's there)
3. Actions tab > nightly database backup > Run workflow. A green run with a file under
   Artifacts means it works.

**Restore** (only after a real accident; this overwrites what's there):

```
gpg --decrypt bridgeday-2026-12-02.dump.gpg > db.dump        # asks for the passphrase
pg_restore --clean --if-exists --no-owner --dbname "$NEON_DIRECT_URL" db.dump
```

Practice once on a throwaway Neon branch, so the first restore isn't during an emergency.

## 11. Error alerts (Sentry)

The API sends crash reports to Sentry when `SENTRY_DSN` is set; without it, nothing is sent.
Reports leave out request bodies, headers, user info and variable values (see
`backend/src/vacation_optimizer/monitoring.py`).

1. Make a free account at sentry.io, create a **Python / FastAPI** project, copy its DSN.
2. Render > the API > Environment: add `SENTRY_DSN`, save, redeploy.
3. Render's Logs show `Error reports to Sentry: on`. Sentry emails you on each new error.

## 12. Limits on the public "Try it" search

`POST /try/search` needs no sign-in, so it's rate-limited in memory: 20 searches a minute
per visitor and 600 a minute in total. Change with `TRY_PER_MINUTE_PER_IP` and
`TRY_PER_MINUTE_TOTAL` on Render. Visitors over the limit see "Wait a minute and try again".

## What this doesn't cover yet

- Uptime checks. A free monitor (UptimeRobot, Better Stack) pinging `https://bridgeday.app`
  and the API's `/health` every few minutes emails you when either is down.
- A staging copy. This is one live copy: test changes on your laptop first.
