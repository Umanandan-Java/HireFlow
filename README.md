# HireFlow

Unified Job Intelligence and Application Assistant

## Implemented Scope

This implementation follows the provided capstone document and includes:

- FastAPI backend with layered structure
- Multi-source job collection (Indeed-style feed, Naukri scraper, Cutshort-style feed)
- Free source connectors for Adzuna, Remotive-style feeds, Arbeitnow-style feeds, Greenhouse, Lever, and Ashby
- Semantic matching service using Sentence Transformers (`all-MiniLM-L6-v2`) with local fallback
- Resume upload and parsing for PDF/DOCX
- AI tailoring + cover letter generation via Gemini (with deterministic fallback)
- ATS-friendly resume PDF generation using WeasyPrint + HTML template
- Application tracker with statuses, follow-up dates, and weekly stats
- APScheduler daily 8:00 AM collection job
- React + Vite + Tailwind frontend with Dashboard, Profile, and Tracker pages
- WhatsApp Node service scaffold using Baileys and parser ingestion

## Folder Structure

```text
hireflow/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── routers/
│   │   ├── jobs.py
│   │   ├── profile.py
│   │   ├── resume.py
│   │   └── tracker.py
│   ├── services/
│   │   ├── indeed_service.py
│   │   ├── naukri_scraper.py
│   │   ├── cutshort_service.py
│   │   ├── matching_service.py
│   │   ├── gemini_service.py
│   │   └── pdf_service.py
│   ├── templates/
│   │   └── resume_template.html
│   └── scheduler.py
├── whatsapp-service/
│   ├── index.js
│   └── parser.js
├── frontend/
│   └── src/
│       ├── pages/
│       ├── components/
│       └── api/
├── requirements.txt
├── .env.example
└── README.md
```

## Backend Run

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

Docs: `http://127.0.0.1:8000/docs`

### Login (Simple Single User)

- Set credentials in `.env`:
  - `ADMIN_USERNAME`
  - `ADMIN_PASSWORD`
- Frontend login uses these credentials and stores JWT in browser local storage.

### Free Job Source Keys

Add these to `.env` for Adzuna:

```bash
ADZUNA_APP_ID=your_app_id
ADZUNA_APP_KEY=your_app_key
ADZUNA_COUNTRY=in
```

Greenhouse, Lever, and Ashby use public company job-board APIs and do not need API keys. Configure their company slugs from the Dashboard source config editor.

### Windows PDF Prerequisite (WeasyPrint)

If PDF download fails with missing `libgobject-2.0-0`, install GTK runtime once:

```bash
winget install --id MSYS2.MSYS2 --exact --accept-source-agreements --accept-package-agreements --silent
C:\msys64\usr\bin\bash.exe -lc "pacman -S --noconfirm --needed mingw-w64-ucrt-x86_64-pango mingw-w64-ucrt-x86_64-cairo mingw-w64-ucrt-x86_64-gdk-pixbuf2 mingw-w64-ucrt-x86_64-libffi mingw-w64-ucrt-x86_64-glib2"
```

## Frontend Run

```bash
cd frontend
npm install
npm run dev
```

## WhatsApp Service Run

```bash
cd whatsapp-service
npm install
npm run start
```

Set `ENABLE_WHATSAPP=true` in env before starting WhatsApp listener.

## API Endpoints

### Jobs
- `GET /jobs`
- `GET /jobs/{id}`
- `POST /jobs/fetch`
- `POST /jobs/parse-url`
- `POST /jobs/ingest` (for WhatsApp parser/service)
- `GET /jobs/search?q=term`
- `GET /jobs/sources`
- `PUT /jobs/sources/{source_name}`

### Profile
- `POST /profile/upload`
- `GET /profile`
- `PUT /profile/skills`
- `POST /profile/match-all`

### Resume
- `POST /resume/tailor/{job_id}`
- `GET /resume/download/{job_id}`
- `GET /resume/cover-letter/{job_id}`
- `GET /resume/keywords/{job_id}`

### Tracker
- `POST /tracker/apply/{job_id}`
- `PUT /tracker/status/{job_id}`
- `GET /tracker/applications`
- `GET /tracker/stats`
- `GET /tracker/reminders`
- `GET /tracker/rejection-analysis`

### Auth
- `POST /auth/login`
- `GET /auth/me`
