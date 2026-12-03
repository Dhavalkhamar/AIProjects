# GlucoLife: a lifestyle-first diabetes companion (product concept)

A self-initiated 0→1 product concept for US adults with type 2 diabetes or prediabetes: a product spec, a working web prototype, iPhone and Android designs, and backend services for the AI meal estimator and coach. Built with Claude.

**Live:** [case study](https://www.dhavalkhamar.com/glucolife/) · [prototype](https://www.dhavalkhamar.com/glucolife/app/)

> GlucoLife is a concept, not a launched product or a medical device, and nothing here is medical advice. All glucose values, people and prices in the prototype are sample data. The app never suggests or calculates medication or insulin doses.

## What's in this folder

| Folder | What it is |
| --- | --- |
| [`docs/`](docs) | [Project overview and decisions](docs/project-overview.md), plus the product spec and features list |
| [`prototype/`](prototype) | The clickable web prototype (single `index.html` plus the recipe and exercise data). Open `index.html` through any static web server. |
| [`case-study/`](case-study) | The case study page published on dhavalkhamar.com |
| [`design-mockups/`](design-mockups) | 16 iPhone (Apple style) and Android (Material 3) screens, as Claude design canvas files (`*.dc.html` plus `canvas.json`) |
| [`backend/carb_estimator/`](backend/carb_estimator) | Python service that estimates carbs, protein and fat from a meal photo or a typed description with Claude, plus on-device photo shrinking for web and Expo. 25 tests. |
| [`backend/coach/`](backend/coach) | Python AI coach with safety rules before and after the model, and a streaming chat endpoint. 31 tests. |
| [`data/recipes/`](data/recipes) | 200 diabetes-friendly recipes (30% Indian, 30% Western, 30% Asian, 10% Mediterranean; 70% vegetarian or vegan) and the scripts that build them |
| [`data/exercises/`](data/exercises) | 100 exercises (40 cardio, 30 strength, 30 mind-body) with diabetes safety tips, and the build script |

## Prototype highlights

- **Today:** live glucose with a 24-hour timeline of meals, doses, fingersticks, workouts and sleep; stats for today, 30 and 90 days (time in range, GMI, variability) against consensus targets; readings older than 15 minutes are labeled stale and suggestions pause.
- **Log meal:** one "Estimate nutrients" button works from a photo or a typed description; every number is editable.
- **Coach:** a Claude chat that knows the person's day and never gives doses (live replies only inside Claude; sample replies elsewhere).
- **Food and Move:** browse the recipe and exercise libraries; logged workouts appear on the timeline.
- **Medications:** a record of medications and a dose log (record only).

## Running the backend tests

```bash
cd backend/carb_estimator && pip install -r requirements.txt && python -m pytest -q
cd ../coach && python -m pytest -q
```

The tests use fake Claude clients, so no API key is needed. To call Claude for real, set `ANTHROPIC_API_KEY` in your environment (never commit it).

## Key decisions

US-only launch with mg/dL; a general-wellness product that never doses; the coach marketplace moved to Phase 2; Dexcom and Libre only; 200 recipes for the MVP. See [docs/project-overview.md](docs/project-overview.md) for the reasoning, open questions and build estimate.
