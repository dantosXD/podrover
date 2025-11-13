# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**PodRover** is a modern, self-hosted PaaS platform that provides zero-friction deployment for:
- Pre-built applications (one-click installation)
- Custom applications (Git push auto-deploy)
- Multi-service stacks (Docker Compose support)

**Key Innovation**: Combines Podman (rootless containers) + FastAPI (async backend) + Next.js 15 (modern UI) + Cloud Native Buildpacks (language auto-detection) to create a superior alternative to CapRover.

**Current Status**: Architecture and implementation plan complete. Project in Phase 1 (Foundation).

---

## Tech Stack

### Backend
- **FastAPI** - Python async framework for REST API + WebSocket support
- **PostgreSQL** - Primary data store (state management, app configurations, secrets)
- **Redis** - Session cache, real-time data, build queue
- **Podman** - Container runtime (rootless by default, daemonless)
- **Cloud Native Buildpacks (pack CLI)** - Language auto-detection and building

### Frontend
- **Next.js 15** - React framework with App Router
- **shadcn/ui** - Component library (Radix UI + Tailwind CSS)
- **Zustand** - Lightweight state management
- **Framer Motion** - Animations

### Infrastructure
- **Caddy** - Reverse proxy with automatic HTTPS (Let's Encrypt)
- **Prometheus** - Metrics collection
- **Grafana** - Metrics visualization
- **Loki** - Log aggregation

---

## Project Structure

```
podrover/
├── backend/                    # FastAPI application
│   ├── app/
│   │   ├── api/              # API routes (v1)
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Business logic (Podman, builds, deployments)
│   │   └── middleware/       # Auth, logging, error handling
│   ├── migrations/            # Alembic database migrations
│   ├── tests/                 # Pytest test suite
│   ├── main.py               # FastAPI app initialization
│   ├── pyproject.toml        # Python dependencies and build config
│   └── requirements.txt       # Pinned dependencies
│
├── frontend/                   # Next.js application
│   ├── app/                  # App Router pages and layouts
│   ├── components/           # React components
│   ├── lib/                  # Utilities (API client, store, helpers)
│   ├── public/               # Static assets
│   ├── package.json          # Node dependencies
│   └── tailwind.config.ts    # Tailwind CSS configuration
│
├── docs/
│   └── plans/               # Implementation plans and specifications
│
├── REVISED_ARCHITECTURE.md   # Detailed architecture decisions
├── SELF_HOSTED_DEPLOYMENT_GUIDE.md  # Deployment patterns documentation
└── CLAUDE.md                 # This file
```

---

## Development Commands

### Backend

**Install dependencies**
```bash
cd backend
pip install -e ".[dev]"
```

**Run development server**
```bash
# From backend directory
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Run tests**
```bash
pytest
pytest -v                    # Verbose output
pytest --cov               # With coverage report
pytest tests/test_app.py   # Run single test file
```

**Code quality**
```bash
black .                     # Format code
ruff check .               # Lint
mypy .                     # Type checking
```

**Database migrations**
```bash
alembic init migrations     # Initialize migrations (one-time)
alembic revision --autogenerate -m "add users table"  # Create migration
alembic upgrade head        # Apply migrations
```

### Frontend

**Install dependencies**
```bash
cd frontend
npm install
```

**Run development server**
```bash
npm run dev                 # Runs on http://localhost:3000
```

**Build for production**
```bash
npm run build
npm start                   # Run production build
```

**Code quality**
```bash
npm run lint               # ESLint
npm run format             # Prettier
```

### Full Stack (Docker Compose)

**Start entire development environment**
```bash
docker-compose -f docker-compose.dev.yml up
```

This starts:
- FastAPI backend (port 8000)
- Next.js frontend (port 3000)
- PostgreSQL database
- Redis cache
- Caddy reverse proxy (port 80, 443)

---

## Core Architecture Decisions

### 1. FastAPI for Backend

**Why FastAPI over Node.js/Bun**:
- Type safety via Pydantic validation
- Native async/await throughout
- Automatic OpenAPI documentation
- Superior performance for I/O bound operations (container orchestration)
- Better for long-running tasks (builds, deployments)

**Key patterns**:
- Dependency injection for database sessions, auth, services
- Async endpoints for all operations
- WebSocket support for real-time updates (logs, metrics, deployment progress)
- Structured error responses with specific error codes

### 2. Podman for Containers

**Why Podman over Docker Swarm**:
- Rootless containers (no root access required)
- Daemonless (no background service)
- Systemd integration for service management
- 99% Docker Compose compatible

**Key constraint**: All container operations must be rootless-safe (volume permissions, network policies).

### 3. Next.js 15 with Server-Side Rendering

**Why SSR**:
- Fast initial page load (critical for dashboard)
- Better SEO for marketing pages
- Server-side authentication checking
- Reduced client-side JavaScript

**Real-time updates**: Use WebSockets for live deployment status, metrics, logs (not polling).

### 4. Cloud Native Buildpacks

**Why CNB over manual Dockerfile writing**:
- Auto-detect language from source code
- Layer caching for faster rebuilds
- Automatic security updates to base images
- No need for users to write Dockerfiles
- Supports 100+ languages/frameworks

**Build process**: `pack build` → push to internal Podman registry → deploy

### 5. Caddy as Reverse Proxy

**Why Caddy over nginx**:
- Automatic HTTPS with Let's Encrypt
- Simple JSON config (vs nginx syntax)
- HTTP/2 and HTTP/3 automatic
- Certificate auto-renewal

---

## Key Components & Responsibilities

### Backend Services

**podman_service.py**
- Container lifecycle (create, start, stop, delete, restart)
- Pod management and networking
- Volume creation and permission fixing
- Health check integration
- Real-time status tracking via WebSocket

**build_service.py**
- Cloud Native Buildpack invocation via `pack` CLI
- Build queue management
- Layer caching coordination
- Build log streaming
- Failure recovery and retry logic

**deployment_service.py**
- Orchestrate container, build, networking, and proxy services
- Blue-green deployment strategy
- Health checks before marking ready
- Rollback capability

**database_models.py**
- App (name, domain, deployment state)
- AppConfig (environment variables, secrets, resource limits)
- Deployment (deployment history, status, logs)
- Build (build history, logs, status)
- Volume (persistent storage management)

### Frontend Components

**Dashboard** (`app/dashboard/page.tsx`)
- Real-time app status display
- CPU/Memory/Disk metrics via WebSocket
- Live deployment logs
- Quick actions (restart, update, delete)

**Deployment Wizard** (`components/DeploymentWizard`)
- One-click app templates
- Git repository connection (OAuth)
- Configuration forms
- Progress tracking

**Monitoring** (`app/monitoring/page.tsx`)
- Prometheus metrics visualization
- Grafana dashboard embedding
- Alert configuration

---

## Database Schema (PostgreSQL)

**Core tables**:
- `users` - Admin accounts with role-based access
- `apps` - Application definitions (name, type, domain)
- `app_configs` - Environment variables and secrets (encrypted)
- `deployments` - Deployment history with status and logs
- `builds` - Build history with logs
- `volumes` - Persistent storage definitions
- `webhooks` - Git webhooks for auto-deploy

**Key design**:
- Secrets encrypted at rest using per-app encryption keys
- Deployment/build logs stored in PostgreSQL (queryable)
- Soft deletes for audit trail
- Foreign keys for referential integrity

---

## Real-Time Communication (WebSocket)

**Endpoints**:
- `/ws/deployments/{app_id}` - Live deployment progress and logs
- `/ws/metrics/{app_id}` - Real-time CPU/memory/disk metrics
- `/ws/builds/{build_id}` - Build log streaming

**Data format**: JSON with type discriminant
```json
{
  "type": "log",
  "timestamp": "2025-11-11T10:30:00Z",
  "content": "Deploying container...",
  "level": "info"
}
```

---

## Authentication & Authorization

**Implementation**:
- JWT tokens for API authentication
- Session cookies for web UI
- OAuth2 for GitHub/GitLab integration
- Role-based access control (Admin, Developer, Viewer)

**Credential storage**:
- User passwords: bcrypt hashing
- API tokens: Separate hashed tokens in database
- Git credentials: Encrypted in PostgreSQL

---

## Implementation Priority (Phase 1)

1. **Project setup** - Dependencies, project structure, dev environment
2. **Database layer** - PostgreSQL models, Alembic migrations
3. **Auth system** - User login, JWT, session management
4. **Basic Podman integration** - Container lifecycle operations
5. **One-click app deployment** - Docker Compose conversion and deployment
6. **Dashboard UI** - Basic app list, deployment wizard, status display
7. **Git push auto-deploy** - GitHub webhook, language detection, CNB builds
8. **Real-time updates** - WebSocket for logs and metrics

---

## Common Development Tasks

### Adding a New API Endpoint

1. Define schema in `backend/app/schemas/`
2. Create route in `backend/app/api/`
3. Implement business logic in `backend/app/services/`
4. Add database models if needed
5. Write tests in `backend/tests/`
6. Update OpenAPI docs (auto-generated)

### Adding a New Page to Dashboard

1. Create page in `frontend/app/`
2. Create components in `frontend/components/`
3. Add API calls in `frontend/lib/api-client.ts`
4. Update navigation
5. Add WebSocket listener if real-time needed

### Handling Container Errors

Check `REVISED_ARCHITECTURE.md` for bottleneck solutions:
- Volume permission errors → Auto-set 65534:65534
- Port conflicts → Intelligent allocation + routing
- Network isolation → Podman pod networking with auto-DNS
- Slow DB init → Pre-initialized container images

---

## Testing Strategy

**Backend**: pytest with fixtures for database, Podman mocks
**Frontend**: React Testing Library for components, Cypress for E2E
**Integration**: Docker Compose environment for full stack testing

---

## Key References

- **Architecture**: See `REVISED_ARCHITECTURE.md` for deployment patterns, bottlenecks, and user workflows
- **Deployment Guide**: See `SELF_HOSTED_DEPLOYMENT_GUIDE.md` for pattern details
- **Implementation Plan**: See `docs/plans/2025-11-11-podrover-complete-implementation.md` for task breakdown
