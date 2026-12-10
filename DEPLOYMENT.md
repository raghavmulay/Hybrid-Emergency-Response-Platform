# Deployment Guide

This document walks you through deploying the Hybrid Emergency Response Platform to **Render (backend)** and **Vercel (frontend)**.

---

## Prerequisites

- GitHub account
- Render account ([render.com](https://render.com))
- Vercel account ([vercel.com](https://vercel.com))
- Git repository pushed to GitHub

---

## Part 1: Backend Deployment to Render

### Step 1: Prepare Your Code

The following files have been added/modified:

- `backend/requirements.txt` - Added `gunicorn` and `python-dotenv`
- `backend/app/core/config.py` - Updated to use environment variables
- `backend/gunicorn.conf.py` - Gunicorn configuration
- `backend/Procfile` - Process definition for Render
- `render.yaml` - Render service configuration
- `backend/.env.example` - Updated environment template

### Step 2: Create PostgreSQL Database on Render

1. Go to [Render Dashboard](https://dashboard.render.com/)
2. Click **New** → **Database**
3. Configure:
   - Name: `hybrid-eris-db`
   - Region: Choose closest to you
   - Database Name: `eris`
   - User: `eris_admin`
   - Version: PostgreSQL 15 or 16
4. Click **Create Free Database**

### Step 3: Deploy Backend to Render

#### Option A: Manual Deploy (Easier)

1. In Render Dashboard, click **New** → **Web Service**
2. Connect your GitHub repository
3. Configure:
   - **Name**: `hybrid-eris-backend`
   - **Region**: Same as your database
   - **Branch**: `main` (or your deployment branch)
   - **Root Directory**: `backend`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app.main:app --workers 4 --bind 0.0.0.0:$PORT`
4. Set Environment Variables:
   - `SECRET_KEY`: Generate with `openssl rand -hex 32` (or use any random string)
   - `ADMIN_EMAIL`: Your admin email
   - `ADMIN_PASSWORD`: Your admin password
   - `BASE_URL`: Set to your backend's Render URL (e.g., `https://hybrid-eris-backend.onrender.com`)
   - `DATABASE_URL`: Copy from your database dashboard (auto-populated after creation)
5. Click **Create Web Service**

#### Option B: Deploy via render.yaml

1. In Render Dashboard, click **New** → **Web Service**
2. Connect your GitHub repository
3. Check **Advanced** → **Deploy from YAML file**
4. Set **YAML Path**: `render.yaml`
5. Update `render.yaml` with your values:
   - Change `ADMIN_PASSWORD` to your password
   - Update `BASE_URL` with your deployment URL
6. Click **Create Web Service**

### Step 4: Wait for Deployment

- Initial build takes ~3-5 minutes
- Check logs for any errors
- Once healthy, your API is available at `https://your-app.onrender.com`
- API docs at `/docs`

---

## Part 2: Frontend Deployment to Vercel

### Step 1: Configure Environment Variables

You'll need your backend's Render URL:

1. Go to your Render backend service
2. Copy the **Public URL** (e.g., `https://hybrid-eris-backend.onrender.com`)

### Step 2: Deploy to Vercel

1. Go to [Vercel Dashboard](https://vercel.com/new)
2. Click **Import Git Repository**
3. Select your GitHub repository
4. Configure:
   - **Project Name**: `hybrid-eris-frontend` (or your choice)
   - **Framework Preset**: Vite
   - **Root Directory**: `frontend` (if not auto-detected)
   - **Build Command**: `pnpm build` (or leave default)
   - **Output Directory**: `dist` (or leave default)
5. Set Environment Variables:
   - `VITE_API_URL`: `https://your-backend.onrender.com/api/v1`
6. Click **Deploy**

### Step 3: Configure CORS (If Needed)

The backend CORS middleware allows all origins (`*`), so this should work out of the box. If you want to restrict:

1. Update `backend/app/main.py`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://your-frontend.vercel.app",
        "https://your-backend.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## Part 3: Post-Deployment Configuration

### Update Admin Credentials

The admin user is auto-created on first startup using `ADMIN_EMAIL` and `ADMIN_PASSWORD` from environment variables.

To change admin credentials after deployment:

1. SSH into Render (not available on free tier)
2. Or update `ADMIN_EMAIL`/`ADMIN_PASSWORD` and redeploy

### Set Up SMTP for Email Verification

1. In Render, update environment variables:
   - `SMTP_HOST`: `smtp.gmail.com`
   - `SMTP_PORT`: `587`
   - `SMTP_USER`: your Gmail address
   - `SMTP_PASSWORD`: Gmail App Password
   - `SMTP_FROM`: your Gmail address

2. For Gmail, generate an App Password:
   - Google Account → Security → 2-Step Verification
   - App passwords → Generate new password
   - Use 16-character app password for `SMTP_PASSWORD`

### Test Your Deployment

1. Visit your frontend URL
2. Try registering a new user
3. Check email inbox (or terminal logs if SMTP not configured)
4. Login as admin
5. Create a test incident
6. Verify WebSocket connections work

---

## Part 4: Maintenance & Updates

### Updating the Backend

1. Push changes to GitHub
2. Render auto-deploys (if connected to GitHub)
3. Check logs for any errors

### Updating the Frontend

1. Push changes to GitHub
2. Vercel auto-deploys (if connected to GitHub)
3. Check deployment logs

### Scaling

- Render free tier: 1 instance, sleeps after 15 min of inactivity
- Vercel free tier: 100GB bandwidth/month, 300 build minutes/month

### Monitoring

- Render: Dashboard → Your Service → Logs
- Vercel: Dashboard → Your Project → Deployments → Logs

---

## Troubleshooting

### Backend Issues

| Issue | Solution |
|-------|----------|
| Database connection errors | Verify `DATABASE_URL` format for PostgreSQL |
| Application startup failed | Check logs for import errors |
| CORS errors | Ensure `BASE_URL` is correct |
| Email not sent | Check SMTP variables and app password |

### Frontend Issues

| Issue | Solution |
|-------|----------|
| API calls failing | Verify `VITE_API_URL` ends with `/api/v1` |
| Build errors | Ensure `pnpm` is installed locally |
| White screen after build | Check browser console for errors |

### Common Errors

**"Database is locked"** (SQLite):
- SQLite doesn't work well with multiple workers
- Switch to PostgreSQL on Render

**"Module not found"**:
- Ensure all dependencies are in `requirements.txt` or `package.json`
- Rebuild the service

**"Port already in use"**:
- Render provides `$PORT` variable
- Use `bind 0.0.0.0:$PORT` in Gunicorn config

---

## Cost Summary

| Service | Tier | Cost |
|---------|------|------|
| Render (Web) | Free | $0 |
| Render (Database) | Free | $0 |
| Vercel | Free | $0 |
| **Total** | | **$0/month** |

Note: Free tiers have limitations (sleeping instances, resource caps). Upgrade if needed.

---

## Support

For issues:
1. Check Render logs: `dashboard.render.com`
2. Check Vercel logs: `vercel.com/dashboard`
3. Review backend logs: `app/logs/` or console output
4. Review frontend logs: Browser DevTools → Console
