# PodRover: Self-Hosted Deployment Patterns & Architecture

## 5 Core Deployment Patterns

### 1. One-Click Pre-Built Apps (90% of users)
**Examples**: Nextcloud, Jellyfin, Immich, Bitwarden, Kuma

**User Flow**:
- Browse marketplace → Select app → Configure (domain, storage) → Deploy
- PodRover: Converts Docker Compose → Podman pods → Manages volumes/networking/SSL

**Key Implementation**:
- Use Kompose tool to convert Docker Compose to Podman
- Auto-detect and fix volume permissions (rootless containers)
- Pre-initialize databases to reduce first-run time
- Real-time deployment progress via WebSocket

**Bottlenecks & Fixes**:
| Issue | Solution |
|-------|----------|
| Compose incompatibilities | Normalize to v3 spec, validate before conversion |
| Volume permission errors | Auto-set 65534:65534 for rootless |
| Slow DB initialization | Pre-build images with initialized schemas |
| Port conflicts | Intelligent port allocation + reverse proxy routing |
| Network isolation | Use Podman pod networking with auto-DNS |

---

### 2. Git Push Auto-Deploy (Developers)
**Examples**: Custom Node.js, Python, Go apps

**User Flow**:
- Connect GitHub → Select repo → Auto-detect language → Deploy
- Every git push triggers automatic rebuild and redeploy

**Detection Priority**:
```
1. Dockerfile → Use as-is
2. Procfile → Heroku buildpacks
3. package.json → Node.js buildpack
4. requirements.txt → Python buildpack
5. go.mod → Go buildpack
6. Gemfile → Ruby buildpack
7. pom.xml → Java buildpack
8. composer.json → PHP buildpack
9. Cargo.toml → Rust buildpack
```

**Key Implementation**:
- Use Cloud Native Buildpacks (CNB) via `pack` CLI
- Layer caching for fast rebuilds
- Webhook integration with GitHub/GitLab
- Automatic image push to internal registry

**Bottlenecks & Fixes**:
| Issue | Solution |
|-------|----------|
| First build 5-10 min | Layer caching, pre-warmed builders, parallel builds |
| Large dependencies | Multi-stage builds, dependency optimization |
| Build failures unclear | Detailed logs, suggestions for common issues |
| Webhook delivery fails | Retry logic, manual trigger option |
| Memory exhaustion | Configurable build limits, queue management |

---

### 3. Dockerfile-Based (Advanced Users)
**User Flow**:
- Upload Dockerfile → Validate → Configure → Deploy
- Support multi-stage builds and multi-architecture (ARM/x86)

**Key Implementation**:
- Use `podman build` instead of `docker build`
- Support `--platform` flag for multi-arch
- Efficient layer caching
- Validate Dockerfile syntax before building

---

### 4. Buildpack Auto-Detect (Zero-Config)
**User Flow**:
- Provide git repo URL → PodRover analyzes → Auto-deploys
- No Dockerfile or Procfile needed

**Key Implementation**:
- Automatic language detection
- Suggested build/start commands
- Resource usage estimation
- One-click deployment

---

### 5. Multi-Service Stacks (Full-Stack Apps)
**Examples**: Frontend + Backend + Database + Cache

**User Flow**:
- Upload docker-compose.yml → Configure domains → Deploy stack
- PodRover manages startup order, health checks, networking

**Key Implementation**:
- Service dependency graph visualization
- Automatic startup ordering
- Health checks for dependencies
- Service discovery via DNS

---

## Recommended Tech Stack

### Backend: FastAPI (Python)
**Why FastAPI**:
- 52,000 req/s (4x faster than Express)
- Native async/await
- Automatic OpenAPI documentation
- Type safety with Python typing
- Perfect for building deployment APIs

### Frontend: Next.js 15 + shadcn/ui
**Why Next.js**:
- Server-side rendering for fast loads
- App Router for modern routing
- Built-in API routes
- Automatic code splitting
- Streaming for real-time updates

**shadcn/ui advantages**:
- Pre-built accessible components
- Fully customizable with Tailwind
- No runtime overhead
- Beautiful dark mode

### Container Runtime: Podman
**Why Podman over Docker**:
- Rootless containers by default (better security)
- Daemonless architecture (simpler debugging)
- Systemd integration (native service management)
- 99% Docker compatible

### Reverse Proxy: Caddy
**Why Caddy over nginx**:
- Automatic HTTPS via Let's Encrypt
- Automatic HTTP/2 and HTTP/3
- Simple configuration (no complex syntax)
- Automatic certificate renewal

### Build System: Cloud Native Buildpacks
**Why CNB**:
- Automatic language detection
- Optimal layer caching
- Automatic security updates
- No Dockerfile needed for simple apps

---

## Complete User Workflows

### Workflow 1: Deploy Nextcloud (5 minutes)
```
1. Dashboard → Marketplace → Search "Nextcloud" → Install
2. Configure: domain, admin password, storage path
3. Click Deploy → Wait 2-3 minutes
4. Auto-backup configured (daily)
5. Done
```

### Workflow 2: Deploy Custom Node.js App (3 minutes)
```
1. New App → Deploy from Git → Connect GitHub
2. Select repository
3. Auto-detect: Node.js + Next.js
4. Configure: domain, environment variables
5. Click Deploy → Wait 3-5 minutes for first build
6. Every git push auto-redeploys
```

### Workflow 3: Deploy Multi-Service Stack (10 minutes)
```
1. New App → Deploy from Docker Compose
2. Upload docker-compose.yml (Frontend + Backend + PostgreSQL + Redis)
3. Configure: domains, passwords
4. Click Deploy Stack → Wait 5-10 minutes
5. All services running and connected
```

---

## Architecture Overview

```
┌─────────────────────────────────────────────────┐
│  PodRover Dashboard (Next.js)                   │
│  - Real-time monitoring (WebSocket)             │
│  - App management                               │
│  - Deployment wizard                            │
│  - Logs & metrics                               │
└────────────────┬────────────────────────────────┘
                 │ REST API + WebSocket
                 ▼
┌─────────────────────────────────────────────────┐
│  PodRover API (FastAPI)                         │
│  - App lifecycle management                     │
│  - Build orchestration                          │
│  - Deployment engine                            │
│  - Monitoring & alerting                        │
│  - Backup & restore                             │
└────────────────┬────────────────────────────────┘
                 │
    ┌────────────┼────────────┐
    │            │            │
    ▼            ▼            ▼
┌─────────┐  ┌──────────┐  ┌────────┐
│ Podman  │  │PostgreSQL│  │ Redis  │
│ Runtime │  │ Database │  │ Cache  │
└─────────┘  └──────────┘  └────────┘
    │
    ├─ User Apps (Podman pods)
    ├─ Caddy (reverse proxy)
    ├─ Prometheus (metrics)
    ├─ Grafana (dashboards)
    ├─ Loki (logs)
    └─ Internal registry
```

---

## Key Bottlenecks & Solutions

### Build Performance
**Problem**: First build takes 5-10 minutes
**Solutions**:
- Layer caching (reuse across builds)
- Pre-warmed builder images
- Parallel builds
- Dependency caching

### Real-Time Monitoring
**Problem**: WebSocket overwhelmed with metrics
**Solutions**:
- Aggregate metrics every 5 seconds
- Send only changed values
- Client-side throttling
- Lazy load historical data

### Database Backups
**Problem**: Large databases block deployments
**Solutions**:
- Incremental backups (only changed data)
- Compression (gzip, zstd)
- Background scheduling
- Parallel backup jobs

### Port Conflicts
**Problem**: Multiple apps want ports 80/443
**Solutions**:
- Caddy reverse proxy routing by domain
- Intelligent port allocation
- Shared network for internal communication
- Port pooling for specific apps

---

## Security Implementation

### Secret Management
```
1. Generate per-app encryption key
2. Store secrets encrypted in PostgreSQL
3. Decrypt only when deploying
4. Mount as read-only volume (/run/secrets/)
5. Never log secrets
```

### Network Isolation
```
- Podman pod networking (internal DNS)
- Firewall rules (only expose necessary ports)
- TLS for inter-service communication
- Network policies for multi-tenant
```

### Container Security
```
- Rootless containers (no root access)
- Read-only root filesystem
- Resource limits (CPU, memory)
- Security scanning on images
- Vulnerability detection
```

---

## Deployment Method Comparison

| Use Case | Method | Time | Difficulty | Best For |
|----------|--------|------|-----------|----------|
| Pre-built app | One-click | 5 min | Trivial | Beginners |
| Custom app | Git push | 3 min | Easy | Developers |
| Complex build | Dockerfile | 5 min | Medium | Advanced |
| Multi-service | Compose | 10 min | Medium | Full-stack |
| Zero-config | Buildpack | 3 min | Easy | Any language |
| Pre-built image | Image URL | 1 min | Trivial | Pre-built |
| Scheduled task | Cron | 2 min | Easy | Automation |

---

## Framework Recommendations

### Backend: FastAPI
- 4x faster than Express
- Native async support
- Automatic API documentation
- Type safety

### Frontend: Next.js 15
- Server-side rendering
- App Router
- Built-in API routes
- Automatic optimization

### UI: shadcn/ui + Tailwind
- Accessible components
- Fully customizable
- No runtime overhead
- Beautiful defaults

### Container: Podman
- Rootless by default
- Daemonless
- Systemd integration
- Docker compatible

### Proxy: Caddy
- Automatic HTTPS
- Simple config
- HTTP/2 & HTTP/3
- Auto-renewal

### Build: Cloud Native Buildpacks
- Auto language detection
- Optimal caching
- Security updates
- No Dockerfile needed

---

## Self-Hosted Use Cases Covered

✓ Pre-built apps (Nextcloud, Jellyfin, Immich)
✓ Custom applications (any language)
✓ Full-stack applications (frontend + backend + database)
✓ Microservices (multi-service stacks)
✓ Scheduled tasks (cron jobs)
✓ Static sites (HTML/CSS/JS)
✓ APIs (REST, GraphQL)
✓ Databases (PostgreSQL, MySQL, MongoDB)
✓ Caching (Redis, Memcached)
✓ Message queues (RabbitMQ, Redis)
✓ Monitoring (Prometheus, Grafana)
✓ Logging (Loki, ELK)
✓ CI/CD (Gitea, Woodpecker)
✓ Media servers (Jellyfin, Plex)
✓ File storage (Nextcloud, Syncthing)
✓ Password managers (Bitwarden, Vaultwarden)
✓ Note-taking (Trilium, Joplin)
✓ Automation (Home Assistant, Node-RED)
