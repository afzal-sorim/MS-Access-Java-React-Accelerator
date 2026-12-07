# MS Access to Java/React Accelerator

The application has one FastAPI backend (`run_backend.py` ->
`converter.app.api.main:app`) and a Vite/React frontend in `ui/`. The backend
serves conversion, job, operations, BRD, and LLM APIs under `/api`.

## Local development

1. Install Python dependencies with `pip install -r converter/requirements.txt`.
2. Copy `converter/.env.example` to `converter/.env`. Keep credentials out of
   source control.
3. Install/start Ollama and pull the model configured in `OLLAMA_MODEL` (the
   example uses `deepseek-r1:1.5b`).
4. Start the backend with `python run_backend.py`.
5. In another terminal, run `cd ui`, `npm ci`, then `npm run dev`. The Vite
   development server proxies `/api` and `/ws` to `http://localhost:8000`.

Set `OLLAMA_API_KEY` when the Ollama gateway requires a bearer token. For a
local deterministic-only conversion, `LLM_REQUIRED=false` allows the schema
analysis to use its deterministic fallback; the job response and generated
schema-analysis metadata distinguish that fallback from AI-assisted analysis.
Set `LLM_REQUIRED=true` to require a live endpoint and installed configured
model before a migration job is queued.

## Render deployment

Deploy the repository using `render.yaml`. The blueprint wires the frontend
and backend service hosts through Render service references; no service URL
needs to be embedded in the frontend bundle or CORS defaults.

Render does not load `.env.example` as a deployment configuration file. Add
environment variables under each Render service's **Environment** settings
(or configure them in `render.yaml`). The blueprint already sets the frontend
`VITE_API_URL` to the backend host. If configuring the frontend manually, set
`VITE_API_URL` to the public backend URL (for example,
`https://<backend-service>.onrender.com`) and redeploy so the static bundle is
rebuilt. `VITE_API_BASE_URL` is also accepted as a compatibility alias.

In the backend service environment, provide:

- `MONGODB_URI`: the Atlas-provided `mongodb+srv://` connection string. Store it
  only as a Render secret; URL-encode reserved characters in the database
  username/password.
- `MONGODB_DATABASE`: database name (the blueprint defaults to `access2java`).
- `MONGODB_REQUIRED=true`: prevents authentication from silently falling back
  to the ephemeral SQLite user store. The backend will not start if Atlas
  cannot be reached.
- `OLLAMA_BASE_URL`: the remotely reachable Ollama base URL, including any
  tunnel/gateway hostname. A Render container cannot access Ollama on a
  developer's `localhost`.
- `OLLAMA_MODEL`: the exact model tag installed on that Ollama service (for
  example, a DeepSeek tag).
- `OLLAMA_API_KEY`: optional bearer credential for an authenticated Ollama
  gateway. Store it only as a Render secret.

The Render blueprint sets `LLM_REQUIRED=true`. Job creation calls
`/api/llm/status` provider validation before queueing work, and startup checks
the configured provider/model against its live model list. A failed check
prevents Render from reporting a healthy, AI-capable service. Render URLs
pointing at `localhost` are rejected. Use `LLM_TIMEOUT` and
`LLM_MAX_RETRIES` to adjust bounded request timeouts and transient retries.
`FRONTEND_URL` is sourced from the Render frontend service for CORS.

For Atlas TLS/handshake errors, confirm the cluster is running and the Atlas
Network Access list includes the Render service's outbound IP ranges. Use the
connection string copied from Atlas and ensure special characters in the
username/password are percent-encoded. Do not disable TLS certificate
verification or leave `0.0.0.0/0` open as a production workaround. A
`TLSV1_ALERT_INTERNAL_ERROR` occurs before MongoDB authentication; if the URI
and Atlas access list are correct, check Render outbound networking and the
Python/PyMongo TLS runtime.

After deployment, verify `/health`, `/ready`, `/api/llm/models`,
`/api/llm/status`, `/api/jobs`, `/api/ops/summary`, `/api/ops/jobs`, and
`/api/ops/llm-calls` on the backend host. `/api/llm/status` performs a real
authenticated model-list check; it does not report configured-only status as
connected.

## LLM environment variables

`LLM_PROVIDER` selects `ollama` (default) or `openrouter`. Ollama accepts
`OLLAMA_BASE_URL`, `OLLAMA_HOST`, or the legacy `LLM_BASE_URL`, plus
`OLLAMA_MODEL`/`LLM_MODEL`. OpenRouter accepts `OPENROUTER_BASE_URL`,
`OPENROUTER_MODEL`, and `OPENROUTER_API_KEY`. Credentials stay on the
backend. `GET /api/llm/models` discovers available models;
`POST /api/llm/generate` supports both JSON responses and NDJSON streaming
with `"stream": true`.

## Verification

Backend tests: `python -m pytest converter -q`

Frontend production build: `cd ui` then `npm run build`
