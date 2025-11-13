# PodRover Deployment Instructions

## Quick Start (Local Development)

### Prerequisites
- Python 3.10+
- Node.js 18+
- SQLite or PostgreSQL
- Git

### Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Initialize database
python init_db.py

# Run development server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at: `http://localhost:8000`
API Documentation: `http://localhost:8000/docs`

### Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

Frontend will be available at: `http://localhost:3000`

### Verify Deployment

1. **Check Backend Health**
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "healthy"}
```

2. **Test Authentication**
```bash
# Register user
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","username":"testuser","password":"TestPassword123!"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"TestPassword123!"}'
```

3. **Test Frontend**
Open `http://localhost:3000` in your browser
- Should redirect to login
- Test registration and login flow

4. **Test WebSocket Connection**
Open browser console at `http://localhost:3000/dashboard` and check:
```javascript
// Should show WebSocket connection status
// Watch for messages in console
```

---

## Production Deployment

### Environment Configuration

Create `.env` file in the `backend` directory:

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost/podrover_prod

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=your-very-secure-random-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Server
DEBUG=False
LOG_LEVEL=INFO
API_HOST=0.0.0.0
API_PORT=8000

# Frontend
FRONTEND_URL=https://your-domain.com

# CORS
CORS_ORIGINS=https://your-domain.com

# GitHub OAuth
GITHUB_CLIENT_ID=your-github-client-id
GITHUB_CLIENT_SECRET=your-github-client-secret
GITHUB_REDIRECT_URI=https://your-domain.com/auth/github/callback

# Podman
PODMAN_SOCK=/run/podman/podman.sock

# Build System
PACK_CLI_PATH=/usr/local/bin/pack
```

### Create `.env.local` file in `frontend` directory:

```bash
# Frontend configuration
NEXT_PUBLIC_API_URL=https://your-domain.com/api/v1
```

### Docker Deployment

#### Build Images

```bash
# Backend
docker build -t podrover-backend:latest -f backend/Dockerfile backend/

# Frontend
docker build -t podrover-frontend:latest -f frontend/Dockerfile frontend/
```

#### Run with Docker Compose

```bash
# Create docker-compose.yml
docker-compose up -d

# Check logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Systemd Service Setup (Linux)

Create `/etc/systemd/system/podrover-backend.service`:

```ini
[Unit]
Description=PodRover Backend API
After=network.target postgresql.service redis.service

[Service]
Type=notify
User=podrover
WorkingDirectory=/opt/podrover/backend
ExecStart=/opt/podrover/backend/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/podrover-frontend.service`:

```ini
[Unit]
Description=PodRover Frontend
After=network.target

[Service]
Type=simple
User=podrover
WorkingDirectory=/opt/podrover/frontend
ExecStart=/usr/bin/npm start
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Enable and start services:

```bash
sudo systemctl daemon-reload
sudo systemctl enable podrover-backend
sudo systemctl enable podrover-frontend
sudo systemctl start podrover-backend
sudo systemctl start podrover-frontend
```

### Caddy Reverse Proxy Setup

Create `/etc/caddy/Caddyfile`:

```
your-domain.com {
    # Frontend
    route /api* {
        reverse_proxy localhost:8000
    }

    route /ws* {
        reverse_proxy localhost:8000
    }

    # Frontend
    reverse_proxy localhost:3000
}
```

Reload Caddy:

```bash
sudo systemctl reload caddy
```

---

## Database Setup

### PostgreSQL

```bash
# Create database
createdb podrover_prod

# Create user
createuser podrover_user
psql -c "ALTER USER podrover_user WITH PASSWORD 'secure-password';"
psql -c "ALTER ROLE podrover_user CREATEDB;"

# Initialize schema
cd backend
SQLALCHEMY_DATABASE_URL=postgresql://podrover_user:secure-password@localhost/podrover_prod \
python init_db.py
```

### Redis Setup

```bash
# Install Redis
sudo apt install redis-server

# Start Redis
sudo systemctl start redis-server
sudo systemctl enable redis-server

# Verify
redis-cli ping
# Response: PONG
```

---

## GitHub OAuth Setup

1. **Create GitHub App**
   - Go to https://github.com/settings/developers
   - Create New OAuth App
   - Set Authorization callback URL to `https://your-domain.com/auth/github/callback`

2. **Get Credentials**
   - Copy Client ID
   - Generate Client Secret
   - Add to `.env` file

3. **Test OAuth Flow**
   - Login to dashboard
   - Click "Connect GitHub"
   - Should redirect to GitHub
   - Should return authenticated with repos

---

## Monitoring & Logging

### View Logs

```bash
# Backend logs
journalctl -u podrover-backend -f

# Frontend logs
journalctl -u podrover-frontend -f

# Docker logs
docker-compose logs -f
```

### Health Checks

```bash
# Backend health
curl http://localhost:8000/health

# Database connection
curl http://localhost:8000/api/v1/apps \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# WebSocket status
curl http://localhost:8000/api/v1/ws/status
```

---

## Troubleshooting

### Backend Won't Start
```bash
# Check Python environment
python --version  # Should be 3.10+

# Check dependencies
pip list | grep -E "fastapi|sqlalchemy"

# Check port availability
netstat -tuln | grep 8000

# Check logs for errors
journalctl -u podrover-backend -n 50
```

### Frontend Won't Start
```bash
# Check Node version
node --version  # Should be 18+

# Clear cache
npm cache clean --force
rm -rf .next node_modules

# Reinstall
npm install
npm run build

# Check API connectivity
curl http://localhost:8000/health
```

### Database Connection Issues
```bash
# Test PostgreSQL connection
psql -U podrover_user -d podrover_prod -h localhost

# Check Redis
redis-cli ping

# Check env variable
echo $DATABASE_URL
```

### WebSocket Issues
```bash
# Check if endpoint is accessible
curl -i -N -H "Connection: Upgrade" \
  -H "Upgrade: websocket" \
  -H "Sec-WebSocket-Key: SGVsbG8sIHdvcmxkIQ==" \
  -H "Sec-WebSocket-Version: 13" \
  http://localhost:8000/api/v1/ws/deployments/1

# Check firewall
sudo ufw allow 8000
sudo ufw allow 3000
```

---

## Scaling Considerations

### Single Node
- Current setup suitable for ~100 users
- In-memory WebSocket connections
- SQLite or single PostgreSQL instance

### Multi-Node
To scale beyond single node:
1. Use Redis pub/sub for WebSocket broadcasting
2. Use PostgreSQL with replicas for database
3. Use load balancer (HAProxy/nginx) for API
4. Implement session persistence
5. Use shared build queue (Redis)

---

## Security Checklist

- [ ] Set strong `SECRET_KEY` (use `openssl rand -hex 32`)
- [ ] Enable HTTPS/TLS (Caddy handles automatically)
- [ ] Set `DEBUG=False` in production
- [ ] Use strong database password
- [ ] Restrict database user permissions
- [ ] Use environment variables for secrets (not .env in git)
- [ ] Enable firewall rules
- [ ] Set up rate limiting
- [ ] Monitor logs for errors
- [ ] Regular security updates

---

## Backup Strategy

### Database Backup
```bash
# PostgreSQL
pg_dump podrover_prod > podrover_backup.sql

# Restore
psql podrover_prod < podrover_backup.sql
```

### Application Backup
```bash
# Backup code and configs
tar -czf podrover_backup.tar.gz \
  /opt/podrover \
  /etc/caddy/Caddyfile \
  /etc/systemd/system/podrover-*
```

---

## Support & Documentation

- **API Docs**: Available at `/docs` (Swagger UI)
- **Architecture**: See `REVISED_ARCHITECTURE.md`
- **Implementation**: See `IMPLEMENTATION_COMPLETE.md`
- **Issues**: Check application logs and WebSocket status

---

## Next Steps

1. Deploy locally and test all features
2. Set up PostgreSQL for production
3. Configure GitHub OAuth
4. Deploy to production server
5. Set up monitoring and alerting
6. Configure backups
7. Monitor performance and user feedback

---

*Last Updated: 2025-11-13*
