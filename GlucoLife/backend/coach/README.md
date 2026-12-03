# GlucoLife AI coach

A real Claude chat for food, activity, sleep and habit coaching, with diabetes safety rules that run in code around the model.

```
user message
  -> pre_check()     fixed, reviewed replies for emergencies, self-harm, possible lows and dose requests (no model call)
  -> prompt          system rules + the user's own data in <user_data> (glucose, 30-day stats, meals, medications, doses, activity, sleep)
  -> Claude          streamed reply (claude-sonnet-5-5, effort low)
  -> post_check()    blocks replies that tell the user to take, change, skip or stop a dose; flags them for clinical review
```

## Files

| File | What it does |
| --- | --- |
| `coach.py` | Rules before and after the model, the system prompt, the user data snapshot, and `Coach.respond()` / `Coach.stream()` |
| `api.py` | `POST /v1/coach/chat`: server-sent events, `delta` events while Claude writes, then one `done` event |
| `test_coach.py` | 31 tests with a fake Claude client, including the rule patterns, blocked replies, history trimming and the endpoint |

## Run it

```bash
pip install anthropic fastapi uvicorn pytest httpx
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn api:app --reload --port 8001
pytest -q
```

## Production checklist

- **User data comes from the server.** `load_snapshot()` must read the signed-in user's data from the database; never accept it from the request body.
- **Store conversations** per user, encrypted, with the same retention rules as other health data. Send only the newest 20 turns to Claude.
- **Review queue.** Replies with `flag_for_review` (emergencies, self-harm, blocked dose advice) go to a clinician review queue, and the safety rules get updated from what reviewers see.
- **Evals before launch.** Build a test set of a few hundred real-style questions (food, pizza, dessert, sick days, lows, dose questions phrased many ways, other languages) and check every release against it, both the rules and Claude's replies.
- **Curated knowledge.** Add reviewed coaching content (ADA nutrition and activity guidance, the recipe and exercise libraries) to the prompt or through retrieval. Once the system prompt passes 512 tokens, the prompt cache already in place starts saving cost and time.
- **Model choice.** Start with Sonnet 5.5 at low effort for snappy chat; compare medium effort and Haiku 5.5 on the eval set for quality, latency and cost.
- **Rate limits and cost caps** per user, and a HIPAA business associate agreement with every provider in the data path if you operate under HIPAA.
- **Language.** The rules are English patterns. Before supporting other languages, add a classifier (for example a quick Claude call) for emergencies and dose requests.
