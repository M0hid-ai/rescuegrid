# RescueGrid web — by InitialCommitSiri

Next.js (App Router, TypeScript, Tailwind) static export, deployed to Firebase Hosting.
Pages: `/command`, `/report`, `/team?id=boat-1`, `/hazards`. All server logic is in `services/api`.

```bash
npm install
cp ../../.env.example .env.local   # keep only NEXT_PUBLIC_* values
npm run dev                        # http://localhost:3000
npm run build                      # static site in out/
npm run gen:types                  # regenerate src/types/contracts.ts from shared/schemas
```

Without `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` the map falls back to Leaflet + OpenStreetMap.
Without Firebase config the pages poll `GET /state` instead of Firestore listeners.
