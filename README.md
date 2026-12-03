# Live TV for Stremio

Public four-country catalogue. Open the hosted setup page or install the manifest in Stremio. Source selection for this edition uses HTTPS playlists on selected video hosts. URLs with query strings and feeds requiring request headers are excluded. public_checks.json stores dated Malta results by SHA-256 fingerprint. The workflow refreshes weekly. Set Settings > Pages to GitHub Actions for the hosted setup page. Run python verify.py to validate the snapshot.
