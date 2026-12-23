# Backend sync - ready to host (not live yet)
1. Create GitHub repo `indian-market-expiry`, push this project (repo root = project root, so `.github/workflows/daily-expiry-sync.yml` runs daily 07:00 IST Mon-Fri + manual dispatch).
2. Raw URL will be: https://raw.githubusercontent.com/syedkhush/Xpiry/main/backend-sync/expiries.json
3. In app Dashboard > Backend sync, paste that URL (replace YOUR-USERNAME), tap Sync now. App auto-syncs on open after that; offline it uses bundled/cached data and shows last synced time.
Until hosted, app honestly shows "Ready to host" and uses bundled offline data. JSON is versioned: version/schemaVersion/updatedAt/source/holidays/expiries (with shiftedFrom).
