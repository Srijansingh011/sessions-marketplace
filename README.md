# Prahar: a sessions marketplace

[![CI](https://github.com/Srijansingh011/sessions-marketplace/actions/workflows/ci.yml/badge.svg)](https://github.com/Srijansingh011/sessions-marketplace/actions/workflows/ci.yml)

Sign in with Google or GitHub, browse live wellbeing sessions, and book a seat. Creators publish
sessions and see who booked. Built for the Ahoum full-stack assignment.

**Live site: <https://prahar-sessions.vercel.app>** · [API docs](https://prahar-sessions.vercel.app/api/docs)

To look around, press **Sign in** and pick *Demo user* or *Demo creator*. It runs on free hosting, so the
first visit after a quiet spell can take about a minute.

![Home page](docs/screenshots/home.jpg)

**[Watch the two-minute walkthrough](docs/demo.webm)** (no sound, captions on screen), or jump to
[Run it](#run-it) · [Screenshots](#screenshots) · [Architecture](#architecture) · [API](#api) ·
[Tests](#tests)

| Layer | Choice |
| --- | --- |
| Frontend | React 19, Vite, TypeScript, Tailwind, shadcn/ui, React Bits (client-side only) |
| Backend | Django 5.2, Django REST Framework, SimpleJWT |
| Data | PostgreSQL 17, Redis 7 (rate limits, OAuth state, job queue), MinIO (images) |
| Background | Celery worker (waitlist offers, emails, refund retries) |
| Edge | Nginx reverse proxy, the only container with a published port |
| Bonus | Razorpay payments and refunds, MinIO uploads, rate limiting |

## Run it

You need Docker with Compose.

```sh
git clone https://github.com/Srijansingh011/sessions-marketplace.git
cd sessions-marketplace
cp .env.example .env
docker-compose up --build
```

Open <http://localhost:8080>. Migrations, the storage bucket and sample data are set up on start.
If port 8080 is taken, change `APP_PORT` **and** `PUBLIC_URL` in `.env`.

With the defaults you can use the demo accounts and free sessions straight away. Google, GitHub and
Razorpay switch on when you add their keys and run `docker-compose up -d` again.

## Screenshots

These and the [walkthrough](docs/demo.webm) show the site with its photos. The photos are licensed and not
in this repository, so a fresh clone shows built-in artwork in their place. Everything else is the same.

| | |
| --- | --- |
| ![Catalog](docs/screenshots/sessions.jpg) Catalog with search and filters | ![Session](docs/screenshots/session.jpg) Session page and booking |
| ![Recommendations](docs/screenshots/recommendations.jpg) Recommendations, each with its reason | ![Ticket](docs/screenshots/ticket.jpg) Ticket after booking |
| ![Creator dashboard](docs/screenshots/creator-dashboard.jpg) Creator dashboard | ![My Wellness Journey](docs/screenshots/journey.jpg) My Wellness Journey |
| ![Sign in](docs/screenshots/login.jpg) Sign in with OAuth or a demo account | ![API reference](docs/screenshots/api-docs.jpg) API reference |

<img src="docs/screenshots/home-mobile.jpg" alt="Home page on a phone" width="260">

## OAuth setup

Set up either provider, or both.

**Google**

1. In [Google Cloud Console](https://console.cloud.google.com/apis/credentials), configure the OAuth
   consent screen (External) and add yourself as a test user.
2. Create credentials > OAuth client ID > Web application.
3. Add this authorised redirect URI: `http://localhost:8080/auth/callback/google`
4. Put the values in `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`.

**GitHub**

1. Open [Developer settings > OAuth Apps](https://github.com/settings/developers) > New OAuth App.
2. Homepage: `http://localhost:8080`
3. Authorization callback URL: `http://localhost:8080/auth/callback/github`
4. Generate a secret, then fill in `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`.

Redirect URIs must match `PUBLIC_URL` exactly.

## Razorpay setup (test mode)

1. In the [Razorpay dashboard](https://dashboard.razorpay.com), switch to **Test mode**, then
   Account & Settings > API Keys > Generate.
2. Fill in `RAZORPAY_KEY_ID` (starts with `rzp_test_`) and `RAZORPAY_KEY_SECRET`.
3. Optional, for a public URL: add a webhook to `https://<host>/api/payments/webhook` with the events
   `payment.authorized`, `payment.captured` and `order.paid`, and put its secret in
   `RAZORPAY_WEBHOOK_SECRET`. It confirms bookings when a buyer pays and closes the tab.

Use Razorpay's published test cards or test UPI ids in the payment window.

## Demo flow

1. **Log in.** Click Sign in and use Google or GitHub, or **Demo creator**.
2. **Create a session.** Creator dashboard > New session. Fill it in, add a cover, and publish. (A
   normal account becomes a creator under Profile > Become a creator.)
3. **Book it.** Sign out and sign in as **Demo user**. Pick some interests to get a
   **Recommended for you** row on the home page. Open the session and click Book now. Free
   sessions confirm at once; paid ones open Razorpay.
4. **See both sides.** The ticket is under My bookings, and the creator sees the booking on their
   dashboard. Cancelling frees the seat and refunds any payment.

## Architecture

```
browser -> nginx -+-> /        frontend  (static React build)
                  +-> /api/    backend   (Django + DRF) -> PostgreSQL, Redis, Razorpay
                  +-> /media/  MinIO     (read-only images)

worker (Celery) <- Redis queue <- backend; works on the same PostgreSQL
```

The backend is Django REST Framework with a service and a repository layer. A request passes through:

| Layer | File in each app | Job |
| --- | --- | --- |
| Views (HTTP handling) | `controllers.py` | DRF `APIView` classes: authenticate, check permissions, call a service, choose the status code |
| Serializers (validation and representation) | `serializers.py` | Validate what comes in and shape the JSON that goes out |
| Services | `services.py` | Business rules and transactions |
| Repositories | `repositories.py` | Database queries |
| Models | `models.py` | Tables and constraints |

The view classes are named `...Controller` because they fill the controller role of MVC. In Django's own
terms they are plain DRF views.

```
backend/apps/
  core/       errors, rate limiter, object storage, image processing
  accounts/   users, OAuth, JWT, roles
  catalog/    sessions
  bookings/   booking rules
  payments/   Razorpay orders, verification, webhook, refunds
  waitlist/   the line for full sessions, timed seat offers
  notifications/  in-app messages and emails
  journey/    reviews, private reflections, favourite teachers, My Wellness Journey
frontend/src/
  pages/      one file per screen
  features/   auth state, API queries, profile form
  components/ shared UI; ui/ is shadcn, reactbits/ is React Bits
  lib/        API client, types, formatting, image slots
```

## API

The interactive reference is at <http://localhost:8080/api/docs>, and the OpenAPI file is at
`/api/schema`. To try endpoints there, run **Sign in to a demo account**, copy `access` from the answer
and paste it into **Authorize**. (The page loads Swagger UI from a CDN, so it needs internet access.)

| Area | Endpoints under `/api` |
| --- | --- |
| Sign-in | `GET auth/options` · `POST auth/{provider}/start`, `auth/{provider}/callback`, `auth/demo`, `auth/refresh`, `auth/logout` |
| Profile | `GET PATCH me` · `POST me/avatar`, `me/become-creator` |
| Catalog | `GET sessions`, `sessions/{id}`, `recommendations` |
| Bookings | `GET POST bookings` · `GET bookings/{id}` · `POST bookings/{id}/cancel` |
| Payments | `POST bookings/{id}/checkout`, `payments/verify`, `payments/webhook` |
| Waitlist | `GET POST waitlist` · `DELETE waitlist/{session_id}` |
| Creators only | `GET POST creator/sessions` · `GET PATCH DELETE creator/sessions/{id}` · `POST creator/sessions/{id}/cover`, `creator/sessions/{id}/cancel` · `GET creator/bookings`, `creator/overview` |
| After a session | `GET journey` · `PUT DELETE bookings/{id}/review` · `PUT bookings/{id}/reflection` · `GET creators/{id}/reviews` · `GET favourites` · `PUT DELETE favourites/{creator_id}` |
| Notifications | `GET notifications` · `POST notifications/read` |

Every failed request answers with `{"error": {"code", "message", "fields"?}}`.

## Tests

84 backend tests cover **91%** of the backend's statements, against real PostgreSQL and Redis. Razorpay's
HTTP API is replaced by a fake, but signatures go through the real code.

| Claim | Checked by |
| --- | --- |
| Two people after the last seat: one gets it, the other gets a 409 | `LastSeatTests`, with truly parallel requests |
| Cancelling refunds the payment, whether the guest or the creator cancels | `PaidBookingTests` |
| A failed refund is retried, and never paid twice | `PaidBookingTests` |
| Adding seats offers them to the waitlist first | `OfferTests` |
| Normal users and visitors are refused on **every** creator endpoint | `RoleTests`, which walks the whole URL map |
| Forged or mismatched payments never confirm a booking | `PaidBookingTests` |
| Private reflections never reach anyone else | `ReflectionTests` |
| Every endpoint is in the API reference | `ApiDocsTests` |

Least covered are the calls to Google and GitHub (68%), object storage (59%) and the live Razorpay client
(76%), because the tests don't call outside services. There are no automated frontend tests beyond the
type check, lint and build.

[GitHub Actions](.github/workflows/ci.yml) runs on every push: the backend tests with coverage (it fails
below 85%), the frontend lint and build, and the whole stack from `.env.example`. That last job starts
Docker Compose with no OAuth keys and uses the app from outside with `scripts/smoke_test.py`.

```sh
# Backend tests, with the stack running
docker-compose exec backend python manage.py test tests

# The same with coverage
docker-compose exec -u root backend sh -c "pip install -r requirements-dev.txt && coverage run manage.py test tests && coverage report"

# Use a freshly started stack from the outside (adds a session to its data)
python scripts/smoke_test.py http://localhost:8080
```

## Design notes

### Decisions worth knowing

- **Tokens.** The access JWT lasts 15 minutes and stays in memory. The refresh token is an HttpOnly
  cookie that rotates on every use. OAuth uses PKCE plus a one-time state tied to the browser.
- **Roles.** The API checks the role in the database on every request, not the one in the token.
  Creators can also book, but not their own sessions.
- **No overselling.** Booking locks the session row before counting seats, and a unique constraint
  allows one live booking per person per session.
- **Payments.** An unpaid seat is held for 10 minutes. A booking is confirmed only after the
  signature, order, amount and capture status all check out with Razorpay. If someone pays after
  their seat has gone, the money is refunded automatically.
- **Failed refunds** stay marked, and the worker retries them every 5 minutes. To retry at once, run
  `docker-compose exec backend python manage.py process_refunds`.
- **Uploads** are decoded and re-encoded to WebP, so only real images reach storage.
- **MinIO image.** MinIO withdrew its official Docker images, so this uses Chainguard's build,
  pinned by digest.

### Waitlist

When a session is full, people can join a waitlist instead of leaving. When a seat frees up:

1. The seat is offered to the first person in line, **in the same transaction** that freed it.
2. They get a notification in the app and by email, and `WAITLIST_OFFER_MINUTES` (15) to claim it.
3. If they pass or the time runs out, the offer moves to the next person.
4. For a paid session, claiming starts the usual payment hold. If they don't pay, the seat moves on.

A seat can free up through a cancellation, an unpaid hold running out, or the creator adding seats.

- **Nobody can jump the line.** An open offer counts as a taken seat, and new visitors can book only
  once the line is empty. Every step takes the session's row lock, so simultaneous requests queue up.
- **PostgreSQL holds the queue; Redis only carries jobs.** The worker looks for stalled lines every 10
  seconds, and each step is safe to repeat, so a restart of Redis or the worker loses nobody's place.
- **Email** is printed in the worker's log until `EMAIL_HOST` is set (`docker-compose logs worker`).

To try it: sign in as **Demo user**, open **Tea in Silence** (it starts full) and join the waitlist.
Then, in a private window, sign in as **Demo creator** and raise that session's seats from 1 to 2. The
demo user is offered the new seat within seconds.

### After a session

When a session ends, the worker asks everyone who had a seat how it was. They can then:

- **Rate and review** it. Only people with a confirmed seat in a finished session can. Sessions happen
  once, so reviews and the average rating are shown on all of that teacher's sessions.
- **Write a private reflection.** The API sends it only to its writer, never to the teacher or in public
  reviews, and tests check this.
- **Save the teacher as a favourite**, which also moves their sessions up in the recommendations.
- **Book another session** with the same teacher.

**My Wellness Journey** adds it all up by month: sessions, time, teachers, time per practice and recent
activity. The app can't see who joined the meeting link, so a confirmed seat in a finished session
counts as attended. **Demo user** starts with a few finished sample sessions.

### Time of day

A *prahar* is one of eight three-hour watches of the day. On the landing page,
visitors can pick one to filter the sessions
(`GET /api/sessions?prahar=1&tz=Asia/Kolkata`; the first prahar starts at 6 am in that time zone).

### Recommendations

Signed-in people pick interests (asked once on the home page, editable under Profile). The API then
ranks upcoming sessions they can still book and returns the best three, each with its reason, such as
"Matches your goal: better sleep".

It is a transparent scoring step rather than a trained model, which suits a new marketplace with
little booking history. Points come from the session's category, from words in its title, summary and
description, from categories the person booked before, and from teachers they saved. The rules are in
`backend/apps/catalog/recommendations.py`; interests are private and never appear on public profiles.

### Rate limiting: token bucket or leaky bucket?

A **token bucket** lets a client save up a small burst and then holds it to a steady average. A
**leaky bucket** drains at a constant rate, which smooths traffic for whatever sits behind it.

For a user-facing API the token bucket fits better: opening a page fires several requests at once,
which is normal and should not be punished. The leaky bucket is the better choice for protecting
something that needs an even flow. This project uses each where it fits:

- **Token bucket** in the API, per user (or per IP when signed out) and per endpoint group. It is
  an atomic Redis script, in `backend/apps/core/ratelimit.py`.
- **Leaky bucket** in Nginx (`limit_req`), a coarse per-IP limit at the edge.

| Group | Burst | Refill per minute |
| --- | --- | --- |
| Sign-in | 10 | 10 |
| Book and cancel | 10 | 20 |
| Payments | 15 | 30 |
| Image uploads | 5 | 10 |
| Everything else | 120 | 240 |

## Images

Session covers and avatars are uploaded in the app. The site's own photos are licensed, so they are
not in this repository, and built-in artwork takes their place. To use your own, put files in
`frontend/public/images/` with the names listed in `frontend/src/lib/images.ts`. Git ignores them.

| Slot | Size | Notes |
| --- | --- | --- |
| `hero` | 2000 x 1100 | Fills the opening screen, behind the crystal ball |
| `login` | 1200 x 1320 | Cut to the arch on the sign-in page |
| `teach` | 2000 x 800 | Behind "Do you teach?" on the landing page |
| `categories.*` (six lists) | 1600 x 1000 | Used when a session has no cover. Sessions take turns through the list |

## Development

```sh
# Frontend with hot reload, using the API from the running stack
cd frontend && npm install && npm run dev
```

## Free hosting

The app also runs on free plans: the website on Vercel, the API with its background jobs and Redis on
Render, and PostgreSQL and the images on Supabase. Vercel passes `/api` on to Render, so the browser
still sees one site and the sign-in cookie stays first-party.

1. **Supabase:** create a project with the Data API switched off, a public storage bucket named
   `media`, and an S3 access key.
2. **Render:** New → Blueprint, and pick this repository. `render.yaml` sets everything up and asks for
   the values it can't know. `DATABASE_URL` is Supabase's *session pooler* address, and
   `S3_PUBLIC_URL` is `https://PROJECT.supabase.co/storage/v1/object/public/media`.
3. **Vercel:** put your Render address in `frontend/vercel.json`, then run `npx vercel --prod` in
   `frontend/`. Add `PROXY_SECRET` there with the value Render generated, and deploy once more.
4. Set `PUBLIC_URL` on Render to the Vercel address, and use that address in your OAuth apps.

Pushing to GitHub doesn't redeploy the website (see the root `vercel.json`): the licensed photos aren't in
the repository, so it is deployed from a computer that has them.

What differs from Docker Compose: Render sleeps after 15 quiet minutes and needs about a minute to wake,
and background jobs pause meanwhile. Nginx is not in front, so only the token bucket limits requests.
Render's free plan blocks SMTP, so emails are printed in the log.

## Going to production

One Linux server with 2 GB of memory runs everything. `docker-compose.prod.yml` adds Caddy, which gets
and renews the HTTPS certificate, and leaves ports 80 and 443 as the only open ones.

1. Point your domain's DNS A record at the server, and allow ports 22, 80 and 443 in its firewall.
2. On the server, install Docker and get the code:

   ```sh
   curl -fsSL https://get.docker.com | sh
   git clone https://github.com/Srijansingh011/sessions-marketplace.git
   cd sessions-marketplace
   ```

3. Write a `.env` with fresh random secrets, and start:

   ```sh
   sh scripts/make_env.sh your-domain.example
   docker compose up -d --build
   ```

4. Add `https://your-domain.example/auth/callback/google` (and `/github`) to your OAuth apps, put the
   keys in `.env`, and run `docker compose up -d` again.

Demo sign-in and sample data stay on, so that evaluators can look around. For real use, set
`ENABLE_DEMO_LOGIN` and `SEED_DEMO_DATA` to `false`: anyone can sign in to the demo accounts.

To update, run `git pull && docker compose up -d --build`.
