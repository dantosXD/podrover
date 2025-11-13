# PodRover Phase 1E: Git Deployment Implementation Plan (Outline)

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Enable one-command deployment from GitHub/GitLab with automatic language detection, builds, and deployment.

**Architecture:** OAuth2 integration for GitHub/GitLab. Webhook receiver for push events. Language detection via file analysis. Cloud Native Buildpacks for building. Deployment orchestration and status tracking.

**Tech Stack:** GitHub/GitLab OAuth, Cloud Native Buildpacks (pack CLI), Podman registry, Alembic for database state, structlog for logging

---

## PHASE 1E: Git Deployment (Tasks 41-50)

### Task 41-45: GitHub OAuth Integration
- Task 41: GitHub OAuth schema and credentials storage
- Task 42: OAuth token exchange and refresh logic
- Task 43: GitHub user/repo listing endpoints
- Task 44: Webhook registration with GitHub
- Task 45: Webhook validation and signature verification

### Task 46-50: Build System and Auto-Deploy
- Task 46: Language detection service (Node.js, Python, Go, etc)
- Task 47: Build queue and job management
- Task 48: Cloud Native Buildpacks wrapper service
- Task 49: Webhook receiver endpoint for git push events
- Task 50: Build trigger and deployment pipeline

---

## Detailed Tasks (Sample: Task 41)

### Task 41: Create GitHub OAuth configuration and schemas

**Files:**
- Create: `backend/app/schemas/github.py`
- Create: `backend/app/models/github.py`

**Step 1: Create GitHub OAuth schema**

`backend/app/schemas/github.py`:
```python
from pydantic import BaseModel

class GitHubCredentials(BaseModel):
    """GitHub OAuth credentials"""
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    expires_at: Optional[int] = None

class GitHubRepo(BaseModel):
    """GitHub repository"""
    id: int
    name: str
    full_name: str
    url: str
    private: bool
```

**Step 2: Create GitHub model**

`backend/app/models/github.py`:
```python
from sqlalchemy import Column, String, Integer, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from .base import BaseModel

class GitHubIntegration(BaseModel):
    """GitHub OAuth integration"""
    __tablename__ = "github_integrations"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    github_user_id = Column(String(255), unique=True, nullable=False)
    github_username = Column(String(255), nullable=False)

    user = relationship("User")
```

**Step 3-5: Tests and implementation (abbreviated)**

---

## Complete Task List Summary

**Tasks 41-45: GitHub OAuth**
- GitHub OAuth schema and credentials
- Token exchange and refresh
- User/repo endpoints
- Webhook registration
- Signature verification

**Tasks 46-50: Build System**
- Language detection (Node, Python, Go, Ruby, Java, PHP, Rust)
- Build queue management
- Cloud Native Buildpacks integration
- Webhook receiver and validation
- Build trigger and deployment

**Expected Outcomes:**
- Users can connect GitHub/GitLab accounts
- Repositories automatically appear in dashboard
- Pushing to main/master automatically triggers build
- Build logs streamed in real-time
- Deployment happens automatically on successful build
- Rollback to previous version available

**Integration Points:**
- Phase 1B: User authentication (GitHub tied to user account)
- Phase 1C: Podman (build → push to registry → deploy)
- Phase 1D: Dashboard (show build history, logs, deployment status)
- Phase 1F: WebSocket (real-time build log streaming)

---

## Key Implementation Details

### Language Detection Algorithm
```
1. Check for Dockerfile → use as-is
2. Check for Procfile → Heroku buildpack
3. Check for package.json → Node.js
4. Check for requirements.txt → Python
5. Check for go.mod → Go
6. Check for Gemfile → Ruby
7. Check for pom.xml → Java
8. Check for composer.json → PHP
9. Check for Cargo.toml → Rust
```

### Build Process
```
1. Clone repository (shallow clone, specific branch)
2. Detect language/framework
3. Run `pack build` with Cloud Native Buildpack
4. Push image to internal registry
5. Create Deployment record
6. Deploy container via Phase 1C
7. Run health checks
8. Mark deployment as ready
9. Clean up old deployments
```

### Webhook Security
```
1. Verify GitHub signature (HMAC-SHA256)
2. Validate webhook payload format
3. Check branch is deployed branch (main/master)
4. Create build job
5. Return 200 OK immediately
6. Process build asynchronously
```

---

This phase enables zero-config Git-based deployment, making PodRover significantly more user-friendly than CapRover.