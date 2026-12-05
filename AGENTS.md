# Project convention

Keep this structure for future course projects: backend/app/core for shared config,
async DB and security; backend/app/modules/<feature>/{router,schemas,models,service}.py
for each feature. Queries and business rules live together in service.py.
Register routers in backend/app/main.py. Preserve Alembic revision history.
frontend/ is intentionally empty in lesson 21. When requested, add Next.js App
Router in frontend/src/app, primitives in components/ui, feature UI/API in features,
base fetch in lib/api.ts; use pnpm, output: standalone, prod/dev Dockerfiles.
Never add fake frontend files before that step. Never put secrets in source.
Run backend tests against an isolated PostgreSQL database, then Compose validation
and a container smoke test. Deploy only after repository-owner authorization.
