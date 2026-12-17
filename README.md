# ATS Resume Scorer

A web app that scores how well a resume matches a job description and returns actionable feedback. Built with FastAPI + Streamlit, using spaCy and Sentence Transformers for NLP and the Groq API for LLM-generated suggestions.

## What it does

1. Upload a resume (PDF / DOC / DOCX) and paste a job description.
2. The backend parses the resume, extracts skills and experience, and compares them to the JD using semantic similarity.
3. You get an ATS score, a breakdown by category (formatting, keywords, content, skill validation, ATS compatibility), and LLM-written suggestions for what to improve.
4. Past analyses are saved to your account so you can revisit them.

## Tech stack

- **Frontend:** Streamlit
- **Backend:** FastAPI (Python)
- **NLP:** spaCy (`en_core_web_md`), Sentence Transformers (`all-MiniLM-L6-v2`)
- **LLM:** Groq API (Llama 3)
- **Auth + Database:** Supabase (email/password and Google OAuth)
- **PDF report export:** WeasyPrint + Jinja2

## Project structure

```
ATS_SCORER/
├── backend/              FastAPI app, NLP services, API routes
├── frontend/             Streamlit app, views, components
├── jupyter notebooks/    Research and dataset prep (not used at runtime)
├── ml model/             Exported ML artifacts
├── requirements.txt      Combined backend + frontend dependencies
└── .env.example          Template for environment variables
```

## Setup

### 1. Clone and create a virtual environment

```bash
git clone <repo-url>
cd ATS_SCORER
python -m venv venv
source venv/bin/activate         # Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_md
```

WeasyPrint needs system libraries on Linux:

```bash
# Fedora
sudo dnf install -y cairo pango gdk-pixbuf2 libffi

# Debian / Ubuntu
sudo apt install -y libcairo2 libpango-1.0-0 libpangoft2-1.0-0 libffi-dev
```

### 3. Configure environment variables

Copy the template and fill in your keys:

```bash
cp .env.example .env
```

You need:

- A **Supabase** project — grab `SUPABASE_URL`, `SUPABASE_KEY` (service role), and `SUPABASE_ANON_KEY` from Project Settings → API.
- A **Groq** API key from [console.groq.com](https://console.groq.com).
- (Optional) Google OAuth set up in the Supabase dashboard if you want Google sign-in.

The Streamlit frontend also reads Supabase config from `.streamlit/secrets.toml`. Use `.streamlit/secrets.toml.example` as a template and fill it in.

### 4. Run the backend

From the project root:

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

The API is now at `http://localhost:8000`.

### 5. Run the frontend

In a new terminal (with the venv activated):

```bash
streamlit run frontend/streamlit_app.py
```

The app opens at `http://localhost:8501`.

## Notes for students

- **Never commit `.env` or `secrets.toml`** — they hold API keys. Both are in `.gitignore`; check before you push.
- The first run downloads the Sentence Transformer model (~80 MB). It's cached afterwards.
- Resume and job-description parsing currently calls Groq, so `GROQ_API_KEY` is required for analysis. The key can be omitted to open the UI, but scoring will fail until it is configured.
- `jupyter notebooks/` and `ml model/` are for experimentation and aren't required to run the app.

## Free online deployment (best effort)

This repository has a Streamlit frontend and a FastAPI backend. For a no-cost personal demo, the frontend can start FastAPI in the same Streamlit Community Cloud container. The free container has limited resources; model loading may exceed its memory limit, and the app can sleep when unused. This is suitable for trying the app, not a reliability guarantee.

1. Fork this repository to your GitHub account, then push these deployment changes to your fork.
2. Create a Supabase Free project, set its Auth site URL to the eventual Streamlit app URL, and run [`supabase/schema.sql`](supabase/schema.sql) in its SQL editor. Supabase Free projects may pause after a week with low activity.
3. Create a Groq API key. The parser uses Groq to extract resume details; its free plan is rate limited.
4. In Streamlit Community Cloud, create an app from your fork and set the entrypoint to `frontend/streamlit_app.py`.
5. In the app's Advanced settings, add the values from `.streamlit/secrets.toml.example`. Do not commit real secrets or paste them into chat. Leave out the optional `[backend]` section so the app starts FastAPI in the same container.

The app processes uploaded resumes on the hosted server. If Groq is configured, resume and job-description text is sent to Groq for parsing. Supabase stores analysis history.
