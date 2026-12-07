# MS Access to Java/React Accelerator

The application has one FastAPI backend (`run_backend.py` ->
`converter.app.api.main:app`) and a Vite/React frontend in `ui/`. The backend
serves conversion, job, operations, BRD, and LLM APIs under `/api`.

## Local development

1. Install Python dependencies with `pip install -r converter/requirements.txt`.
2. Copy `converter/.env.example` to `converter/.env`. Keep credentials out of
   source control.
3. Create a Groq API key and set `GROQ_API_KEY` in `converter/.env`. The
   example model is `openai/gpt-oss-20b`.
4. Start the backend with `python run_backend.py`.
5. In another terminal, run `cd ui`, `npm ci`, then `npm run dev`. The Vite
   development server proxies `/api` and `/ws` to `http://localhost:8000`.

For a deterministic-only conversion without a Groq key,
`LLM_REQUIRED=false` allows schema analysis to use its deterministic fallback;
the job response and generated schema-analysis metadata distinguish that
fallback from AI-assisted analysis. Set `LLM_REQUIRED=true` to require a live
provider and configured model before a migration job is queued.

## Render deployment

Deploy the repository using `render.yaml`. The blueprint wires the frontend
API URL through a Render service reference. `FRONTEND_URL` and
`A2J_CORS_ORIGINS` are set to the frontend's public origin for backend CORS;
update both if the frontend URL changes.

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
- `GROQ_API_KEY`: the API key from your Groq account. Store it only as a Render
  secret and rotate any key that has been shared or committed.
- `GROQ_MODEL`: a model enabled for your Groq account (the blueprint defaults
  to `openai/gpt-oss-20b`).
- `GROQ_BASE_URL`: the Groq API base URL (the blueprint defaults to
  `https://api.groq.com/openai/v1`).

The Render blueprint sets `LLM_PROVIDER=groq` and `LLM_REQUIRED=true`. Job
creation calls `/api/llm/status` provider validation before queueing work, and
startup checks the configured provider/model against its live model list. A
failed check prevents Render from reporting a healthy, AI-capable service.
Use `LLM_TIMEOUT` and
`LLM_MAX_RETRIES` to adjust bounded request timeouts and transient retries.
`FRONTEND_URL` and `A2J_CORS_ORIGINS` must exactly match the deployed frontend
origin.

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

`LLM_PROVIDER` selects `groq` (default) or `openrouter`. Groq accepts
`GROQ_BASE_URL`, `GROQ_MODEL`, and `GROQ_API_KEY`. OpenRouter accepts
`OPENROUTER_BASE_URL`, `OPENROUTER_MODEL`, and `OPENROUTER_API_KEY`.
Credentials stay on the backend. `GET /api/llm/models` discovers available models;
`POST /api/llm/generate` supports both JSON responses and NDJSON streaming
with `"stream": true`.

## Verification

Backend tests: `python -m pytest converter -q`

Frontend production build: `cd ui` then `npm run build`
