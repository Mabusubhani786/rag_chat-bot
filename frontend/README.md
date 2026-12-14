# DocuMind frontend

Install dependencies with `npm ci` and start the development server with `npm run dev`.

Copy [.env.example](.env.example) to `.env` when creating a local config. `NUXT_PUBLIC_API_BASE` sets the backend API URL through Nuxt runtime config. It defaults to `http://127.0.0.1:8000/api/v1`. Keep API keys, local bearer tokens, and provider credentials in the backend environment.

Run `npm run build` to produce the Nuxt server. Set `NUXT_PUBLIC_API_BASE` in the process environment when deploying it. See the [project README](../README.md) for the backend and worker commands.
