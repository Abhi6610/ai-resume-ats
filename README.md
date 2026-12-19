# Resume ATS Checker

A lightweight Streamlit app that compares a PDF or DOCX resume with a job description and gives a transparent heuristic ATS estimate.

## Privacy and file handling

- The app code does not write resume contents, extracted text, scores, or reports to disk, and does not send them to analytics or external APIs.
- Streamlit uploads are sent from the browser to the server running the app and held in memory for the active session. When deployed on Streamlit Community Cloud, the server is remote; uploads therefore leave your laptop and are processed by that service. Do not upload a resume unless you accept that.
- **Clear current data** removes the active analysis and input widgets from the current session. No report export or account history is provided.
- Streamlit usage statistics are disabled.

## Run locally on Windows

Requirements: 64-bit Python 3.10+ and PowerShell. No administrator access or GPU is required.

From PowerShell in this folder:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run_local.ps1
```

The script creates `.venv`, installs Streamlit and pypdf, and opens `http://127.0.0.1:8501`. Package installation needs internet access; the local app itself does not make external API calls.

## Deploy on Streamlit Community Cloud

1. Push this repository to a GitHub account you control.
2. Sign in at [share.streamlit.io](https://share.streamlit.io/) with GitHub and connect the repository.
3. Create an app using branch `main` and entrypoint `app.py`.
4. Deploy. The app uses only the packages listed in `requirements.txt`; no secrets or API keys are needed.

Community Cloud needs access to the GitHub repository. A public repository produces a public app by default. Deploying online changes where uploads are processed: resumes go to Streamlit's server, not only your laptop.

## Supported files and limits

- PDF with selectable text and DOCX; maximum upload size is 5 MB.
- Scanned/image-only PDFs and legacy `.doc` files are not supported.
- DOCX text is extracted from its document XML. Complex layouts, tables, images, and columns may not be read in the same order as they appear visually.

## Estimate details

The 100-point estimate combines keyword overlap (35), resume structure (25), content evidence (20), and section coverage (20). The page lists matched and missing job-description terms and rule-based suggestions. This is an educational heuristic, not a prediction of any employer's ATS result.
