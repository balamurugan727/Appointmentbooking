# Appointment Booking Management System (FastAPI + MongoDB)

Backend implementation based on the supplied 10-page project PDF. Includes three role-specific login endpoints, JWT access/refresh tokens, role-based permissions, CRUD APIs, provider availability, appointment booking, duplicate-slot protection, pagination/search, background notification hooks, upload validation, request logging and a smoke test.

## Python version note
The requested version `Python 3.16.4` is not a currently established Python release identifier. This project uses modern Python 3 syntax and dependencies targeting Python 3.11+ (including current supported Python releases). Use `python --version` to check your installed version. Do not force a non-existent interpreter version.

## Setup
1. Install Python 3.11 or newer and MongoDB Community Server, or use a MongoDB Atlas connection string.
2. Create and activate a virtual environment:
   - Windows: `py -3 -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
3. Install: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env`, then change `JWT_SECRET` and `ADMIN_PASSWORD`. Set `MONGODB_URL` if needed.
5. Start MongoDB.
6. Run from the project root: `uvicorn app.main:app --reload`
7. Open Swagger: http://127.0.0.1:8000/docs

On first startup, an admin account is seeded from `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env`.

## Three logins
- `POST /api/auth/login/customer`
- `POST /api/auth/login/provider`
- `POST /api/auth/login/admin`

Customer/provider accounts are created using `POST /api/auth/register` with role `customer` or `provider`. Public registration cannot create admins. The admin account is seeded from environment settings.

After login, copy `access_token`. In Swagger click **Authorize** and paste the token (normally paste only the token; Swagger's HTTP Bearer scheme adds `Bearer`). Protected routes then enforce role permissions from the JWT and database user record. Refresh via `POST /api/auth/refresh` with `{"refresh_token":"..."}`.

## Role permissions
- **Customer:** register/login, view active services/providers/availability, create and view own appointments, edit own pending appointment, cancel own appointment.
- **Provider:** provider login, manage provider availability, view only appointments belonging to the provider profile linked by `providers.user_id`, accept/reject/complete those requests, manage own provider profile where linked.
- **Admin:** user management, service CRUD, provider CRUD, view all appointments and update appointment statuses.

## Provider profile setup
When a user registers with role `provider`, the API automatically creates a linked provider profile. The `providers.user_id` field is set to the provider user's MongoDB ObjectId string. An admin can then assign services to that profile through `PUT /api/providers/{provider_id}`. The provider can use the profile ID when creating availability.

## Main endpoints
- Auth: `/api/auth/register`, `/api/auth/login/{customer|provider|admin}`, `/api/auth/refresh`, `/api/auth/logout`, `/api/auth/me`
- Users: `/api/users`
- Services: `/api/services`
- Providers: `/api/providers`
- Availability: `POST /api/availability?provider_id=<id>`, `GET /api/availability/{provider_id}`
- Appointments: `/api/appointments`

## Example flow
1. Register a customer and a provider using `/api/auth/register` (provider profile is created automatically).
2. Login as admin and create a service using `POST /api/services`.
3. Admin assigns the service ID to the provider profile using `PUT /api/providers/{provider-profile-id}`.
4. Provider adds availability using `POST /api/availability?provider_id=<provider-profile-id>`.
5. Customer books using `POST /api/appointments`.
6. Provider confirms/rejects using `PATCH /api/appointments/{id}/status`.
7. Customer checks/cancels own booking.

## Notes and limitations
- MongoDB unique partial index prevents duplicate active bookings for the same provider/date/start time. Existing conflicting data can prevent index creation; clean duplicates first.
- Appointment matching expects the booking start time to match a unique provider slot start time. Availability entries can represent a larger interval, but bookings should be created with a consistent slot start.
- `/api/auth/logout` is stateless: discard tokens on the client. For immediate server-side revocation, add a token denylist or rotate refresh tokens.
- Background notifications currently log to console; wire an email/SMS provider for real delivery.
- File upload validates extension and size; production should also validate MIME/content and store files outside the app server.
- This is a development starter, not a production-hardened deployment. Add rate limiting, stronger audit logging, token revocation, stricter ownership checks and integration tests before production.
- Run tests: `pytest`
