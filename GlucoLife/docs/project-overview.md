# GlucoLife (working name): project overview

As of 2026-12-02. A self-initiated product concept, not a launched product or a medical device.

- Product spec (PRD): [product-spec.md](product-spec.md)
- Features list (54 features with area, phase and prototype status): [features.csv](features.csv)
- Clickable prototype: [../prototype](../prototype) (live at https://www.dhavalkhamar.com/glucolife/app/)
- Case study: [../case-study](../case-study) (live at https://www.dhavalkhamar.com/glucolife/)
- iPhone and Android design mockups: [../design-mockups](../design-mockups)

Key decisions so far:
- Launch market (decided 2026-12-02): the US only, for now. Glucose is shown in mg/dL only; an mmol/L setting waits until the app launches outside the US.
- Launch segment: adults with type 2 diabetes or prediabetes. Type 1 users and caregivers come in Phase 2.
- MVP data path: Dexcom API plus Apple Health and Health Connect. Libre comes in through the health platforms until there is a direct partnership (see the US risk under CGM integration).
- Supported CGMs (decided 2026-12-02): Dexcom and FreeStyle Libre only. MiniMed (Medtronic) is out of scope.
- Regulatory stance: a general-wellness and lifestyle product. It never recommends insulin or medication doses. Predictive alerts need a regulatory review first.
- Revenue: a Plus subscription, a 15–20% marketplace take rate, and Coach Pro tools. B2B starts in Phase 3.
- Phases: MVP in months 0–6, Grow in months 6–12, Scale in months 12–24, with outcome gates between phases.

Scope decisions (2026-12-02):
- Recipes: 200 recipes is enough for the MVP (the spec said 300).
- Blood pressure: stays as it is for the MVP (today's reading only; no morning and evening averages or flags).
- Coach marketplace: moves to Phase 2 as a whole (booking, coach profiles, payments, data sharing with coaches, quality controls). The prototype and mockup screens stay as a preview. Marketplace revenue therefore starts in Phase 2.
- Units: mg/dL only for the US launch; the units setting is out of the MVP.

MVP coverage check (2026-12-02): working in the prototype: fingerstick entry, daily timeline (meals, doses, fingersticks, workouts and sleep), meal logging (photo or typed, with macros), activity library, AI coach chat, glucose stats (today, 30 and 90 days), and the stale-reading label. Screens only: device sync. Still missing for the MVP: Plus subscription and free tier, and barcode scanning. iPhone and Android design mockups exist; the real apps are not built. No accounts, backend or saved history in the prototype by design.

Stale readings (prototype, 2026-12-02):
- When the latest CGM reading is more than 15 minutes old, the number greys out, the trend arrow is replaced by "No signal", the chart shows a "no data" gap, alerts and glucose-based suggestions pause, and the next-step card asks for a fingerstick. A fingerstick taken during the gap is shown as the current value without a trend. The AI coach is told the reading is out of date.
- The prototype has a "Simulate lost CGM signal" button; any new reading clears the state.

Daily timeline for sleep and workouts (prototype, 2026-12-02):
- The Today chart shades last night's sleep and shows each workout as a bar for its length, next to meals, doses and fingersticks.
- A Sleep and activity card lists sleep (bedtime, length, wake-ups, against the 7-hour goal, overnight glucose range and lows) and each workout (time, length, source, and glucose at the start against 30 minutes after it ends).
- Workouts logged from Move or the Today walk button appear there and are saved across reloads; sample sleep and a morning walk stand in for Apple Health and Health Connect data. The AI coach gets last night's sleep and today's workouts as context.

iPhone and Android design mockups (2026-12-02):
- 16 screens side by side, iPhone (Apple style) and Android (Material 3): Today, Log meal, Food, Move, Coach, Medications, Coaches and Book a coach. Same content as the prototype; the Coaches screens preview the Phase 2 marketplace.

Glucose stats (prototype, 2026-12-02):
- Today's stats card has Today, 30 days and 90 days. Shows average glucose, GMI (estimated A1C = 3.31 + 0.02392 × average mg/dL; 30 and 90 days), time in range 70–180, below 70, below 54, above 180, above 250, and variability (CV), each against the consensus goals (in range over 70%, below 70 under 4%, below 54 under 1%, above 180 under 25%, above 250 under 5%, CV 36% or less). The 30-day view compares with the 30 days before; 30 and 90 days show a bar chart of daily averages. Today shows the day's low and high.
- The 90-day history is generated sample data (a user improving over three months); the real app computes the same stats from stored CGM readings.

AI coach (2026-12-02, folder `backend/coach`):
- Flow: safety rules before the model (fixed replies for emergencies, self-harm with 988, possible lows with the 15-15 rule, and dose requests; no model call) -> Claude with system rules and the user's data in <user_data> (glucose now and trend, today's and 30-day stats, meals with macros, medications, doses, activity, sleep) -> a check on the reply that blocks any instruction to take, change, skip or stop a dose and flags it for clinical review.
- Prototype: Coach tab streams real Claude replies (platform quick tier) when opened in the Claude app, keeping the last 20 turns; outside it, labeled sample replies. Same rules and reply check as the backend.
- Backend: `coach.py` (Coach.respond / Coach.stream, claude-sonnet-5-5 at effort low, system prompt marked for prompt caching, which applies once the prompt passes 512 tokens), `api.py` (`POST /v1/coach/chat`, server-sent events), 31 tests with a fake Claude client. In production the user data snapshot is built on the server, conversations are stored per user, and flagged replies go to a clinician review queue.
- Before launch: an eval set of a few hundred questions (including dose questions phrased many ways) run on every release; curated coaching content; compare Sonnet at low and medium effort and Haiku on quality, latency and cost. With a US-only launch, a classifier for non-English safety rules can wait, though US users writing in Spanish or Hindi should still be covered by the eval set.

CGM integration (researched 2026-12-02):
- Dexcom: public developer program at developer.dexcom.com. OAuth 2.0 authorization code flow, v3 REST endpoints (egvs, events, devices, dataRange, alerts, calibrations). Sandbox access is immediate; production for more than a handful of users needs Dexcom Strategic Partnerships approval (takes weeks to months, so apply early). The standard API has a data delay; real-time data is only through invited partner APIs.
- Libre: Abbott has no public developer API. Access is by partnership (examples: Omada, Tidepool, Glooko cloud-to-cloud via LibreView).
- Risk to the MVP assumption, now central because the launch is US-only: the US Libre apps do not appear to write glucose to Apple Health, so "Libre through the health platforms" may not work. Verify on real US devices (Apple Health and Health Connect) before relying on it.
- Libre fallback options: apply to Abbott's partner program; or connect through an aggregator (Tidepool or Glooko) if either offers data out to partner apps; or let users import LibreView CSV exports as a stopgap. Do not use unofficial LibreLinkUp login scrapers in production (stored passwords, terms of use, fragile).
- MiniMed (for the record): no public API; options were Glooko/Tidepool or a MiniMed partnership. Dropped.

Exercise library (built 2026-12-02, folder `data/exercises`, data in `exercises.json` / `exercises.csv`, rebuilt by `build_exercises.py`):
- 100 exercises: 40 cardio, 30 strength, 30 mind-body. Intensity: 46 easy, 40 moderate, 14 vigorous. 82 low impact, 27 need no equipment, 13 marked good after meals (short walks, easy cycling, step-ups, chair cardio, movement snacks, mindful walking).
- Each has intensity, typical minutes, equipment, setting, steps, and diabetes safety tips added by fixed rules: glucose check and fast carbs for insulin or sulfonylurea users (all but easy mind-body); doctor check before vigorous exercise with heart disease, retinopathy or uncontrolled blood pressure; breathe out on effort for strength; shoes and foot checks for cardio; a wall or chair for balance moves; no head-below-heart poses with retinopathy or high blood pressure; the after-meal tip.
- Move tab: search, filters (category, intensity, low impact, no equipment, good after meals), detail with steps and safety, and Log this activity, which adds minutes to the weekly 150-minute goal, counts a strength day, and puts the workout on Today's timeline (saved across reloads). The weekly minute total itself isn't saved across reloads yet.
- Before launch: review by a certified exercise professional and a diabetes educator, and add demonstration videos or illustrations.

Meal logging with macronutrients (2026-12-02):
- One form: optional photo, Meal (breakfast, lunch, dinner, snack), What you ate, then a single Estimate nutrients button. With a photo, Claude estimates from the photo and the typed text goes along as a note ("half the rice, diet soda"); without a photo, Claude estimates from the typed text. Nothing entered asks for one or the other. Estimating starts only on the button, not when a photo is picked. The user's typed text is never overwritten.
- Each estimate returns, per food, grams, carbs (with a likely range), fiber, protein, fat and calories (4/4/9 kcal per g, minus 2 per g of fiber), plus meal totals. Every number is editable before saving.
- Typed descriptions use the amounts given; with no amount Claude assumes a typical adult portion at lower confidence. The description is wrapped in <meal> tags and treated only as food.
- Plain foods that match the nutrition table get all four values (carbs, fiber, protein, fat) from the table; mixed dishes (curry, stew, stir-fry, sandwich, anything "with"), coated or sweetened foods, and soupy dal keep Claude's whole-item estimate so sauce and oil aren't missed.
- Saved meals show in a Today's food card with daily carbs, protein, fat and calories, and as markers on the glucose chart.
- Backend (folder `backend/carb_estimator`): `POST /v1/meals/estimate-nutrients` mirrors the single button (photo plus optional description, or description alone). Also `estimate_text()` / `estimate_text_stream()` with `POST /v1/meals/estimate-from-text` and `/stream`, and the photo endpoints. 25 unit tests pass with a fake Claude client.
- Not built yet: daily macro targets, history beyond today, and macros in doctor reports.

Medications (prototype, 2026-12-02):
- Profile list in three groups: insulin, other diabetes medications, other medications. Each entry has name (with suggestions), dose and unit, how often, when, and notes. Insulin adds an insulin type and a "dose changes each time" option for mealtime insulin.
- Log dose (Today quick action and the Today's doses card): tick one or more medications from the list (usual amount prefilled and editable; mealtime insulin needs the amount entered), pick the time (now, 15/30/60 minutes ago, or a set time, not in the future), add a one-off medication or a note. Doses show as markers on the glucose chart and in a Today's doses list where they can be removed.
- Typo and double-dose checks ask "save as entered?" without blocking: an amount far from the usual dose (under half or over 1.5 times), insulin over 100 units, or the same medication logged within 2 hours.
- Record only: the app never suggests, calculates or changes doses, and both screens say so. The AI coach sees the medication list and today's doses as context only. The regulatory consultant should confirm this logging fits the wellness positioning.
- Not in the spec's phases yet (listed as "Not in spec" in the features list). Not built yet: dose reminders, medications and doses in doctor reports, and linking doses to past days. The spec's data model has no Medication or DoseLog entity yet.

Recipe library (built 2026-12-02, folder `data/recipes`, data in `recipes.json` / `recipes.csv`):
- 200 recipes: 60 Indian, 60 Western, 60 Asian, 20 Mediterranean. 140 (70%) are vegetarian or vegan, exactly 70% in every cuisine; 87 are vegan. Eggs count as vegetarian and are flagged.
- Carb limits per serving: 45 g for mains, soups and salads; 40 g for breakfasts; 25 g for snacks and sides. Median 17 g, maximum 44 g, 164 recipes under 30 g.
- Nutrition is calculated from ingredient weights with approximate USDA values, and the diet label comes from the ingredients. Lighter mains carry a serving tip.
- Before launch: dietitian review, and recompute nutrition with the licensed food database. 200 recipes is the MVP target (decided 2026-12-02).

Meal estimator speed and accuracy (Python module `backend/carb_estimator`):
- Default FAST profile: claude-haiku-5-5, effort low, thinking off, 1,024 px images. ACCURATE profile (claude-sonnet-5-5, effort medium) is for background refinement and evals. The first draft used Sonnet at its default high effort, which was the main cause of slow results.
- Photos are shrunk on the device before upload: users pick the full photo, the app resizes it to about 1,024 px JPEG (quality 0.8) and corrects rotation. A 4.4 MB test photo became 247 KB. Code: `client/shrinkImage.web.js` (browser) and `client/shrinkMealPhoto.native.ts` (Expo). The server still resizes large uploads as a fallback.
- Results stream: each food is shown as soon as Claude writes it (`estimate_stream()`, SSE endpoint `/v1/meals/estimate-carbs/stream`).
- Target: first food within 3 seconds and the full result within 10 seconds for 9 out of 10 photos, measured on a phone over mobile data.
- Totals are computed in code, the user edits every number before saving, and estimates are never used for insulin dosing.
- Before launch: measure real latency (`latency_ms`) and carb, protein and fat error on weighed meals for both profiles (photo and typed), check rotation of re-encoded photos on real iPhone and Android devices, license a full food database (a US one, such as USDA FoodData Central plus a commercial branded-foods database), and learn from user corrections.

Build estimate (2026-12-02):
- App code: about 31,000 lines per native app plus about 10,000 lines of tests; two native apps about 80,000 lines in total, one cross-platform (React Native / Expo) app about 50,000. Backend about 20,000 lines plus 8,000 of tests. Recommendation: cross-platform.
- Rough 6-month build cost: US team $750K–1.2M (cross-platform) or $860K–1.4M (two native apps); nearshore or offshore $270K–540K; AI-assisted with one senior engineer and the founder roughly $150K–300K including security, legal and clinical reviews.
- Schedule risks that aren't code: Dexcom production approval, Apple's critical-alert entitlement for urgent lows, app store review, US health-data privacy review (FTC Health Breach Notification Rule, Washington My Health My Data Act), and Libre on real US devices.

Open questions: final name, native or cross-platform, food database vendor, whether type 1 users are in the MVP, pricing tests, how Libre users connect at launch if the health platforms don't carry Libre data, daily macro targets, coach model and effort level, which phase medications and dose logging belong to. Many spec features (food scores, smart swaps, programs, nudges, coach workspace, reports) have no phase yet.
