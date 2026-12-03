# GlucoLife meal estimator

Turns a meal photo, or a typed description such as "2 rotis, a bowl of dal and salad", into carbs, fiber, protein, fat and calories per food, which the user can edit before saving.

```
photo or typed description -> Claude (structured JSON) -> nutrition table -> sanity checks -> MealEstimate
```

## Files

| File | What it does |
| --- | --- |
| `carb_estimator.py` | Core logic: image prep, the Claude call, reconciliation with a nutrition table, totals and warnings |
| `api.py` | FastAPI endpoints. `POST /v1/meals/estimate-nutrients` backs the app's single Estimate nutrients button: send a photo (any typed text goes along as a note) or just a description. Photo: `POST /v1/meals/estimate-carbs` and `/stream`. Typed description: `POST /v1/meals/estimate-from-text` and `/stream` (JSON body `{"description": "..."}`). The stream versions send one food at a time as server-sent events |
| `client/shrinkImage.web.js` | Browser: shrinks the user's full-size photo to a ~1,024 px JPEG on the device before upload |
| `client/shrinkMealPhoto.native.ts` | React Native (Expo): the same shrink step, plus an upload helper |
| `test_carb_estimator.py` | 25 unit tests with a fake Claude client; no API key needed |

## Run it

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
python carb_estimator.py meal.jpg "half portion of rice"   # one photo: streams items, prints JSON and latency
python carb_estimator.py meal.jpg --accurate                # same with the slower, more careful profile
python carb_estimator.py --text "2 rotis, a bowl of dal and cucumber salad"   # from a description
uvicorn api:app --reload                                    # or run the API
pytest -q                                                   # tests
```

## Design choices

- **What comes back:** for each food, grams, carbs (with a low-high range), fiber, net carbs, protein, fat and calories (4 kcal/g carbs and protein, 9 kcal/g fat, minus 2 kcal/g fiber); plus totals for the meal.
- **Typed descriptions** use the amounts given ("2 rotis", "1 cup rice") and assume a typical adult portion when none is given, with lower confidence.
- **The model judges portions; the table supplies nutrient density.** Claude estimates grams from scale cues (plate, fork, hand). When a plain food matches the nutrition table, carbs, fiber, protein and fat = grams x the table's values per 100 g. Breaded, glazed or sauced foods and mixed dishes (curry, stew, stir-fry, sandwich, anything "with" something) keep Claude's whole-item estimate, because the table can't see the sauce, oil or coating.
- **Ranges, not false precision.** Every item and the meal total come with a low-high range from the portion uncertainty.
- **Totals are computed in code**, never taken from the model.
- **One clarifying question** (for example "regular or diet soda?") when it would change the answer most.
- **Images are shrunk and re-encoded as JPEG** (1,024 px long edge on the fast profile), which keeps uploads and visual tokens down.

## Speed

Two profiles in `carb_estimator.py`:

| Profile | Model | Effort | Up-front thinking | Image long edge | Use |
| --- | --- | --- | --- | --- | --- |
| `FAST` (default) | `claude-haiku-5-5` | `low` | off | 1,024 px | What the user waits for |
| `ACCURATE` | `claude-sonnet-5-5` | `medium` | adaptive | 1,568 px | Background refinement and evals |

What makes it fast:

1. **Haiku 5.5, low effort, thinking off.** The earlier draft used Sonnet 5.5, which defaults to `high` effort and thinks before answering; that was the main source of delay.
2. **Streaming.** `estimate_stream()` yields each food as soon as Claude finishes writing it, so the first row can appear while the rest is still being generated.
3. **Smaller images** mean fewer visual tokens to process.
4. **Shrink on the device before upload.** Users pick the full photo; the app resizes it to about 1,024 px and re-encodes it as JPEG (quality 0.8) before sending. In testing, a 4.4 MB, 4000×3000 photo became 247 KB, upright. The server still resizes anything that arrives large, so older app versions keep working.
5. **Start on photo pick** (in the app): begin the request the moment the user chooses a photo, and upload it while they type an optional note.

Measure before tuning: every result carries `latency_ms`. Run a set of real meal photos through both profiles and compare time to first item, total time and carb error. If FAST is accurate enough, ship it alone; if not, show FAST immediately and quietly replace it with an ACCURATE result when that arrives.

## Before production

- Replace `StarterNutritionTable` (about 30 approximate USDA values) with a licensed food database, including restaurant and branded items.
- Validate accuracy on a labelled photo set (weighed meals) and track error in grams by food type. Target, for example, a median error under 10 g carbs per meal before launch.
- Learn from corrections: when users edit an estimate, store the edit and use it to improve prompts and personal defaults.
- Treat photos as health data: authenticate every request, rate-limit, don't log images, and sign a BAA with each provider in the data path if you operate under HIPAA.
- The estimate is for logging and coaching only. The app should never turn it into an insulin dose; insulin users should confirm carbs themselves.
