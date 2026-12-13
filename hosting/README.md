# Public demo
Import the repository root on Vercel with the Other framework preset. The root vercel.json builds the Vite client with VITE_PUBLIC_DEMO=1. Only api/index.py is a public function. No secrets or production database are needed. Never expose the local backend as a public service.

Each tab keeps a bounded list of synthetic actions in sessionStorage. Requests replay them in an isolated in-memory copy of a seed database. Changes disappear on tab close. Reset starts over. Use only fictional notes. The browser advances the clock while open. A run allows 128 actions and 480 units of simulation work before reset. The separate local mode retains the original persistent database, SSE, device registration and ingestion.

After deployment check GET /api/index, then POST {"view":"state"} to the same path. Confirm that a second browser session remains unaffected by a leak and that /api/control and /api/register are inaccessible.
