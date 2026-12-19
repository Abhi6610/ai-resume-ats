# Local ATS Resume Checker

A small Windows-first resume checker. It compares PDF or DOCX resume text with a job description and shows a transparent, rule-based ATS estimate.

## Privacy

- The app binds to `127.0.0.1` and is intended for this laptop only.
- Resume and job-description text are processed in memory. The app has no accounts, database, analytics, external API calls, file exports, or resume-content logging.
- Use **Clear current data** to remove the active result and uploaded input from the current app session.
- Installing packages requires internet access. The app itself does not send resume data over the network.

## Requirements

- 64-bit Python 3.10 or newer (Python 3.12 is recommended).
- Windows PowerShell; no administrator access or GPU is required.
- PDF and DOCX are supported. Scanned/image-only PDFs and legacy `.doc` files are not supported.

## Run

From PowerShell in this folder:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run_local.ps1
```

The script creates `.venv`, installs the two Python dependencies, and opens the app at <http://127.0.0.1:8501>. To start it again after setup, run `.\run_local.ps1` again.

## Scoring

The 100-point estimate is composed of keyword overlap (35), resume structure (25), content evidence (20), and section coverage (20). The screen shows matched and missing job-description terms and the rules behind improvement suggestions. This is an educational heuristic, not a prediction of any employer's ATS result.
