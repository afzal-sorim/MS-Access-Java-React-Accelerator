# Angular to Java API Integration Report

## 1. Overview
Every generated Angular form and table component is wired to a reusable Angular API service (`ApiService` in `src/app/core/services/api.service.ts`), which communicates with Java Spring Boot REST controllers.

## 2. API Endpoint Wiring

| Angular Component | Backend Resource Path | HTTP Methods | Status |
|---|---|---|---|
| `DashboardComponent` | `/api/dashboard/stats` | GET | Connected |
| `*TableComponent` | `/api/{resource}` | GET, POST, PUT, DELETE | Connected |
| `*FormComponent` | `/api/{record_source}` | GET, POST, PUT | Connected |
| `*ReportComponent` | `/api/reports/{report_name}` | GET (PDF/CSV) | Connected |
| `LoginComponent` | `/api/auth/login` | POST | Connected |

## 3. Error Handling & Interceptors
- **Auth Interceptor (`auth.interceptor.ts`)**: Automatically attaches `Authorization: Bearer <token>` to outbound API calls.
- **Error Interceptor (`error.interceptor.ts`)**: Catches HTTP 401 Unauthorized errors and redirects to `/login`.
- **Preview Data Adapter**: Injects MS Access extraction data dynamically in preview sandbox mode for immediate UI verification.
