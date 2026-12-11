# Dynamic Frontend Framework Selection – React & Angular Integration

## Overview

This implementation plan details the addition of **Angular** support alongside the existing **React** frontend generation engine in the Access2Java migration tool. Users will be able to dynamically select either React or Angular during migration scope configuration, and the system will generate a fully functional, buildable project using the chosen framework.

## User Review Required

> [!IMPORTANT]
> - **Zero Disruption to React:** The existing React generation engine and outputs remain 100% untouched and fully backward compatible.
> - **Angular Engine:** Introduces a comprehensive Angular generation engine (`converter/app/generators/angular/`) using modern standalone components, Angular Router, Reactive Forms, and HttpClient services.
> - **UI Scope Selection:** The frontend migration scope card will dynamically expand when selected to let the user choose between React and Angular.

## Open Questions & Assumptions

- **Assumption:** Generated Angular applications will communicate with the same Spring Boot REST backend endpoints as the React applications.
- **Assumption:** Default framework is React if not explicitly specified.

## Proposed Changes

### 1. Configuration & Backend Models
#### [MODIFY] [database.py](file:///C:/Users/ST-SUBRAMANI/Downloads/access2java ford version/converter/app/database.py) & [mongo_repos.py](file:///C:/Users/ST-SUBRAMANI/Downloads/access2java ford version/converter/app/mongo_repos.py)
- Add `frontend_framework` field (string, default `"react"`) to `JobModel` and `MongoJob`.

#### [MODIFY] [main.py](file:///C:/Users/ST-SUBRAMANI/Downloads/access2java ford version/converter/app/api/main.py)
- Update job creation and configuration endpoints to accept and validate `frontend_framework` (`"react"` or `"angular"`).
- Route modernization orchestration to the appropriate frontend generator based on `frontend_framework`.

---

### 2. Angular Generation Engine
#### [NEW] [generator.py](file:///C:/Users/ST-SUBRAMANI/Downloads/access2java ford version/converter/app/generators/angular/generator.py)
- Implements the main Angular project generator, creating workspace structure (`angular.json`, `package.json`, `tsconfig.json`, `src/app/`), standalone components, services, and routing based on extracted Access database metadata.

#### [NEW] [components_generator.py](file:///C:/Users/ST-SUBRAMANI/Downloads/access2java ford version/converter/app/generators/angular/components_generator.py)
- Generates Angular standalone components, data tables, form controls, and dashboard views corresponding to MS Access forms and tables.

#### [NEW] [service_generator.py](file:///C:/Users/ST-SUBRAMANI/Downloads/access2java ford version/converter/app/generators/angular/service_generator.py)
- Generates Angular HttpClient services and interceptors communicating with Spring Boot backend APIs.

---

### 3. Frontend Selection UI
#### [MODIFY] Frontend UI / Migration Scope Component
- Update the migration scope UI to show React and Angular selection cards when **Frontend** is enabled, matching the existing blue theme and design specifications.

---

### 4. Verification & Testing
#### [NEW] [test_angular_generator.py](file:///C:/Users/ST-SUBRAMANI/Downloads/access2java ford version/converter/app/generators/angular/test_angular_generator.py)
- Automated tests verifying Angular project generation, compilation, and structure.

## Verification Plan

### Automated Tests
- Run `pytest converter/app/generators/angular/test_angular_generator.py` and existing test suites.
- Verify React tests continue passing (`pytest converter/test_react_generator.py`).

### Manual Verification
- Test selecting React vs Angular in the migration scope UI.
- Verify generated Angular project structure and build capability.
