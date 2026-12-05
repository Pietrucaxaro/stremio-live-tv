# Live TV for Stremio

Public four-country catalogue. Open the hosted setup page or install the manifest in Stremio. Source selection for this edition uses HTTPS playlists on selected video hosts. URLs with query strings and feeds requiring request headers are excluded. public_checks.json stores dated Malta results by SHA-256 fingerprint. The workflow refreshes weekly. Set Settings > Pages to GitHub Actions for the hosted setup page. Run python verify.py to validate the snapshot.

## Optional search inside Stremio

The existing GitHub Pages manifest is unchanged and remains the no-hosting option for Discover. Pages serve static files, so they cannot return search results for arbitrary channel names. The optional module in `search-worker/worker.mjs` adds a search-only Live TV catalogue and reuses the same country lists, metadata and stream responses from Pages. It does not host or relay the video.

To try it, use a separate Cloudflare Workers Free project. From the repository root, run `npx wrangler dev search-worker/worker.mjs` for a local preview; publishing to your Cloudflare account is a separate step. Configure the project's Worker entry point as `search-worker/worker.mjs` and leave Worker request logging and tracing off. Stremio will send global search terms to the Worker, even when they aren't channel names; the code does not log or forward those terms to GitHub Pages.

Before replacing your existing add-on, verify the Worker returns JSON at `/manifest.json`, `/catalog/tv/dlatv_search/search=La%20S%C3%A9ptima.json` and `/catalog/tv/dlatv_search/search=TVM%2B.json`. A made-up name should return `{"metas":[]}`. The two manifests have the same add-on ID: replace the old installation with the Worker's HTTPS `/manifest.json` URL for the Windows test, and reinstall the original Pages URL to roll back. Verify both a search result and an unchanged Discover playback before switching other devices.
