#!/usr/bin/env python3
"""Single backend entrypoint: one FastAPI app (``converter.app.api.main:app``).

The app mounts every feature area as a router (jobs/conversion, auth, BRD,
LLM, versions). ``run_wizard.py`` starts this same script alongside the UI,
and Render runs the same module path, so there is exactly one backend.

Env: BACKEND_HOST (0.0.0.0), BACKEND_PORT / PORT (8000), WIZARD_RELOAD=1.
"""
import os
import sys
from pathlib import Path

import uvicorn

ROOT = Path(__file__).parent.resolve()
APP = "converter.app.api.main:app"


def main() -> None:
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "BRD"))
    os.chdir(ROOT)  # paths are anchored in settings.py; this keeps logs consistent
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / "converter" / ".env", override=False)
    except ImportError:
        pass

    host = os.environ.get("BACKEND_HOST", "0.0.0.0")
    port = int(os.environ.get("BACKEND_PORT") or os.environ.get("PORT") or 8000)
    reload = os.environ.get("WIZARD_RELOAD", "").strip().lower() in ("1", "true", "yes")

    print(f"Starting {APP} on {host}:{port} (root: {ROOT})")
    uvicorn.run(
        APP,
        host=host,
        port=port,
        reload=reload,
        reload_dirs=[str(ROOT / "converter" / "app"), str(ROOT / "BRD")] if reload else None,
        reload_excludes=["outputs/*", "uploads/*", "*.txt"] if reload else None,
        timeout_graceful_shutdown=5,
        log_level="info",
    )


if __name__ == "__main__":
    main()
