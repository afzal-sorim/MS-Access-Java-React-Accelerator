# Project Packages & Architecture Overview

This document provides a comprehensive inventory and count of all internal architectural packages/modules and external dependencies in the **MS-Access-Java-React-Accelerator** project.

---

## 📊 Summary Count

| Category | Count | Description |
| :--- | :--- | :--- |
| **Internal Backend Packages** | 15 core packages | Python backend modules handling extraction, analysis, IR, and code generation. |
| **Internal Frontend Modules** | 5 core directories | React Vite UI packages handling components, context, services, and utils. |
| **External Frontend Dependencies** | 9 npm packages | React, routing, UI icons, charts, ERD, and build plugins (`package.json`). |
| **External Backend Dependencies** | 14 libraries | FastAPI, Pydantic, SQLAlchemy, MongoDB drivers, JWT auth (`requirements.txt`). |

---

## 🏗️ 1. Internal Backend Packages (`converter/app/`)

There are **15 core internal Python packages/modules**:

1. **`access/`** (`extractor.py`, `local_source.py`) — Extracts MS Access tables, queries, forms, macros, and relationships.
2. **`analyzers/`** (`business_rules.py`, `vba.py`, `vba_ast.py`, `query.py`, `macro.py`) — Parses VBA Abstract Syntax Trees (AST), queries, and business logic.
3. **`api/`** (`main.py`, `auth/`) — FastAPI REST endpoints and authentication router.
4. **`build/`** (`pipeline.py`, `repair.py`, `validator.py`) — Manages the multi-stage conversion pipeline, automated code repair, and validation.
5. **`corpus/`** (`init_corpus.py`, `models.py`, `runner.py`) — Project corpus initialization and runner.
6. **`generators/`** — Code generation engines:
   * `spring/` — Java Spring Boot backend generator.
   * `react/` — React frontend and theme generators (*Classic*, *Material*, *Modern*, *Exact*).
   * `database/` — PostgreSQL DDL and schema generator.
7. **`graph/`** (`builder.py`) — Builds dependency graphs across tables, queries, and forms.
8. **`ir/`** (`builder.py`, `models.py`) — Intermediate Representation builder and models.
9. **`jobs/`** (`models.py`) — Background job state models.
10. **`llm/`** (`provider.py`) — LLM integration provider.
11. **`reporting/`** (`model.py`, `spring_reports.py`, `sql_translate.py`) — Report generation and SQL translation.
12. **`supportability/`** (`engine.py`) — Analyzes object supportability and migration feasibility.
13. **`validation/`** (`contract.py`) — Code contract validation.
14. **`versions/`** — Target technology version management.
15. **`root modules`** (`database.py`, `expressions.py`, `naming.py`, `query_engine.py`, `strategy.py`, `manifest.py`, `mongo_repos.py`) — Core utilities and data storage access.

---

## 🖥️ 2. Internal Frontend Modules (`ui/src/`)

There are **5 primary internal React directories/packages**:

1. **`components/`** — UI pages (`LoginPage.jsx`, `SignUpPage.jsx`, `ProtectedRoute.jsx`) and the 6-step Migration Wizard (`components/wizard/steps/`).
2. **`context/`** — Global state management (`AuthContext.jsx`, `WizardContext.jsx`).
3. **`services/`** — API communication (`api.js`).
4. **`styles/`** — Global styling and CSS (`index.css`).
5. **`utils/`** — Parsers, constants, and helpers (`accessParser.js`, `constants.js`, `helpers.js`).

---

## 📦 3. External Package Dependencies

### A. Frontend Dependencies (`ui/package.json`) — **9 Packages**
* **`react`** (v19.2.8) — UI library
* **`react-dom`** (v19.2.8) — React DOM renderer
* **`react-router-dom`** (v7.18.2) — Client-side navigation & routing
* **`lucide-react`** — Modern icon set
* **`recharts`** — Data visualization and charts for wizard discovery stats
* **`quick-erd`** — Entity-Relationship diagram generator
* **`@codesandbox/sandpack-react`** — In-browser code editor/sandbox preview
* **`vite`** (v8.2.1) — Build tool and dev server *(Dev Dependency)*
* **`@vitejs/plugin-react`** (v6.0.5) — React Vite plugin *(Dev Dependency)*

### B. Backend Dependencies (`converter/requirements.txt`) — **14 Libraries**
* **`fastapi`** — Asynchronous web API framework
* **`uvicorn`** — ASGI server for FastAPI
* **`pydantic`** — Data validation and parsing
* **`sqlalchemy`** — SQL database toolkit and ORM
* **`jinja2`** — Template rendering engine for code generators
* **`pywin32`** — Windows COM automation (for Access DB driver interoperability on Windows)
* **`motor`** — Async MongoDB driver for user accounts and metadata
* **`pymongo`** — Synchronous MongoDB driver
* **`passlib`** (with bcrypt) — Password hashing and security
* **`python-jose`** — JWT token creation and validation for authentication
* **`python-dotenv`** — Environment variable management
* **`itsdangerous`** — Secure token signing and data verification
* **`httpx`** — Asynchronous HTTP client
* **`aiosqlite`** — Async SQLite database support
