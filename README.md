# QuickGigs

A modern freelance gig marketplace built with Django 5. Employers post
short-term projects, freelancers apply with cover letters, and featured
listings are upgraded via Stripe Checkout.

```
        ┌──────────┐  post gigs        ┌──────────────┐
        │ Employer │ ───────────────▶  │              │
        └──────────┘                   │              │
                                       │   QuickGigs  │
        ┌──────────┐  browse + apply   │              │
        │Freelancer│ ◀───────────────▶ │              │
        └──────────┘                   └──────────────┘
                                              │
                                       ┌──────▼──────┐
                                       │   Stripe    │ ← featured-gig payments
                                       └─────────────┘
```

This repo is a ground-up overhaul of an earlier final-year college version.
The old project still lives in git history; everything you see today is the
new shape.

## Highlights

- **Django 5.1** with a single env-driven settings module — no
  platform-specific branches or hardcoded hostnames.
- **Tailwind CSS** compiled ahead of time with the standalone CLI (no Node),
  plus **Alpine.js** for small interactive bits. Fonts and scripts are
  self-hosted, so pages make no third-party requests.
- **Stripe Checkout** for featured-gig upgrades, with a proper
  signature-verified webhook handler that's idempotent on event IDs.
- **Postgres in production**, **sqlite locally** — both driven by a single
  `DATABASE_URL`.
- **Docker image** that runs on any container host, plus docker-compose for
  local development with Postgres.
- **Role rules enforced server-side**: only employers post gigs, only
  freelancers apply. Featured listings expire after 30 days.
- **`seed_demo` command** fills an empty database with demo users and gigs.
- **pytest-django** test suite, fixtures, model/view/form coverage, webhook
  stubs. **83 tests, all green.**
- **Ruff** for linting and formatting; `pyproject.toml` for tool config.

## Quick start

### Local development (no Docker)

```bash
python3 -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo        # optional: demo users + gigs
python manage.py createsuperuser
python manage.py runserver
```

The demo accounts are `demo_employer` and `demo_freelancer`, password
`quickgigs-demo`.

Or use the Makefile shortcuts (`make help` lists them all):

```bash
make dev    # install deps + migrate
make run    # start the dev server
make test   # run the test suite
make lint   # ruff check
```

### Local development (Docker)

```bash
cp .env.example .env
docker compose up --build
```

Web on <http://localhost:8000>, Postgres on `localhost:5432`. Create an admin
user inside the container:

```bash
docker compose exec web ./scripts/entrypoint.sh manage createsuperuser
```

## Configuration

Every setting is read from environment variables. `.env.example` documents
the full list. The important ones:

| Variable                      | Purpose                                       |
| ----------------------------- | --------------------------------------------- |
| `DJANGO_SECRET_KEY`           | Required. Generate with `secrets.token_urlsafe(64)`. |
| `DJANGO_DEBUG`                | `False` in production — toggles all security headers. |
| `DJANGO_ALLOWED_HOSTS`        | Comma-separated hostnames.                    |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated. Include the scheme.          |
| `DATABASE_URL`                | e.g. `postgres://user:pass@host:5432/db`.     |
| `STRIPE_PUBLISHABLE_KEY`      | Optional — payments disable if blank.         |
| `STRIPE_SECRET_KEY`           | Optional — payments disable if blank.         |
| `STRIPE_WEBHOOK_SECRET`       | Required for `/payments/webhook/` to work.    |
| `FEATURED_GIG_PRICE`          | GBP. Defaults to 9.99.                        |
| `SHOW_DEMO_LOGINS`            | `True` shows the demo logins on the sign-in page. |
| `GUNICORN_WORKERS`            | Docker only. Defaults to 2.                   |

## Project layout

```
quickgigs-django/
├── accounts/          # Profiles, signup, role selection (employer | freelancer)
├── assets/            # Tailwind input CSS (compiled to static/css/app.css)
├── core/              # Home, about, contact, context processors, seed_demo
├── gigs/              # Gig postings + applications (core domain)
├── payments/          # Stripe Checkout + webhook (idempotent)
├── quickgigs_project/ # Settings, URLs, WSGI/ASGI
├── templates/         # Project-level templates (base + partials)
├── scripts/           # entrypoint.sh
├── Dockerfile         # Multi-stage, non-root, slim
├── docker-compose.yml # web + Postgres
├── static/            # Compiled CSS, Alpine.js, Inter font (committed)
├── tailwind.config.js # Tailwind theme + content paths
├── Makefile           # Common developer commands (`make help`)
├── pyproject.toml     # Tool config (ruff, pytest, coverage)
├── conftest.py        # Shared pytest fixtures
├── requirements.txt   # Production deps
└── requirements-dev.txt
```

## Front-end assets

CSS is compiled ahead of time; the result (`static/css/app.css`) is committed,
so servers never need Tailwind installed.

```bash
make assets      # first time: download Tailwind CLI, Alpine.js, Inter; build CSS
make css         # rebuild after changing templates or forms.py classes
make css-watch   # rebuild on every save while developing
```

## Deploying

The app needs a Python web process and a database. Anything that sets the
environment variables above will do. Two free options:

**Container host + hosted Postgres** (e.g. Koyeb + Neon):

1. Create a free Postgres database (e.g. on Neon) and copy its connection
   string.
2. On the container host, deploy this repo using the `Dockerfile`. Static
   files are collected at build time; migrations run on start-up.
3. Set `DATABASE_URL`, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`,
   `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`,
   `DJANGO_SECURE_SSL_REDIRECT=True` and (optionally) the `STRIPE_*` keys.
4. Load demo data once from your machine:
   `DATABASE_URL="postgres://…" python manage.py seed_demo`.

**Python host with sqlite** (e.g. PythonAnywhere): clone the repo, install
`requirements.txt` into a virtualenv, point the host's WSGI config at
`quickgigs_project.wsgi`, set the variables above (leave `DATABASE_URL` unset
to use sqlite), then run `migrate`, `collectstatic` and `seed_demo`.

To create an admin user on a host without a shell, run `createsuperuser`
locally with `DATABASE_URL` pointed at the production database.

## Stripe webhook (local development)

Forward Stripe events to your local server with the Stripe CLI:

```bash
stripe listen --forward-to localhost:8000/payments/webhook/
```

Copy the printed `whsec_…` into your `.env` as `STRIPE_WEBHOOK_SECRET` and
restart the server. Now real test payments flip the gig to `is_featured=True`
via the webhook (the success page is just a UX confirmation).

## Tests

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) runs on
every push and pull request: ruff, a missing-migration check, migrations and
`seed_demo` on a fresh Postgres, the test suite, `collectstatic`, and a check
that `static/css/app.css` matches the templates.

Never edit a migration that has already been applied somewhere; add a new one.

```bash
pytest               # all tests
pytest gigs/         # one app
pytest -k webhook    # by keyword
pytest --cov         # with coverage
```

Tests run against an in-memory sqlite DB (settings switches automatically
when pytest is detected).

## What this is not

- A production-ready marketplace. There's no escrow, no messaging, no rating
  system — by design.
- An attempt to solve every freelance-platform problem. It's a focused,
  educational implementation that ships clean.

## License

MIT. See `LICENSE`.
