# CloudDesk

[![CI](https://github.com/chanchalpatidar26/clouddesk/actions/workflows/ci.yml/badge.svg)](https://github.com/chanchalpatidar26/clouddesk/actions/workflows/ci.yml)

A cloud-based IT support and helpdesk management system built with Django.

Employees raise IT tickets, support agents resolve them, and managers track how the team is doing. The interface is a responsive, light-theme design system written with plain HTML, CSS and vanilla JavaScript (no Bootstrap, React, Angular or Vue).

## Features

- **Employee self sign-up**, with role-based access for three roles
- **Tickets:** create, search, filter by status and priority, pagination, and a detail page
- **Comments** on every ticket
- **Ticket management** for agents and admins: change status and priority, assign to an agent
- **Assigned to Me** view for agents
- **In-app notifications** with an unread counter (ticket resolved or closed, ticket assigned, new comment)
- **Knowledge Base** with search and category filter; agents and admins publish articles
- **Dashboard** with KPI cards and recent tickets, scoped to the user's role
- **Reports** (admin): tickets by status, priority and category, plus agent workload
- **Users & Teams** (admin): search users and change roles
- **Settings:** edit profile and change password
- **Responsive layout:** desktop sidebar, tablet icon rail, mobile drawer and ticket cards

## Roles

| Role | What they can do |
|---|---|
| Employee | Raise tickets, see only their own tickets, comment, read the Knowledge Base |
| IT Support Agent | See all tickets, update status and priority, assign tickets, write Knowledge Base articles |
| Admin / Manager | Everything an agent can do, plus Reports and Users & Teams |

People who sign up on their own are always Employees. Only an admin can promote someone to Agent or Admin.

## Tech stack

| Area | Technology |
|---|---|
| Backend | Python, Django 5.2, Gunicorn |
| Frontend | Django templates, HTML, CSS, vanilla JavaScript |
| Database | SQLite for local development, PostgreSQL in Docker and in the cloud |
| Static files | WhiteNoise |
| DevOps | Docker, Docker Compose, GitHub Actions (AWS deployment planned) |

## Getting started (local)

Requirements: Python 3.10 or newer and Git.

```bash
git clone https://github.com/chanchalpatidar26/clouddesk.git
cd clouddesk

python -m venv venv
venv\Scripts\activate          # Windows. On macOS/Linux: source venv/bin/activate

python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ and sign in. A superuser is always an Admin. Employees can register on the sign-in page.

## Run with Docker

Docker runs the app with PostgreSQL, the same way it runs in the cloud.

```bash
# Windows PowerShell: Copy-Item .env.example .env   (macOS/Linux: cp .env.example .env)
# Then open .env and set DJANGO_SECRET_KEY and DB_PASSWORD.

docker compose up --build
docker compose exec web python manage.py createsuperuser
```

Open http://localhost:8000/. Stop everything with `docker compose down` (the database is kept in a Docker volume).

## Configuration

Nothing needs to be set for local development. For Docker and deployment, settings are read from environment variables (see `.env.example`):

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Secret key (required when debug is off) |
| `DJANGO_DEBUG` | `True` or `False` (default `True`) |
| `DJANGO_ALLOWED_HOSTS` | Comma separated host names |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma separated origins, for HTTPS deployments |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL connection. If `DB_NAME` is empty, SQLite is used |
| `ALLOWED_EMAIL_DOMAIN` | Optional. Only this email domain can register |

## Tests and CI

```bash
python manage.py test
```

GitHub Actions runs the test suite against a PostgreSQL service and builds the Docker image on every push to `main`.

## Project structure

```
clouddesk/
├── accounts/     # users, roles, sign-in, sign-up, settings, user management
├── tickets/      # tickets, comments, notifications
├── support/      # Knowledge Base
├── dashboard/    # dashboard and reports
├── config/       # Django project settings
├── templates/    # all HTML templates
├── static/       # CSS and JavaScript
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Roadmap

- [x] Application features
- [x] Settings from environment variables
- [x] Docker and Docker Compose with PostgreSQL
- [x] GitHub Actions: run tests on every push
- [ ] Deployment on AWS