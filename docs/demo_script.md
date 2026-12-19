# AgriShield Live Demo Script (5 Minutes)

1. **Seed & Run Offline Pipeline**
   ```powershell
   .\.venv\Scripts\python.exe scripts/seed_demo.py
   ```
   Point out the Ooty contrast:
   - `P001` (Murugan's Valley Bottom Nursery, 2470m, cold pocket, tomato seedling): **Frost=High (~1.98°C)** + **Rain=heavy (66mm tomorrow afternoon)** -> combined Tamil + English advice to cover seedlings before sunset, clear drains, and delay spraying.
   - `P002` (Murugan's Upper Ridge Plot, 2080m, non-cold-pocket): **Frost=Low (~7.52°C)**.

2. **Start Backend & Dashboard**
   ```powershell
   # Terminal 1
   .\.venv\Scripts\python.exe -m src.cli serve --port 8000
   # Terminal 2
   cd dashboard && npm run dev
   ```
   Open `http://localhost:5173`.

3. **Walk Through Dashboard**
   - **Honesty Banners**: Show "SIMULATED DATA", "UNVERIFIED AGRONOMY DATA", and "Decision aid, not a guaranteed forecast".
   - **Risk Map**: Toggle between **Frost Risk** and **Rain Risk**; click `P001` vs `P002` in Ooty.
   - **Alerts Table**: Show English + Tamil combined message, confidence (`Medium`), and `SIMULATED_DELIVERED` status.
   - **Phone Simulator**: Click **Open Phone** on `P001`, show the Tamil SMS on the basic-phone screen, and play the WAV audio alert.
   - **Feedback & Calibration**: Submit a report (`frost hit my seedlings` on `P001`), export CSV, and show the `VillageCalibration` counter incrementing.
