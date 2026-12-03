"""Chat endpoint for the GlucoLife coach.

    pip install anthropic fastapi uvicorn
    export ANTHROPIC_API_KEY=...
    uvicorn api:app --reload --port 8001

    curl -N -H "Content-Type: application/json" \
      -d '{"messages": [], "message": "Can I have pizza tonight?"}' http://localhost:8001/v1/coach/chat

Server-sent events: `delta` events carry text as Claude writes; one `done`
event carries {text, source, category, flag_for_review}. When source is
"blocked", the app replaces the streamed text with the final text.

In production the user's data snapshot is built here on the server from the
database for the signed-in user. It is never taken from the request body, so a
client can't inject "data". Conversations are stored per user, and replies with
flag_for_review go to a clinical review queue.
"""
import json
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.concurrency import iterate_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from coach import MAX_MESSAGE_CHARS, Coach, Meal, Medication, UserSnapshot

app = FastAPI(title="GlucoLife coach")
_coach: Optional[Coach] = None


def get_coach() -> Coach:
    global _coach
    if _coach is None:
        _coach = Coach()
    return _coach


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: list[Turn] = Field(default_factory=list, description="Earlier turns, oldest first")
    message: str


def load_snapshot(user_id: str) -> UserSnapshot:
    """Replace with database reads for the signed-in user. Sample data for now."""
    return UserSnapshot(
        first_name="Raj", diabetes_type="type 2", glucose_now=193, glucose_trend="rising",
        time_in_range_today=89, avg_30d=131, tir_30d=89, gmi_30d=6.4,
        meals_today=[Meal("7:45 am", "Breakfast", "Oatmeal + banana", 58, 9, 6), Meal("12:15 pm", "Lunch", "Pasta with tomato sauce", 85, 20, 16)],
        medications=[Medication("Metformin", "500 mg", "twice daily"), Medication("Atorvastatin", "20 mg", "at bedtime")],
        doses_today=["7:40 am Metformin 500 mg"], activity_minutes_week=95, sleep_last_night="6 h 40 min",
        goals=["Time in range above 70%", "Walk after lunch"],
    )


@app.post("/v1/coach/chat")
def chat(req: ChatRequest) -> StreamingResponse:
    msg = req.message.strip()
    if not msg:
        raise HTTPException(422, "Message is empty.")
    if len(msg) > MAX_MESSAGE_CHARS:
        raise HTTPException(422, f"Please keep messages under {MAX_MESSAGE_CHARS} characters.")
    snapshot = load_snapshot("current-user")   # production: from the auth token
    history = [t.model_dump() for t in req.messages]

    def events():
        try:
            for kind, payload in get_coach().stream(history, msg, snapshot):
                data = {"text": payload} if kind == "delta" else payload.__dict__
                yield f"event: {kind}\ndata: {json.dumps(data)}\n\n"
        except Exception:  # noqa: BLE001
            yield "event: error\ndata: " + json.dumps({"detail": "The coach is unavailable right now. Please try again."}) + "\n\n"

    return StreamingResponse(iterate_in_threadpool(events()), media_type="text/event-stream")
