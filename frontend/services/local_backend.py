"""Start the FastAPI service in the same container when no remote API is set."""

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests
import streamlit as st


_process: subprocess.Popen | None = None
_lock = threading.Lock()
_ROOT = Path(__file__).resolve().parents[2]
_LOCAL_API = "http://127.0.0.1:8000"


def _configured_backend_url() -> str:
    if os.getenv("BACKEND_URL"):
        return os.environ["BACKEND_URL"].rstrip("/")
    try:
        return st.secrets["backend"]["url"].rstrip("/")
    except (KeyError, FileNotFoundError, AttributeError):
        return _LOCAL_API


def _backend_environment() -> dict[str, str]:
    env = os.environ.copy()
    try:
        supabase_secrets = st.secrets.get("supabase", {})
    except (FileNotFoundError, AttributeError):
        supabase_secrets = {}

    for key in (
        "SUPABASE_URL",
        "SUPABASE_KEY",
        "SUPABASE_ANON_KEY",
        "SUPABASE_JWT_SECRET",
        "GROQ_API_KEY",
        "GROQ_MODEL",
    ):
        value = env.get(key)
        if not value:
            try:
                value = st.secrets.get(key)
            except (FileNotFoundError, AttributeError):
                value = None
        if not value:
            try:
                value = supabase_secrets.get(key)
            except AttributeError:
                value = None
        if value:
            env[key] = str(value)
    return env


def _health_is_ready() -> bool:
    try:
        response = requests.get(f"{_LOCAL_API}/api/v1/health", timeout=1)
        response.raise_for_status()
        health = response.json()
        return health.get("nlp_loaded") and health.get("embedder_loaded")
    except requests.RequestException:
        return False


def start_local_backend() -> str | None:
    """Start/wait for the local API, unless a non-local backend URL is configured."""
    global _process

    backend_url = _configured_backend_url()
    if not backend_url.startswith(("http://localhost", "http://127.0.0.1")):
        return None

    with _lock:
        if _health_is_ready():
            return None

        if _process is None or _process.poll() is not None:
            _process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "backend.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                ],
                cwd=str(_ROOT),
                env=_backend_environment(),
            )

        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            if _health_is_ready():
                return None
            if _process.poll() is not None:
                return "The local API stopped during startup. Check the app logs for the backend error."
            time.sleep(2)

        return "The local API did not become ready within four minutes. Check the app logs and available memory."
