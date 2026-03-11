# CLAUDE.md — AsignaOriginacion

This file provides AI assistants with everything needed to understand and work effectively in this codebase.

---

## Project Overview

**AsignaOriginacion** is a Django-based intelligent case assignment system (*sistema de asignación de casos*) for insurance/financial operations. It assigns incoming cases to agents using a configurable weighted scoring algorithm. The system supports multi-tenancy via "Equipos" (Teams), a REST API for data ingestion, and a dynamic web UI built with Tailwind CSS and HTMX.

**Language:** The codebase, comments, variable names, and UI are in **Spanish**. Maintain this convention when making changes.

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend framework | Django 5.2.8 |
| REST API | Django REST Framework 3.16.1 |
| Database | SQLite3 (development) |
| Frontend CSS | Tailwind CSS (CDN) |
| Frontend JS | HTMX 1.9.12 |
| Data processing | Pandas 2.3.3, OpenPyXL 3.1.5, NumPy 2.3.5 |
| Templating | Django Template Language |
| Python | 3.11+ |

---

## Directory Structure

```
AsignaOriginacion/
├── app_asignacion/          # Main Django application
│   ├── models.py            # All ORM models (10 models, 188 lines)
│   ├── views.py             # API ViewSets + web views (660 lines)
│   ├── urls.py              # URL patterns (26 routes)
│   ├── services.py          # Scoring algorithm (core business logic)
│   ├── serializers.py       # DRF serializers (4 serializers)
│   ├── middleware.py        # CSRF bypass for /api/ routes
│   ├── admin.py             # Admin panel registrations
│   ├── tests.py             # Test file (currently empty)
│   └── migrations/          # Django migrations
├── modeloAsig/              # Django project config
│   ├── settings.py          # All settings (139 lines)
│   └── urls.py              # Root URL routing
├── templates/
│   └── app_asignacion/      # All HTML templates
│       ├── base.html        # Main layout (sidebar, HTMX, Tailwind)
│       └── partials/        # HTMX partial templates
├── etl_asignador.py         # CSV → API data loader script
├── requirements.txt         # Python dependencies
├── agentes_dummy.csv        # Sample agent data
├── casos_dummy.csv          # Sample case data (30+ cases)
└── tipos_dummy.csv          # Sample case type data
```

---

## Development Setup

```bash
# 1. Create and activate virtual environment
python -m venv venv
source venv/bin/activate       # Linux/macOS
venv\Scripts\activate          # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. Create superuser for admin panel
python manage.py createsuperuser

# 5. Load test data (requires server running in another terminal)
python manage.py runserver     # terminal 1
python etl_asignador.py        # terminal 2

# 6. Access the application
# Web UI:    http://localhost:8000/
# Admin:     http://localhost:8000/admin/
# API root:  http://localhost:8000/api/
```

---

## Key Commands

```bash
python manage.py runserver          # Start dev server
python manage.py migrate            # Apply migrations
python manage.py makemigrations     # Create new migration after model changes
python manage.py test app_asignacion  # Run tests
python etl_asignador.py             # Load sample CSV data via API
```

---

## Data Models

All models in `app_asignacion/models.py`. All except `Equipo` include a `equipo` ForeignKey for team isolation.

### Equipo (Team/Organization)
Multi-tenancy root. Stores `codigo_acceso` as SHA256 hash.

### Agente (Agent)
Handles cases. Key fields: `capacidad_diaria`, `casos_asignados_hoy`, `activo`.
- `capacidad_disponible` — computed property: `capacidad_diaria - casos_asignados_hoy`
- `reset_if_new_day()` — auto-resets `casos_asignados_hoy` at midnight
- Only `activo=True` agents receive assignments

### TipoCaso (Case Type)
Defines case categories with `prioridad_nivel` (1–10 scale).

### Caso (Case)
Core assignment unit. States: `pendiente`, `asignado`, `cerrado`.
- `id_caso` — unique business identifier
- `score`, `antiguedad_horas`, `es_vencido`, `es_fin_de_mes`, `tiene_poliza` — computed properties
- Cases older than 24h have `es_vencido=True`

### EjecucionAsignacion (Assignment Execution Log)
Records each algorithm run with totals.

### ArchivoEscaneo / VariableEscaneo (File Scanning)
Uploaded CSV/Excel files and their column metadata (type, nulls, min/max, examples).

### ConfiguracionPeso / PesoVariable (Weight Configuration)
Configures scoring weights. Only one `ConfiguracionPeso` should have `activa=True`.

---

## Core Business Logic — Scoring Algorithm

Located in `app_asignacion/services.py`. The function `asignar_casos()` scores and assigns pending cases.

### Scoring Formula

```
score = (es_vencido × peso_vencido)
      + (es_fin_de_mes AND tiene_poliza × peso_finmes_poliza)
      + (prioridad_nivel × peso_tipo_caso)
      + (antiguedad_horas × peso_antiguedad_hora)
```

### Default Weights

| Weight | Value | Meaning |
|--------|-------|---------|
| `peso_vencido` | 1000 | Case is >24h old |
| `peso_finmes_poliza` | 300 | End-of-month + has policy |
| `peso_tipo_caso` | 50 | Multiplier for case type priority |
| `peso_antiguedad_hora` | 1 | Per hour of age |

### Assignment Logic
1. Sort all `pendiente` cases by score (descending)
2. For each case: find an `activo` agent with `capacidad_disponible > 0`
3. Assign the case, increment `casos_asignados_hoy`, log the execution

---

## URL Routes

### Authentication
- `GET/POST /login/` — Team login
- `GET/POST /registro/` — Team registration
- `GET /logout/` — Clear session

### Web UI (require `@equipo_required`)
- `GET /` — Dashboard with stats
- `GET /panel/` — Assignment panel (auto-refresh every 30s via HTMX)
- `POST /panel/ejecutar/` — Trigger assignment algorithm
- `GET /panel/casos-partial/` — HTMX partial for case tables

### CRUD
- `/agentes/` — Agent list/create/edit/delete
- `/tipos-caso/` — Case type list/create/edit/delete
- `/casos/` — Case list/create/edit/delete

### File Scanning
- `GET/POST /escaneo/` — Upload CSV/Excel
- `GET /escaneo/lista/` — List scanned files
- `GET /escaneo/{id}/` — View analysis results

### Weight Configuration
- `GET /pesos/` — List configurations
- `POST /pesos/crear-desde-archivo/{id}/` — Create from scanned file
- `POST /pesos/{id}/activar/` — Set as active

### REST API (`/api/`)
- `GET/POST /api/agentes/` — Agent CRUD
- `GET/POST /api/tipos-caso/` — Case type CRUD
- `GET/POST /api/casos/` — Case CRUD
- `POST /api/casos/bulk_upsert/` — Bulk create/update cases
- `GET /api/asignaciones/` — Execution log list
- `POST /api/asignaciones/run/` — Trigger assignment algorithm

---

## Authentication & Multi-Tenancy

- Session-based: `request.session['equipo_id']` stores the active team
- The `@equipo_required` decorator (in `views.py`) redirects unauthenticated users to `/login/`
- Helper `get_equipo(request)` retrieves the `Equipo` object from session
- All querysets must filter by `equipo` to enforce tenant isolation
- API routes bypass CSRF (via `DisableCSRFForAPI` middleware) and use `AllowAny` permissions

---

## Frontend Conventions

- **Tailwind CSS** loaded via CDN in `base.html`; no build step required
- **HTMX** handles dynamic partial updates without full-page reloads
  - Panel auto-refreshes every 30s: `hx-trigger="every 30s"`
  - Assignment result rendered as partial: `hx-target`, `hx-swap`
- All templates extend `base.html` with `{% extends %}` / `{% block content %}`
- Partials in `templates/app_asignacion/partials/` are returned for HTMX requests
- No separate JS files — behavior is driven entirely by HTMX attributes in HTML

---

## API Usage

No authentication required. CSRF is disabled for `/api/` routes.

```bash
# List agents
curl http://localhost:8000/api/agentes/

# Bulk upsert cases
curl -X POST http://localhost:8000/api/casos/bulk_upsert/ \
  -H "Content-Type: application/json" \
  -d '[{"id_caso":"C001","fecha_ingreso":"2024-01-15","hora_ingreso":"09:00:00","tipo_caso":1}]'

# Trigger assignment
curl -X POST http://localhost:8000/api/asignaciones/run/
```

---

## Configuration

All settings are in `modeloAsig/settings.py`.

**Important — current state is development-only:**
- `DEBUG = True`
- `SECRET_KEY` is hardcoded (insecure)
- `ALLOWED_HOSTS = []`
- Database is SQLite at `db.sqlite3`
- No `.env` file support (python-dotenv not installed)

**Localization:**
- `LANGUAGE_CODE = 'es-co'`
- `TIME_ZONE = 'America/Bogota'`

---

## Testing

Tests are in `app_asignacion/tests.py` (currently empty). Use Django's `TestCase`:

```bash
python manage.py test app_asignacion
```

When adding tests, focus on:
- `services.py` scoring logic (pure functions, easy to unit test)
- Model methods: `Agente.reset_if_new_day()`, `Caso.score`, `Caso.es_vencido`
- Bulk upsert endpoint behavior
- Multi-tenant isolation (ensure queryset filtering by `equipo`)

---

## Conventions to Follow

1. **Spanish naming:** all model fields, URL names, template variables, and comments must be in Spanish
2. **Team isolation:** always filter querysets by `equipo` in web views; never return cross-team data
3. **Scoring weights:** when modifying the algorithm, update the default values in both `services.py` and model defaults in `ConfiguracionPeso`
4. **HTMX partials:** views that serve HTMX requests should return only the partial template, not the full page
5. **No build step:** avoid adding frontend tooling that requires a build process (Tailwind is CDN-only)
6. **Migration hygiene:** always run `makemigrations` after changing models; commit migration files
7. **ETL script:** `etl_asignador.py` assumes the server is running at `http://127.0.0.1:8000`; keep this in sync with API endpoint changes

---

## Security Notes (Pre-Production Checklist)

- [ ] Move `SECRET_KEY` to environment variable
- [ ] Set `DEBUG = False` and configure `ALLOWED_HOSTS`
- [ ] Replace SQLite with PostgreSQL
- [ ] Add API authentication (token or session)
- [ ] Replace SHA256 team codes with bcrypt/Argon2
- [ ] Add rate limiting to API endpoints
- [ ] Configure HTTPS and HSTS
