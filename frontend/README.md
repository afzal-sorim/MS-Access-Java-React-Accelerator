# PeopleManager1

> Modernized React frontend, converted from MS Access.

## Quick Start

```bash
npm install
npm run dev        # Start dev server on http://localhost:3000
```

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start Vite dev server with HMR |
| `npm run build` | Production build to `dist/` |
| `npm run preview` | Preview production build |
| `npm run lint` | Run ESLint on all source files |
| `npm run lint:fix` | Auto-fix lint errors |
| `npm run format` | Format all files with Prettier |
| `npm run format:check` | Check formatting without changes |
| `npm run test` | Run tests in watch mode |
| `npm run test:run` | Run tests once (CI) |
| `npm run test:coverage` | Run tests with coverage report |

## Architecture

```
src/
├── App.jsx                 # Composes ErrorBoundary + Router + AppLayout + AppRouter
├── main.jsx                # Entry point
├── index.css               # Global imports (tokens, reset, theme)
├── components/
│   ├── common/             # Reusable UI primitives (Button, FormField, DataTable, ...)
│   └── layout/             # Theme-specific application shell
├── routes/AppRouter.jsx    # All route definitions
├── hooks/useApi.js         # Data-fetching hook (loading / error / refetch)
├── pages/                  # One page per Access form (+ *.module.css, __tests__/)
├── services/
│   ├── apiClient.js        # Axios instance + interceptors + ApiError
│   ├── <Entity>Service.js  # Per-entity CRUD (getAll, getById, create, update, remove)
│   ├── mockData.js         # Sample data used when the backend is unreachable
│   └── __tests__/          # Service CRUD tests
├── styles/                 # tokens.css, reset.css
└── test/setup.js           # Vitest + jest-dom setup
```

Set `VITE_API_BASE` to point the client at a different backend (default `/api`).

## Source Database

- **Tables**: 32
- **Forms**: 50
- **API Base**: `/api` (proxied to Spring Boot backend on port 8080)

## Technology Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| UI | React | 19.2.8 |
| Routing | React Router | 7.18.2 |
| HTTP Client | Axios | 1.20.0 |
| Build Tool | Vite | 8.2.1 |
| Linting | ESLint | 9.27.0 |
| Formatting | Prettier | 3.5.3 |
| Testing | Vitest + Testing Library | 3.2.1 |
