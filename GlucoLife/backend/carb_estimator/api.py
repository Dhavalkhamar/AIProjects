"""HTTP endpoints for the mobile app: carbs, protein and fat for a meal, from
a photo or from a typed description.

Run locally:
    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=...
    uvicorn api:app --reload

Then:
    # one endpoint for the app's "Estimate nutrients" button: a photo (the text becomes a note), or text alone
    curl -F "description=2 rotis and dal" http://localhost:8000/v1/meals/estimate-nutrients
    curl -F "image=@meal.jpg" -F "description=half the rice" http://localhost:8000/v1/meals/estimate-nutrients
    # photo
    curl -F "image=@meal.jpg" -F "note=half portion of rice" http://localhost:8000/v1/meals/estimate-carbs
    curl -N -F "image=@meal.jpg" http://localhost:8000/v1/meals/estimate-carbs/stream     # foods arrive one by one
    # typed description
    curl -H "Content-Type: application/json" -d '{"description": "2 rotis, a bowl of dal and cucumber salad"}' \
         http://localhost:8000/v1/meals/estimate-from-text
    curl -N -H "Content-Type: application/json" -d '{"description": "chicken burrito bowl"}' \
         http://localhost:8000/v1/meals/estimate-from-text/stream
"""

import json
from typing import Iterator, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import iterate_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from carb_estimator import (
    MAX_UPLOAD_BYTES, CarbEstimator, InputError, MealEstimate, clean_description, prepare_image,
)

app = FastAPI(title="GlucoLife meal estimator")
_estimator: Optional[CarbEstimator] = None

# In production: require an authenticated user, rate-limit per user, and
# don't log photos or descriptions. Meals are health data.


def get_estimator() -> CarbEstimator:
    global _estimator
    if _estimator is None:
        _estimator = CarbEstimator()
    return _estimator


class TextMeal(BaseModel):
    description: str


def _sse(events: Iterator) -> StreamingResponse:
    def gen():
        try:
            for kind, payload in events:
                yield f"event: {kind}\ndata: {payload.model_dump_json()}\n\n"
        except Exception:  # noqa: BLE001
            yield "event: error\ndata: " + json.dumps({"detail": "Estimate failed. Please try again."}) + "\n\n"
    return StreamingResponse(iterate_in_threadpool(gen()), media_type="text/event-stream")


# ---------------- one button: photo if there is one, otherwise the description ----------------

@app.post("/v1/meals/estimate-nutrients", response_model=MealEstimate)
async def estimate_nutrients(image: Optional[UploadFile] = File(None), description: Optional[str] = Form(None)) -> MealEstimate:
    """Carbs, protein and fat for the app's single Estimate nutrients button.
    With a photo, any typed text is passed as a note; without one, the typed
    description alone is estimated (a Claude call either way)."""
    try:
        if image is not None and image.filename:
            data = await image.read(MAX_UPLOAD_BYTES + 1)
            return get_estimator().estimate(data, image.content_type or "", description)
        if description and description.strip():
            return get_estimator().estimate_text(description)
        raise InputError("Add a photo or describe what you ate.")
    except InputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# ---------------- photo ----------------

@app.post("/v1/meals/estimate-carbs", response_model=MealEstimate)
async def estimate_from_photo(image: UploadFile = File(...), note: Optional[str] = Form(None)) -> MealEstimate:
    data = await image.read(MAX_UPLOAD_BYTES + 1)
    try:
        return get_estimator().estimate(data, image.content_type or "", note)
    except InputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/v1/meals/estimate-carbs/stream")
async def estimate_from_photo_stream(image: UploadFile = File(...), note: Optional[str] = Form(None)) -> StreamingResponse:
    """Server-sent events: one `item` event per food as soon as Claude writes
    it, then a `done` event with totals."""
    data = await image.read(MAX_UPLOAD_BYTES + 1)
    ctype = image.content_type or ""
    try:  # validate before opening the stream so bad uploads get a clean 422
        prepare_image(data, ctype)
        events = get_estimator().estimate_stream(data, ctype, note)
    except InputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _sse(events)


# ---------------- typed description ----------------

@app.post("/v1/meals/estimate-from-text", response_model=MealEstimate)
def estimate_from_text(body: TextMeal) -> MealEstimate:
    try:
        return get_estimator().estimate_text(body.description)
    except InputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/v1/meals/estimate-from-text/stream")
def estimate_from_text_stream(body: TextMeal) -> StreamingResponse:
    try:
        clean_description(body.description)
        events = get_estimator().estimate_text_stream(body.description)
    except InputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _sse(events)


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True}
