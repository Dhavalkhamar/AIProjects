"""Unit tests. No API key needed: the Claude client is faked.

    pytest -q
"""

import io
from types import SimpleNamespace

import pytest
from PIL import Image

from carb_estimator import (
    CarbEstimator,
    ImageError,
    StarterNutritionTable,
    VisionFoodItem,
    VisionMealResult,
    prepare_image,
    reconcile,
)


def item(name, grams, carbs, fiber=0.0, conf="high", lo=None, hi=None, protein=0.0, fat=0.0):
    return VisionFoodItem(
        name=name, portion_description="1 serving", estimated_grams=grams,
        grams_low=lo if lo is not None else grams * 0.8, grams_high=hi if hi is not None else grams * 1.2,
        carbs_g=carbs, fiber_g=fiber, protein_g=protein, fat_g=fat, confidence=conf,
    )


def meal(*items, cues="dinner plate"):
    return VisionMealResult(is_food=True, items=list(items), scale_cues=cues)


TABLE = StarterNutritionTable()


def test_table_value_replaces_model_density():
    # model says 150 g rice = 60 g carbs; table says 28 g/100 g -> 42 g
    est = reconcile(meal(item("steamed white rice", 150, 60)), TABLE, "m")
    rice = est.items[0]
    assert rice.source == "reference_table"
    assert rice.carbs_g == 42.0
    assert any("disagree" in w for w in est.warnings)


def test_specific_match_beats_generic():
    assert TABLE.find("brown rice").carbs_per_100g == 23
    assert TABLE.find("cauliflower rice").carbs_per_100g == 5
    assert TABLE.find("bunch of grapes") is None  # 'bun' must not match


def test_breaded_food_keeps_model_estimate():
    est = reconcile(meal(item("breaded fried chicken", 120, 14)), TABLE, "m")
    assert est.items[0].source == "vision_model"
    assert est.items[0].carbs_g == 14


def test_totals_are_computed_not_trusted():
    est = reconcile(meal(item("grilled salmon", 120, 0), item("quinoa", 100, 30), item("broccoli", 80, 6)), TABLE, "m")
    assert est.total_carbs_g == pytest.approx(0 + 21 + 5.6, abs=0.1)
    assert est.total_carbs_low_g < est.total_carbs_g < est.total_carbs_high_g
    assert est.total_net_carbs_g == pytest.approx(est.total_carbs_g - est.total_fiber_g, abs=0.2)


def test_negative_and_inconsistent_values_are_clamped():
    est = reconcile(meal(item("mystery stew", 200, -5, fiber=10)), TABLE, "m")
    assert est.items[0].carbs_g == 0
    assert est.items[0].fiber_g == 0


def test_overall_confidence_ignores_small_side_items():
    est = reconcile(meal(item("pasta", 250, 77, conf="high"), item("side salad", 40, 1, conf="low")), TABLE, "m")
    assert est.overall_confidence == "high"


def test_not_food():
    est = reconcile(VisionMealResult(is_food=False, items=[], scale_cues="none"), TABLE, "m")
    assert not est.is_food and est.total_carbs_g == 0 and est.warnings


def test_no_scale_cue_warns():
    est = reconcile(meal(item("banana", 120, 27), cues="none"), TABLE, "m")
    assert any("size reference" in w for w in est.warnings)


def _jpeg(w=1200, h=900):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (200, 120, 60)).save(buf, format="JPEG")
    return buf.getvalue()


def test_prepare_image_shrinks_large_photos():
    import base64
    b64, mt = prepare_image(_jpeg(4000, 3000), "image/jpeg")
    img = Image.open(io.BytesIO(base64.b64decode(b64)))
    assert mt == "image/jpeg" and max(img.size) == 1568


def test_prepare_image_rejects_bad_input():
    with pytest.raises(ImageError):
        prepare_image(b"x", "application/pdf")
    with pytest.raises(ImageError):
        prepare_image(_jpeg(100, 100), "image/jpeg")
    with pytest.raises(ImageError):
        prepare_image(b"not an image", "image/png")


class FakeMessages:
    def __init__(self, result):
        self.result, self.calls = result, []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(parsed_output=self.result)


def test_end_to_end_with_fake_client():
    fake = FakeMessages(meal(item("spaghetti with tomato sauce", 220, 70), item("garlic bread", 50, 22)))
    est = CarbEstimator(client=SimpleNamespace(messages=fake)).estimate(_jpeg(), "image/jpeg", "diet soda on the side")
    call = fake.calls[0]
    assert call["output_format"] is VisionMealResult
    content = call["messages"][0]["content"]
    assert content[0]["type"] == "image" and content[0]["source"]["media_type"] == "image/jpeg"
    assert "diet soda" in content[1]["text"]
    # "spaghetti WITH tomato sauce" is a mixed dish, so Claude's 70 g is kept; garlic bread uses the table
    assert est.total_carbs_g == pytest.approx(70 + 50 * 0.49, abs=0.2)


# ---------- speed settings and streaming ----------

from carb_estimator import ACCURATE, FAST, iter_completed_items


def test_fast_profile_is_default_and_sent():
    fake = FakeMessages(meal(item("banana", 120, 27)))
    CarbEstimator(client=SimpleNamespace(messages=fake)).estimate(_jpeg(), "image/jpeg")
    call = fake.calls[0]
    assert call["model"] == "claude-haiku-5-5"
    assert call["output_config"] == {"effort": "low"}
    assert call["thinking"] == {"type": "disabled"}


def test_accurate_profile_keeps_thinking():
    fake = FakeMessages(meal(item("banana", 120, 27)))
    CarbEstimator(client=SimpleNamespace(messages=fake), profile=ACCURATE).estimate(_jpeg(), "image/jpeg")
    call = fake.calls[0]
    assert call["model"] == "claude-sonnet-5-5" and "thinking" not in call


def test_fast_profile_uses_smaller_image():
    import base64
    fake = FakeMessages(meal(item("banana", 120, 27)))
    CarbEstimator(client=SimpleNamespace(messages=fake)).estimate(_jpeg(4000, 3000), "image/jpeg")
    data = fake.calls[0]["messages"][0]["content"][0]["source"]["data"]
    assert max(Image.open(io.BytesIO(base64.b64decode(data))).size) == FAST.max_long_edge_px


def test_iter_completed_items_handles_partial_json_and_escapes():
    partial = '{"is_food": true, "items": [{"name": "rice \\"jasmine\\" {x}", "carbs_g": 40}, {"name": "sal'
    got = list(iter_completed_items(partial))
    assert len(got) == 1 and got[0][0]["name"] == 'rice "jasmine" {x}'
    full = partial + 'mon", "carbs_g": 0}], "scale_cues": "plate"}'
    names = [o["name"] for o, _ in iter_completed_items(full, got[0][1])]
    assert names == ["salmon"]


class FakeStream:
    def __init__(self, text, parsed):
        self.text, self.parsed = text, parsed

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    @property
    def text_stream(self):
        for i in range(0, len(self.text), 7):  # arrive in small chunks
            yield self.text[i:i + 7]

    def get_final_message(self):
        return SimpleNamespace(parsed_output=self.parsed, content=[])


def test_estimate_stream_emits_items_before_done():
    result = meal(item("pasta", 250, 77), item("broccoli", 80, 6))
    fake = FakeMessages(result)
    fake.stream = lambda **kw: FakeStream(result.model_dump_json(), result)
    events = list(CarbEstimator(client=SimpleNamespace(messages=fake)).estimate_stream(_jpeg(), "image/jpeg"))
    kinds = [k for k, _ in events]
    assert kinds == ["item", "item", "done"]
    assert events[0][1].name == "pasta"
    assert events[-1][1].total_carbs_g == pytest.approx(250 * 0.31 + 80 * 0.07, abs=0.2)
    assert events[-1][1].latency_ms is not None


# ---------- protein, fat and typed descriptions ----------

from carb_estimator import InputError, MealEstimator


def test_table_supplies_protein_and_fat():
    est = reconcile(meal(item("grilled chicken breast", 150, 0, protein=10, fat=1)), TABLE, "m")
    it = est.items[0]
    assert it.source == "reference_table"
    assert it.protein_g == pytest.approx(150 * 0.31, abs=0.1) and it.fat_g == pytest.approx(150 * 0.036, abs=0.1)
    assert est.total_protein_g == it.protein_g and est.total_kcal == it.kcal > 0


def test_mixed_dish_keeps_model_macros():
    est = reconcile(meal(item("chicken curry", 250, 12, fiber=2, protein=35, fat=18)), TABLE, "m")
    it = est.items[0]
    assert it.source == "vision_model"
    assert (it.carbs_g, it.protein_g, it.fat_g) == (12, 35, 18)
    assert it.kcal == round(4 * 12 + 4 * 35 + 9 * 18 - 2 * 2)


def test_totals_include_protein_and_fat():
    est = reconcile(meal(item("roti", 80, 40), item("dal makhani", 200, 30, protein=12, fat=14)), TABLE, "m")
    assert est.total_protein_g == pytest.approx(80 * 0.11 + 12, abs=0.1)
    assert est.total_fat_g == pytest.approx(80 * 0.075 + 14, abs=0.1)


def test_text_estimate_sends_no_image_and_wraps_description():
    fake = FakeMessages(meal(item("roti", 80, 37), cues="2 rotis as typed"))
    est = MealEstimator(client=SimpleNamespace(messages=fake)).estimate_text("2 rotis and a bowl of dal")
    content = fake.calls[0]["messages"][0]["content"]
    assert [c["type"] for c in content] == ["text"]
    assert "<meal>2 rotis and a bowl of dal</meal>" in content[0]["text"]
    assert est.is_food and est.total_carbs_g > 0


def test_text_estimate_has_no_photo_scale_warning():
    fake = FakeMessages(meal(item("banana", 120, 27), cues="none"))
    est = MealEstimator(client=SimpleNamespace(messages=fake)).estimate_text("a banana")
    assert not any("size reference" in w for w in est.warnings)


def test_empty_or_huge_description_rejected():
    e = MealEstimator(client=SimpleNamespace(messages=FakeMessages(None)))
    with pytest.raises(InputError):
        e.estimate_text("  ")
    with pytest.raises(InputError):
        e.estimate_text("x" * 1001)


def test_text_stream_emits_items():
    result = meal(item("idli", 120, 30, protein=4, fat=1), item("sambar", 200, 18, protein=6, fat=3))
    fake = FakeMessages(result)
    fake.stream = lambda **kw: FakeStream(result.model_dump_json(), result)
    events = list(MealEstimator(client=SimpleNamespace(messages=fake)).estimate_text_stream("3 idli with sambar"))
    assert [k for k, _ in events] == ["item", "item", "done"]
    assert events[-1][1].total_protein_g == 10


def test_api_text_endpoints():
    from fastapi.testclient import TestClient
    import api
    result = meal(item("oatmeal", 240, 29, protein=6, fat=4))
    fake = FakeMessages(result)
    fake.stream = lambda **kw: FakeStream(result.model_dump_json(), result)
    api._estimator = MealEstimator(client=SimpleNamespace(messages=fake))
    c = TestClient(api.app)
    r = c.post("/v1/meals/estimate-from-text", json={"description": "a bowl of oatmeal"})
    assert r.status_code == 200 and r.json()["total_protein_g"] > 0
    assert c.post("/v1/meals/estimate-from-text", json={"description": ""}).status_code == 422
    r = c.post("/v1/meals/estimate-from-text/stream", json={"description": "a bowl of oatmeal"})
    assert [l for l in r.text.splitlines() if l.startswith("event")] == ["event: item", "event: done"]


def test_api_single_estimate_endpoint_picks_photo_or_text():
    from fastapi.testclient import TestClient
    import api
    fake = FakeMessages(meal(item("roti", 80, 37, protein=9, fat=6)))
    api._estimator = MealEstimator(client=SimpleNamespace(messages=fake))
    c = TestClient(api.app)
    r = c.post("/v1/meals/estimate-nutrients", data={"description": "2 rotis"})
    assert r.status_code == 200 and [x["type"] for x in fake.calls[-1]["messages"][0]["content"]] == ["text"]
    r = c.post("/v1/meals/estimate-nutrients", data={"description": "half portion"}, files={"image": ("m.jpg", _jpeg(), "image/jpeg")})
    content = fake.calls[-1]["messages"][0]["content"]
    assert r.status_code == 200 and content[0]["type"] == "image" and "half portion" in content[1]["text"]
    assert c.post("/v1/meals/estimate-nutrients", data={}).status_code == 422
