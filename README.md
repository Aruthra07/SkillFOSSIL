# The Living Heritage Archive

**Every Story Deserves to Live Beyond Its Time.**  
*Preserving the memories, traditions, skills, stories, and cultural knowledge that connect generations.*

---

## Architecture — Five Core Products + Real-World Heritage & Travel Companion

### Core Five Modules
1. **CultureGraph** (`/culture`) — Interactive knowledge graph (React Flow), cultural map, timeline with date precision (`verified`, `approximate`, `range`, `unknown`), and regional comparison.
2. **EchoArchive** (`/echo`) — Private-by-default multimedia memory vault (`JPEG`, `PNG`, `WebP`, `MP4`, `MOV`, `MP3`, `WAV`, `PDF`, `DOCX`, `TXT`, `MD`) served via expiring HMAC-signed URLs with strict per-owner semantic search.
3. **MemoryBridge** (`/memory-bridge`) — Guided 11-category oral-history interview studio with browser audio recording, separated consent controls, dynamic follow-ups, and passage-grounded "Ask the Knowledge Keeper" Q&A (no impersonation).
4. **SkillFossil** (`/skills`) — Craft taxonomy, practitioner directory, documentation studio, mediated training requests, and a Skill Disappearance Radar separating archive coverage from independent decline evidence.
5. **HeritageAR** (`/heritage`) — Monuments, Heritage Trails, interactive Three.js 3D architectural study viewer, Time Travel epistemic layers, and honest AR integration boundary.

### Phase 2 Real-World Integrations
- **Cultural Discovery Atlas** (`/atlas`) — MapLibre GL JS + OpenStreetMap raster tiles, live Nominatim/Photon geocoding + Wikipedia REST summary enrichment, Overpass API nearby discovery (2/5/10/25 km) and 9-tab place dossiers (`Overview | History | Culture | Architecture | GI Products | Nearby | Travel | Gallery | Sources`).
- **GI Heritage Explorer** (`/gi`) — Official IP India GI Registry records (Kancheepuram Silk App #15, Aranmula Kannadi App #3, Kondapalli Bommallu App #44, Thanjavur Paintings App #47, Thanjavur Art Plate App #63, Madurai Sungudi App #21, Chettinad Kottan App #200) + CSV registry importer (`POST /api/v1/gi/import`).
- **Travel Planner, Public Transit & Stays** (`/travel`) — Server-side OSRM / optional OpenRouteService routing (`driving`, `walking`, `cycling`), Google Maps & OpenStreetMap external navigation links, honest Ola deep link & Rapido website hand-off, GTFS ZIP timetable ingestion & transit explorer with freshness labels, OpenStreetMap accommodation finder, and "Experience the Place Like a Local".
- **The Heritage Dispatch** (`/dispatch`) — Live RSS/Atom editorial aggregator (`feedparser`) over UNESCO World Heritage, ScienceDaily Archaeology, and Smithsonian History feeds with canonical URL deduplication, short excerpts, and publisher attribution.
- **Immersive Reading Room & Themes** — Animated cover & page-flip book reader (`ImmersiveBookReader`), Web Speech API Read Aloud with dynamic voice checks, persistent reading progress, multilingual selector (`en`, `ta`, `hi`, `te`, `ml`, `kn`), and three themes (`Daylight Explorer`, `Candlelight Archive`, `Night Expedition`).

---

## Local Development Setup

### 1. Backend (Python 3.13+ & FastAPI)
```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```

Run all backend tests:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### 2. Frontend (Node.js LTS & Next.js)
Note: In Windows PowerShell, use `npm.cmd` if PowerShell's script execution policy restricts `npm.ps1` (or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`).
```powershell
cd frontend
npm.cmd install
npm.cmd run typecheck
npm.cmd run build
npm.cmd run start
```

Open `http://localhost:3000`.

---

## External APIs, Free-Tier Limits & Attribution

| Provider | Used For | Key Required? | Attribution & Terms |
|---|---|---|---|
| **OpenStreetMap & Nominatim / Photon** | Map tiles, geocoding | No (set `NOMINATIM_USER_AGENT`) | `© OpenStreetMap contributors` (ODbL); Nominatim max 1 req/s + DB cache |
| **Overpass API** | Nearby heritage, food, stays, stations | No | `© OpenStreetMap contributors`; cached per place in `nearby_places` & `accommodation_records` |
| **OSRM Public Demo** | Driving, walking, cycling routes | No | Routing via OSRM & OpenStreetMap contributors; falls back cleanly to geodesic distance |
| **OpenRouteService** | Optional alternative router | Optional `OPENROUTESERVICE_API_KEY` | Free tier daily quota applies |
| **Wikipedia REST API** | Historical place summaries | No | CC BY-SA 4.0 attribution & page link retained |
| **IP India GI Registry** | Registered Indian GI records | No | Government public register; CSV importer avoids aggressive scraping |
| **CUMTA / India GTFS** | Public transport timetables | No (optional `CUMTA_GTFS_URL` or ZIP upload) | Static timetables explicitly labeled vs live feeds |
| **Ola / Rapido** | Ride-booking hand-off | Optional `OLA_UTM_SOURCE` / `OLA_PARTNER_TOKEN` | Ola uses official deep link; Rapido has no open consumer API (website hand-off only) |
| **RSS/Atom Publishers** | Heritage Dispatch | No | Excerpts + canonical links only (`UNESCO`, `ScienceDaily`, `Smithsonian`) |
| **Google Gemini API** | Optional AI extraction/embeddings | Optional `GEMINI_API_KEY` | Falls back to deterministic local extractive retrieval |
| **Browser Web Speech API** | Read Aloud | No | Voice availability depends on user OS/browser |

---

## Development Demonstration Accounts
- **Explorer:** `explorer@heritage.example.org` / `ArchiveExplorer!2026`
- **Knowledge Keeper:** `keeper@heritage.example.org` / `ArchiveKeeper!2026`
- **Reviewer:** `reviewer@heritage.example.org` / `ArchiveReviewer!2026`
- **Administrator:** `admin@heritage.example.org` / `ArchiveAdmin!2026`
# SkillFOSSIL
