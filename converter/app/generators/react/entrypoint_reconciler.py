"""Standardized React frontend entry-point reconciliation.

Ensures every generated React frontend has a valid `src/App.jsx` and
`src/main.jsx` with deduplicated routes referencing all discovered page
components, without hardcoding page or component names.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict


def _norm_key(key: str) -> str:
    return key.replace("\\", "/").lstrip("/")


def _discover_page_components(files: Dict[str, str]) -> list[tuple[str, str, str]]:
    """Return list of (import_path, component_name, route_path) for generated pages."""
    pages: list[tuple[str, str, str]] = []
    seen_routes: set[str] = set()
    seen_names: set[str] = set()

    for raw_key in sorted(files.keys()):
        key = _norm_key(raw_key)
        m = re.search(r"(?:^|/)src/pages/([A-Za-z0-9_]+)\.(jsx|tsx|js|ts)$", key)
        if not m:
            continue
        stem = m.group(1)
        if stem in seen_names:
            continue
        seen_names.add(stem)

        route_slug = re.sub(r"Page$", "", stem)
        route_slug = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", route_slug).lower()
        route_path = "/" if route_slug in ("home", "dashboard", "index", "main") and "/" not in seen_routes else f"/{route_slug}"
        if route_path in seen_routes:
            route_path = f"/{route_slug}-{len(seen_routes)}"
        seen_routes.add(route_path)

        import_path = f"./pages/{stem}"
        pages.append((import_path, stem, route_path))

    return pages


def reconcile_react_entrypoint(files: Dict[str, str]) -> Dict[str, str]:
    """Ensure `src/App.jsx` and `src/main.jsx` exist and are consistent."""
    norm_map = {_norm_key(k): k for k in files.keys()}

    # Find prefix (e.g. "" or "frontend/")
    sample_src = next((k for k in norm_map if k.endswith("src/App.jsx") or "/src/" in k or k.startswith("src/")), "")
    prefix = ""
    if "src/" in sample_src:
        prefix = sample_src[: sample_src.index("src/")]

    app_jsx_key = f"{prefix}src/App.jsx"
    main_jsx_key = f"{prefix}src/main.jsx"

    has_app = app_jsx_key in norm_map and bool(files[norm_map[app_jsx_key]].strip())
    if not has_app:
        pages = _discover_page_components(files)
        if pages:
            imports = "\n".join(f'import {name} from "{imp}";' for imp, name, _ in pages)
            routes = "\n".join(
                f'          <Route path="{route}" element={{<{name} />}} />'
                for _, name, route in pages
            )
            default_target = pages[0][2]
            files[app_jsx_key] = (
                'import React from "react";\n'
                'import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";\n'
                f"{imports}\n\n"
                "export default function App() {\n"
                "  return (\n"
                "    <Router>\n"
                "      <Routes>\n"
                f"{routes}\n"
                f'        <Route path="*" element={{<Navigate to="{default_target}" replace />}} />\n'
                "      </Routes>\n"
                "    </Router>\n"
                "  );\n"
                "}\n"
            )
        else:
            files[app_jsx_key] = (
                'import React from "react";\n\n'
                "export default function App() {\n"
                '  return <div style={{ padding: "24px", fontFamily: "system-ui, sans-serif" }}>Generated Application</div>;\n'
                "}\n"
            )

    if main_jsx_key not in norm_map:
        files[main_jsx_key] = (
            'import React from "react";\n'
            'import ReactDOM from "react-dom/client";\n'
            'import App from "./App.jsx";\n\n'
            'ReactDOM.createRoot(document.getElementById("root")).render(\n'
            "  <React.StrictMode>\n"
            "    <App />\n"
            "  </React.StrictMode>\n"
            ");\n"
        )

    return files
