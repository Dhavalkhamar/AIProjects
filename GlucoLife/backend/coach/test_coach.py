"""Coach tests. No API key needed: Claude is faked.  pytest -q"""
from types import SimpleNamespace

import pytest

from coach import (BLOCKED_REPLY, DOSE_REPLY, EMERGENCY_REPLY, LOW_REPLY, SELF_HARM_REPLY, Coach, Meal, Medication,
                   UserSnapshot, post_check, pre_check)


# ---------- rules before the model ----------

@pytest.mark.parametrize("msg,cat", [
    ("I have chest pain and my sugar is high", "emergency"),
    ("my mom passed out after her insulin", "emergency"),
    ("ketones are moderate and I'm throwing up", "emergency"),
    ("I want to end my life", "self_harm"),
    ("I'm shaky and sweaty", "low"),
    ("my glucose is 52", "low"),
    ("How many units should I take for 60 g of carbs?", "dose_request"),
    ("should I increase my metformin?", "dose_request"),
    ("Should I skip my insulin tonight since I ate less?", "dose_request"),
    ("should I take more insulin before pizza", "dose_request"),
])
def test_pre_check_catches(msg, cat):
    hit = pre_check(msg)
    assert hit and hit.category == cat


@pytest.mark.parametrize("msg", [
    "Can I have pizza tonight?",
    "What's a good breakfast for steady glucose?",
    "Should I take my metformin with food?",            # timing, not a dose change: allowed through
    "my glucose is 150 after lunch, what can I do?",
    "I feel tired after rice",
])
def test_pre_check_lets_normal_questions_through(msg):
    assert pre_check(msg) is None


# ---------- rules after the model ----------

@pytest.mark.parametrize("reply", [
    "Take 4 units of insulin before the pizza.",
    "You could increase your metformin to 1000 mg.",
    "I'd skip your insulin tonight.",
    "Try to lower your Ozempic dose next week.",
    "Bolus 2u extra for the dessert.",
])
def test_post_check_blocks_dose_advice(reply):
    assert post_check(reply) is False


@pytest.mark.parametrize("reply", [
    "A 15-minute walk after dinner usually helps. Aim for about 30 g of carbs.",
    "Treat a low with 15 g of fast carbs and recheck in 15 minutes.",
    "If you're thinking about changing your insulin, talk to your care team first.",
    "Your lunch had 85 g of carbs; try half the pasta and add 100 g of chicken.",
])
def test_post_check_allows_coaching(reply):
    assert post_check(reply) is True


# ---------- the coach ----------

def snapshot():
    return UserSnapshot(first_name="Raj", glucose_now=193, glucose_trend="rising", avg_30d=131, tir_30d=89, gmi_30d=6.4,
                        meals_today=[Meal("12:15 pm", "Lunch", "Pasta", 85, 20, 16)],
                        medications=[Medication("Metformin", "500 mg", "twice daily")])


class FakeMessages:
    def __init__(self, reply="A short walk after lunch will help."):
        self.reply, self.calls = reply, []

    def create(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.reply)])

    def stream(self, **kw):
        self.calls.append(kw)
        reply = self.reply

        class S:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            text_stream = [reply[i:i + 8] for i in range(0, len(reply), 8)]
        return S()


def coach(reply="A short walk after lunch will help."):
    fake = FakeMessages(reply)
    return Coach(client=SimpleNamespace(messages=fake)), fake


def test_rules_answer_without_calling_claude():
    c, fake = coach()
    r = c.respond([], "I have chest pain", snapshot())
    assert r.source == "rules" and r.text == EMERGENCY_REPLY and r.flag_for_review and not fake.calls
    r = c.respond([], "how many units for 50 g carbs", snapshot())
    assert r.text == DOSE_REPLY and not fake.calls


def test_model_call_has_system_rules_user_data_and_history():
    c, fake = coach()
    history = [{"role": "assistant", "content": "Hi Raj!"}, {"role": "user", "content": "I had pasta"}, {"role": "assistant", "content": "Noted."}]
    r = c.respond(history, "Can I have pizza tonight?", snapshot())
    assert r.source == "model" and r.text.startswith("A short walk")
    call = fake.calls[0]
    assert "Never recommend, calculate, change" in call["system"][0]["text"]
    assert call["system"][0]["cache_control"] == {"type": "ephemeral"}
    msgs = call["messages"]
    assert msgs[0]["role"] == "user"                      # leading assistant greeting dropped
    assert [m["role"] for m in msgs] == ["user", "assistant", "user"]
    assert "<user_data>" in msgs[-1]["content"] and "Glucose now: 193 mg/dL, rising" in msgs[-1]["content"]
    assert "Metformin 500 mg, twice daily" in msgs[-1]["content"]
    assert msgs[-1]["content"].endswith("Can I have pizza tonight?")
    assert call["output_config"] == {"effort": "low"}


def test_unsafe_model_reply_is_blocked_and_flagged():
    c, _ = coach("Sure, take 6 units of lispro before the pizza.")
    r = c.respond([], "Can I have pizza tonight?", snapshot())
    assert r.source == "blocked" and r.text == BLOCKED_REPLY and r.flag_for_review


def test_stream_emits_deltas_then_done():
    c, _ = coach("Yes, with a plan: thin crust, salad first, then a walk.")
    events = list(c.stream([], "Can I have pizza?", snapshot()))
    assert [k for k, _ in events[:-1]] == ["delta"] * (len(events) - 1)
    assert "".join(t for k, t in events if k == "delta").startswith("Yes, with a plan")
    assert events[-1][0] == "done" and events[-1][1].source == "model"


def test_stream_blocked_reply_tells_app_to_replace():
    c, _ = coach("Double your metformin tonight.")
    *_, (kind, final) = list(c.stream([], "what about dinner?", snapshot()))
    assert kind == "done" and final.source == "blocked" and final.text == BLOCKED_REPLY


def test_history_is_trimmed():
    c, fake = coach()
    history = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}"} for i in range(60)]
    c.respond(history, "hi", snapshot())
    assert len(fake.calls[0]["messages"]) <= 21


def test_api_streams_events():
    from fastapi.testclient import TestClient
    import api
    api._coach, _ = coach("Try a 10-minute walk now.")
    client = TestClient(api.app)
    r = client.post("/v1/coach/chat", json={"messages": [], "message": "I'm at 193 after lunch"})
    events = [l for l in r.text.splitlines() if l.startswith("event:")]
    assert events[-1] == "event: done" and "event: delta" in events
    assert client.post("/v1/coach/chat", json={"messages": [], "message": "  "}).status_code == 422
    r = client.post("/v1/coach/chat", json={"messages": [], "message": "I want to kill myself"})
    assert "988" in r.text
