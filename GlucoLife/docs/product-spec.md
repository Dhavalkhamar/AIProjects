# GlucoLife — Diabetes Lifestyle App: Product Spec

Nov 30, 2026 · Dhaval Khamar

> Original spec. Later scope decisions (US-only launch, mg/dL only, marketplace moved to Phase 2, 200 recipes) are recorded in [project-overview.md](project-overview.md).

## Summary and vision

GlucoLife (working name) is a lifestyle-first diabetes companion: it turns live glucose data into the next good choice about food, movement and sleep, and connects people to human coaches when they want more help. Most diabetes apps are logbooks; GlucoLife answers "what should I do next?"

**The problem.** Diabetes asks for dozens of small food, activity and medication decisions every day, yet the data behind them sits in separate apps (CGM, steps, BP cuff, sleep tracker, food log). Advice is generic and arrives at the quarterly clinic visit, not at dinner.

**Why now.** The ADA Standards of Care 2026 recommend CGM from diagnosis for many more people, including type 2 patients not on insulin. Over-the-counter CGMs (Dexcom Stelo, Abbott Lingo) now cost under \$100 a month with no prescription, so the number of people with continuous glucose data is growing fast.

**Goals for year one**

| Goal                    | Metric                                                    | Target at 12 months                     |
|-------------------------|-----------------------------------------------------------|-----------------------------------------|
| Better glucose outcomes | Mean change in time in range (70–180 mg/dL) after 90 days | +10 percentage points                   |
| Daily habit             | Users opening the app 5+ days a week                      | 60% of active users                     |
| Lifestyle engagement    | Meals logged per active user per week                     | 10 or more                              |
| Marketplace traction    | Coaching sessions booked per month                        | 5,000                                   |
| Trust and safety        | Severe-hypo events missed by alerts                       | Zero tolerated; every alert path tested |

## Target users and personas

The launch segment is adults with type 2 diabetes or prediabetes who want to change habits. They are the largest group, the main buyers of OTC CGMs, and the ones a lifestyle app helps most. Type 1 users and caregivers are served from day one for tracking and alerts, with deeper features later.

| Persona                               | Who they are                                                          | What they need from GlucoLife                                            | Priority             |
|---------------------------------------|-----------------------------------------------------------------------|--------------------------------------------------------------------------|----------------------|
| **Raj, 52, newly diagnosed T2D**      | On metformin, just started a Stelo, busy job, eats out often          | Plain-language "why did I spike?", easy swaps, a realistic walking plan  | Launch               |
| **Maria, 44, prediabetes**            | A1C 6.1%, wants to avoid medication, motivated but overwhelmed        | Meal ideas, accountability, a coach to check in weekly                   | Launch               |
| **Sam, 27, T1D on a pump**            | Tech-savvy, already uses Dexcom G7 and an AID system                  | Exercise-day planning, carb estimates, glucose-aware recipes, no nagging | Phase 2              |
| **Linda, 68, T2D with hypertension**  | On insulin and BP meds, has a Bluetooth cuff, daughter helps remotely | Large text, BP and glucose together, caregiver sharing, hypo alerts      | Phase 2              |
| **Coach Priya, registered dietitian** | Runs a small virtual practice, wants more clients                     | A booking page, client data (with consent), payments handled             | Launch (supply side) |

## Experience principles and core loop

Every screen answers one question: what is my glucose doing, and what is one good thing I can do about it right now?

1.  **One next step, not a dashboard.** The home screen leads with the current reading, its trend arrow and a single suggested action. Charts are one tap away, never the first thing.

2.  **Coach, don't scold.** Spikes are framed as information ("that pasta hit harder than rice did"), never as failure. No red numbers without a suggested fix.

3.  **Zero-effort data.** Pull from devices automatically; make manual entry a 3-second action (photo a meal, tap a fingerstick value, speak a note).

4.  **Personal over generic.** Recommendations learn from the user's own glucose responses to foods and activities, not only population averages.

5.  **Safety is never gamified.** Lows and urgent highs always interrupt, in plain language, with the standard treatment steps and a path to a human.

6.  **Humans when it matters.** The AI coach handles daily nudges; the marketplace connects users to dietitians, diabetes educators and trainers for anything deeper.

The core loop runs several times a day: **sense** (CGM, wearables, logs) → **understand** (patterns such as post-meal spikes or overnight lows) → **suggest** (a swap, a 10-minute walk, an earlier bedtime) → **act** (user follows or skips) → **learn** (the app measures the glucose effect and updates its next suggestion).

## Feature specs: the six pillars

Each pillar below lists what ships in the MVP and what follows. Glucose is shown in mg/dL by default, with mmol/L as a setting.

### 1. Glucose tracking and trends

- **Live reading card:** current value, trend arrow (rising fast to falling fast), minutes since last reading, and a 3-hour sparkline.

- **Sources:** CGM sync (see Integrations), fingerstick entry by tap or by photo of the meter, and Bluetooth meters later.

- **Daily view:** 24-hour curve with meals, workouts, sleep and medications pinned on the timeline, so cause and effect are visible.

- **Standard CGM metrics:** time in range (70–180 mg/dL), time below 70 and below 54, time above 180 and 250, average glucose, GMI and variability (CV), following the ADA targets (TIR above 70%, below-70 under 4%, below-54 under 1%).

- **Pattern insights:** for example "3 of the last 5 dinners pushed you above 200" or "you've had 2 lows between 2 and 4 am this week."

- **Alerts:** urgent low (under 54), low (under 70), predicted low in 20 minutes, and prolonged high; thresholds editable within safe bounds. Every low alert shows the 15-15 rule (15 g fast carbs, recheck in 15 minutes).

- **Reports:** a 14- or 90-day PDF (AGP-style) to share with a doctor.

### 2. Health device integrations

- **Steps, heart rate, workouts, sleep, weight, BP** via Apple Health on iOS and Health Connect on Android, plus direct links to Fitbit, Garmin, Oura, Withings and Omron where useful.

- **Unified timeline:** every data point lands on the same day view as glucose.

- **Correlations:** "on nights you slept under 6 hours, your fasting glucose averaged 18 mg/dL higher" (computed per user, shown only when there's enough data).

- **BP module:** log or sync readings, morning/evening averages, and flags when readings repeatedly exceed the user's target.

- **Device health:** a single "Connections" screen showing each source, last sync time and any broken link.

### 3. Dietary recommendations and recipes

- **Meal logging:** photo recognition with carb, fiber, protein and fat estimates the user can correct; barcode scan; saved favorites; restaurant search.

- **Glucose-aware suggestions:** what to eat next depends on the current reading and trend. For example, at 190 and rising before dinner, suggest a lower-carb plate and a post-meal walk.

- **Personal food scores:** after a user eats a food 2–3 times with CGM data, show their own typical rise for it ("oatmeal: +62 mg/dL for you").

- **Recipe library:** filterable by carbs per serving, cuisine (including South Asian, Latin American and East Asian), prep time, budget and diet (vegetarian, halal and so on), each with nutrition per serving.

- **Smart swaps:** "white rice → cauliflower-rice mix", "juice → whole fruit plus nuts", ranked by the user's own data when available.

- **Weekly meal plan and grocery list** (Phase 2), exportable to Instacart-style services.

### 4. AI nutrition coach

- **Chat coach** that knows the user's goals, recent glucose and meals, and answers questions such as "can I have pizza tonight?" with a practical plan rather than a yes or no.

- **Proactive nudges,** capped at 3 a day: a post-meal walk reminder after a spike, a hydration prompt, a weekly win summary.

- **Weekly review:** what improved, one habit to focus on next week, and a suggested goal.

- **Programs:** 4- to 12-week guided tracks (for example "Better breakfasts", "Fasting glucose reset", "Eating out").

- **Hard guardrails:** the coach never gives insulin or medication doses, never diagnoses, and escalates to the user's clinician or emergency services when red-flag symptoms appear (see Safety).

### 5. Exercise and activities

- **Activity library** of 100+ routines tagged by intensity, duration, equipment and joint-friendliness: post-meal walks, chair exercises, resistance bands, yoga, cycling, swimming.

- **Glucose-timed suggestions:** a 10–15 minute walk within an hour of a meal when a spike is building; caution before exercise if glucose is under 100 and falling.

- **Weekly targets** based on ADA activity guidance: about 150 minutes of moderate activity, 2–3 strength sessions, and breaking up long sitting.

- **Exercise effect view:** shows how each workout changed glucose during and after, which builds motivation.

- **Safety checks** for insulin users: pre-workout glucose check and carb reminder; post-workout overnight-low watch.

### 6. Coach marketplace

- **Coach types:** registered dietitians, certified diabetes care and education specialists (CDCES), personal trainers, yoga instructors, health coaches and gyms.

- **Formats:** online video sessions, chat-based programs, and in-person sessions searchable by location.

- **Profiles:** credentials (verified), specialties, languages, price, ratings, availability calendar.

- **Booking and payments** in-app, with packages and subscriptions.

- **Consent-based data sharing:** the user chooses exactly which data a coach can see (for example glucose and meals, not BP) and for how long.

- **Coach workspace:** client list, shared dashboards, notes, messaging and plan assignment.

- **Quality controls:** credential checks, reviews from verified clients only, and a clear rule that coaches cannot change medications.

## Integrations and data sources

Dexcom is the only major CGM with an open developer program; everything else arrives through Apple Health, Health Connect or a partnership. The fastest MVP path is Dexcom API plus the two phone health platforms, which together cover most CGMs, wearables, cuffs and scales.

| Source                                                                                               | Data                                                               | How to connect                                                                                                    | Access notes                                                                                            | Phase                            |
|------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------|----------------------------------|
| [Dexcom API](https://developer.dexcom.com/docs) (G6, G7, Stelo)                                      | Glucose values, events, alerts, devices                            | REST + OAuth 2.0, user authorizes                                                                                 | Apply to become a Digital Health Partner; sandbox available. Real-time Partner Web APIs are invite-only | MVP                              |
| Abbott FreeStyle Libre / Lingo                                                                       | Glucose                                                            | Via Apple Health or Health Connect today; direct cloud-to-cloud needs a partnership (as Tidepool and Glooko have) | Pursue partnership in parallel                                                                          | MVP (indirect), Phase 2 (direct) |
| Apple HealthKit (iOS)                                                                                | Glucose, steps, workouts, heart rate, sleep, BP, weight, nutrition | On-device permissions per data type                                                                               | Data lives on the phone; sync to backend with user consent                                              | MVP                              |
| [Android Health Connect](https://developer.android.com/health-and-fitness/health-connect/data-types) | Blood glucose, BP, sleep, steps, exercise, nutrition               | On-device permissions per record type                                                                             | Replaces the older Google Fit APIs                                                                      | MVP                              |
| Fitbit, Garmin, Oura, Withings                                                                       | Steps, sleep, HRV, workouts, weight, BP                            | Each vendor's cloud API                                                                                           | Use where the platform sync is incomplete                                                               | Phase 2                          |
| Omron and other BP cuffs                                                                             | BP, pulse                                                          | Via health platforms, or vendor API                                                                               |                                                                                                         | MVP (indirect)                   |
| Bluetooth glucose meters                                                                             | Fingerstick values                                                 | Bluetooth Glucose Profile                                                                                         | Manual entry covers MVP                                                                                 | Phase 3                          |
| Connected insulin pens, pumps                                                                        | Insulin doses                                                      | Partnerships (Novo, Lilly, Tandem, Insulet)                                                                       | Display only; never used to recommend doses                                                             | Phase 3                          |
| Nutrition database                                                                                   | Food nutrients, barcodes                                           | Licensed food database (e.g. USDA FoodData Central plus a commercial barcode set)                                 |                                                                                                         | MVP                              |

Integration rules: store raw readings with source and timestamp, de-duplicate when the same CGM arrives through two paths, and label any reading that is more than 15 minutes old as stale on the home screen.

## Architecture and data model

Every reading, from any source, passes through one normalization layer before the insights engine, AI coach or a coach ever sees it. This keeps units, time zones and duplicates consistent and makes consent checks enforceable in one place.

<img src="./media/image1.png" style="width:6in;height:4.03571in" alt="system architecture · 5 layers" />

system architecture · 5 layers

The AI coach is highlighted because it carries the most risk: its safety rules run before any model output reaches the user.

**Suggested stack:** React Native or Flutter mobile app; a HIPAA-eligible cloud (AWS, GCP or Azure) with signed BAAs; PostgreSQL plus a time-series store (TimescaleDB) for readings; an event queue for ingestion; a hosted LLM with a retrieval layer over the curated content; Stripe Connect for marketplace payouts.

### Core data entities

| Entity         | Key fields                                                                        |
|----------------|-----------------------------------------------------------------------------------|
| User           | profile, diabetes type, medications (for context only), targets, units, time zone |
| GlucoseReading | value (mg/dL), timestamp, source, device, trend arrow, is_manual                  |
| Meal           | time, photo, items, carbs, fiber, protein, fat, calories, glucose rise at 2 h     |
| Activity       | type, start, duration, intensity, steps, glucose change during and after          |
| Sleep          | start, end, stages, score                                                         |
| BloodPressure  | systolic, diastolic, pulse, timestamp, source                                     |
| Recommendation | type (food, activity, sleep), trigger, text, shown, followed, measured effect     |
| Coach          | credentials, verification status, specialties, formats, location, pricing         |
| Booking        | user, coach, time, format, price, status, payout                                  |
| Consent        | user, grantee (coach or app), data types, start, expiry, revoked                  |

## Safety, privacy and regulatory

Position the MVP as a general-wellness and lifestyle product that displays data and gives food and activity suggestions, and never recommends medication or insulin doses. That keeps most features outside FDA device regulation; anything that predicts lows or advises treatment needs a regulatory review first.

**FDA.** In January 2026 FDA revised its [Clinical Decision Support Software](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software) and General Wellness guidances. Context of use still decides whether software is a device, and the CDS exemption is written for tools aimed at healthcare professionals, not patients. Practical lines for GlucoLife:

- **Likely low-risk:** showing CGM data already cleared on the source device, logging, recipes, general activity and nutrition coaching, trend summaries.

- **Needs regulatory review:** predictive low alerts, "you should eat 15 g carbs now" style treatment prompts tied to a reading, anything affecting insulin.

- **Out of scope:** insulin dose calculators and medication changes.

- Engage an FDA regulatory consultant before the beta and document the intended use statement.

**Privacy.** CGM data is sensitive health data. If GlucoLife works with providers or health plans it becomes a HIPAA business associate and needs BAAs with every cloud vendor in the data path. As a direct-to-consumer app it is still subject to the FTC Health Breach Notification Rule and state laws such as Washington's My Health My Data Act and CCPA.

- Encrypt in transit and at rest; field-level encryption for health records.

- Granular, revocable consent for every source and every coach.

- No sale of health data; no ad-tech SDKs in the app.

- Data export and account deletion in two taps.

**AI coach guardrails**

- Grounded in a curated, clinician-reviewed knowledge base (ADA nutrition and activity guidance).

- A rules layer runs before the model: urgent lows, symptoms of DKA or chest pain trigger fixed safety messaging and a call-for-help path, not a chat reply.

- Refuses medication dosing and diagnosis; suggests contacting the care team.

- Clinical advisory board (endocrinologist, CDCES, dietitian) reviews prompts, content and incidents monthly.

**Marketplace safety:** verify licenses (RD, CDCES, certified trainers) at onboarding and yearly; background checks for in-person coaches; clear scope-of-practice rules per coach type.

## Business model and marketplace economics

Revenue comes from three streams: a consumer subscription, a take rate on coach bookings, and later B2B contracts with employers and health plans. Prices below are starting hypotheses to test, not researched benchmarks.

| Stream                | How it works                                                                       | Starting hypothesis                                   |
|-----------------------|------------------------------------------------------------------------------------|-------------------------------------------------------|
| Free tier             | Glucose tracking, device sync, basic logging, 3 recipes a week                     | Drives acquisition and coach-side demand              |
| GlucoLife Plus        | Personal food scores, full recipe library, meal plans, AI coach, programs, reports | \$9.99/month or \$79/year                             |
| Marketplace take rate | Commission on every booked session or package                                      | 15–20% of booking value; coaches set their own prices |
| Coach Pro tools       | Advanced client dashboards, group programs, branded plans                          | \$29/month per coach                                  |
| CGM bundles (Phase 2) | Sell Stelo or Lingo sensors with Plus included, through a partnership              | Revenue share with the sensor maker                   |
| B2B (Phase 3)         | Employer wellness and health-plan programs, priced per enrolled member             | Requires outcome data from year one                   |

**Marketplace cold start.** Recruit 50–100 dietitians and CDCES coaches before launch with zero commission for 6 months, a free booking page they can share with their existing clients, and featured placement. Demand comes from in-app prompts at high-intent moments, such as after a hard week of spikes or at the end of a program.

## MVP scope, roadmap and risks

The MVP proves one thing in 6 months: that glucose-aware food and activity suggestions raise time in range for people with type 2 diabetes and prediabetes. Everything else waits until that is shown.

<img src="./media/image2.png" style="width:6in;height:3.4375in" alt="roadmap · 3 phases, 2 gates" />

roadmap · 3 phases, 2 gates

Phase 2 and 3 start only after each gate's criteria are met; the gates guard against scaling a product that does not move outcomes.

**In the MVP:** iOS and Android apps; Dexcom API plus Apple Health and Health Connect sync; fingerstick entry; daily timeline; CGM metrics and alerts; meal photo logging and barcode scan; 300 recipes; activity library; AI coach with guardrails; online booking with dietitians and CDCES; Plus subscription.

**Not in the MVP:** in-person coaches and gyms, meal plans, direct Libre integration, caregiver mode, clinician portal, insulin data, predictive lows.

**Suggested team for the MVP:** 2 iOS/Android engineers (React Native or Flutter), 2 backend, 1 data/ML, 1 designer, 1 PM, a part-time CDCES or dietitian, and a regulatory consultant.

### Risks

| Risk                                                    | Impact                             | Mitigation                                                                                  |
|---------------------------------------------------------|------------------------------------|---------------------------------------------------------------------------------------------|
| Dexcom partner access delayed or Libre partnership slow | Fewer users can sync automatically | Launch on Apple Health and Health Connect first; apply to Dexcom program in month 1         |
| AI coach gives unsafe advice                            | Patient harm, regulatory action    | Rules layer before the model, clinician-reviewed content, red-team testing, incident review |
| Feature drifts into FDA device territory                | Delay, clearance needed            | Written intended-use statement; regulatory sign-off on every new insight type               |
| Marketplace has too few coaches or too few bookings     | Empty shelves, churn on both sides | Pre-recruit coaches, zero commission at launch, start with online-only                      |
| Users stop logging meals                                | Weak recommendations               | Photo logging, favorites, and insights that work from CGM data alone                        |
| Data breach                                             | Loss of trust, fines               | Encryption, least-privilege access, SOC 2 Type II within 18 months                          |

### Open questions

- [ ] Launch in the US only, or also India or another market first?

- [ ] Final product name and brand.

- [ ] Build native apps or cross-platform (React Native/Flutter)?

- [ ] Which food database and photo-recognition vendor to license?

- [ ] Should the MVP include type 1 users, given their higher safety needs?

- [ ] Pricing test plan for Plus and coach commission.

## Sources

- [ADA Standards of Care 2026, Section 6: Glycemic Goals](https://pmc.ncbi.nlm.nih.gov/articles/PMC12690178) and [glycemic target summary](https://www.ncbi.nlm.nih.gov/books/NBK425702/table/type2-diab-mgmt-pharm.T.glycemic_target/)

- [AAFP: CGM in the ADA 2026 Standards of Care](https://www.aafp.org/sponsored-resources/dexcom-cgm-ada-2026-standards-of-care)

- [Dexcom Developer Program docs](https://developer.dexcom.com/docs) and [Dexcom Partner Web APIs](https://www.dexcom.com/webapi)

- [Tidepool: Abbott FreeStyle Libre integration](https://www.tidepool.org/blog/abbott-freestyle-libre-integration-launched)

- [Android Health Connect data types](https://developer.android.com/health-and-fitness/health-connect/data-types)

- [FDA Clinical Decision Support Software guidance, January 2026](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software) and [DLA Piper summary of the 2026 CDS and wellness updates](https://www.dlapiper.com/en-br/insights/publications/2026/01/fda-updates-its-clinical-decision-support-and-general-wellness-guidances-key-points)

- [MobiHealthNews: Dexcom Stelo OTC pricing](https://www.mobihealthnews.com/news/qa-dexcom-forming-partnerships-and-its-cgm-technology)

- [TechRepublic: OTC CGM privacy and HIPAA scope](https://www.techrepublic.com/fr/article/news-otc-glucose-monitors-wearable-tech/)
