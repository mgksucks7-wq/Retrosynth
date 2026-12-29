# Live evidence lookup
Provider: Brave Search API (https://brave.com/search/api/). You need your own key; plans, rate limits
and costs are set by the provider (check their pricing page). Enable in Settings: turn **local-only off**
and **external search on**, store the key in the OS keyring using the Settings form (or provide
`RETROSYNTH_SEARCH_API_KEY` in the app environment if the OS keyring is unavailable).
Each search shows exactly what will be sent and needs confirmation. Results are cached for 7 days.
The "official" badge comes from a domain allowlist in `backend/app/evidence.py` - review it yourself.
Snippets are leads: open the source and confirm identity and status before relying on anything.
