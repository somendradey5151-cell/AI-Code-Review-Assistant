# AI Code Review Assistant
## Run (needs Python 3.11+ and Node 20+)
Backend:

    cd backend
    python -m venv venv
    venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env       # Mac/Linux: cp
    python app.py

Frontend (second terminal):

    cd frontend
    npm install
    npm run dev                  # open http://localhost:5173

SQLite works out of the box. For PostgreSQL/Supabase set DATABASE_URL.
Set OPENAI_API_KEY for AI review (static analysis works without it).

## Deploy
1. Push to GitHub: `git init && git add . && git commit -m "first" && git branch -M main && git remote add origin <url> && git push -u origin main`
2. Render: create PostgreSQL, then a Web Service. Root `backend`, build `pip install -r requirements.txt`, start `gunicorn app:app --timeout 180`. Set SECRET_KEY, DATABASE_URL, OPENAI_API_KEY, FRONTEND_URL.
3. Vercel: import repo, root `frontend`, set VITE_API_URL to the Render URL.

## API (all but register/login need `Authorization: Bearer <token>`)
| Method | Path | Body |
|---|---|---|
| POST | /api/register, /api/login | name, email, password |
| PUT | /api/profile | name, password |
| POST | /api/reviews | form: files, or code + filename; project_name |
| GET | /api/reviews?q=&min_score= | |
| GET, DELETE | /api/reviews/<id> | |
| GET | /api/reviews/<id>/export | Markdown |

## Database
users 1-n projects 1-n reviews 1-n findings (see backend/models).

## Still to do
Password reset (needs email), profile page, PDF/HTML export, charts, GitHub URL import, demo video.
