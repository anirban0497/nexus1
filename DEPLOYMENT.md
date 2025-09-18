# 🚀 Nexus Deployment Guide

## 📋 Prerequisites
- Git repository (GitHub, GitLab, etc.)
- Database service (PostgreSQL)
- Deployment platform account

## 🎯 Recommended Platforms

### 1. Railway (Easiest)
1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub
3. Click "Deploy from GitHub repo"
4. Select your Nexus repository
5. Add PostgreSQL database service
6. Set environment variables:
   ```
   DATABASE_URL=<auto-provided-by-railway>
   SECRET_KEY=your-secret-key-here
   ```
7. Deploy automatically!

### 2. Render
1. Go to [render.com](https://render.com)
2. Create new Web Service
3. Connect GitHub repository
4. Settings:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
   - Environment: Python 3
5. Create PostgreSQL database
6. Set environment variables in dashboard

### 3. Heroku
1. Install Heroku CLI
2. Login: `heroku login`
3. Create app: `heroku create nexus-social-app`
4. Add PostgreSQL: `heroku addons:create heroku-postgresql:mini`
5. Set config vars:
   ```bash
   heroku config:set SECRET_KEY=your-secret-key
   ```
6. Deploy: `git push heroku main`

## 🔧 Environment Variables Required

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@host:5432/db` |
| `SECRET_KEY` | Flask secret key | `your-super-secret-key` |

## 📁 Files Added for Deployment

- `Procfile` - Tells platform how to run the app
- `railway.json` - Railway-specific configuration
- `.env.example` - Template for environment variables
- `requirements.txt` - Updated with PostgreSQL and Gunicorn

## 🗄️ Database Setup

The app will automatically:
1. Connect to PostgreSQL using `DATABASE_URL`
2. Create all tables on first run
3. Handle database migrations

## 🔒 Security Notes

- Never commit `.env` files to Git
- Use strong, unique `SECRET_KEY`
- Database credentials are auto-managed by platforms

## 🚀 Quick Deploy Steps

1. Push code to GitHub
2. Choose deployment platform
3. Connect repository
4. Add PostgreSQL database
5. Set `SECRET_KEY` environment variable
6. Deploy!

Your Nexus social platform will be live with full database functionality!
