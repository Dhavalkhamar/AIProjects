"""Estimate carbs, protein and fat in a meal, from a photo or a typed description.

How it works
------------
1. Prepare the image: fix phone rotation (EXIF), convert to JPEG and shrink the
   long edge to 1,568 px, so uploads stay small and fast.
2. Ask Claude (vision + structured outputs) to list each food it sees, with a
   portion description, an estimated weight in grams (with a low-high range),
   carbs, fiber and a confidence level.
3. Reconcile with a nutrition table: when a food matches the table, carbs are
   recomputed as "grams seen in the photo x carbs per 100 g from the table".
   The model is better at judging portion size than at remembering nutrient
   density, so this split is usually more accurate.
4. Run sanity checks and compute totals in code (never trust a model's sum).

The result is an *estimate* for logging and coaching. It is shown to the user
as editable, and GlucoLife never uses it to recommend an insulin dose.
"""

from __future__ import annotations

import base64
import io
import json
import re
import time
from dataclasses import dataclass
from typing import Iterator, Literal, Optional, Protocol, Union

from pydantic import BaseModel, Field

@dataclass(frozen=True)
class ModelProfile:
    """Speed/accuracy settings for one Claude call."""
    model: str
    effort: str            # output_config.effort: low | medium | high
    thinking_off: bool     # send thinking={"type": "disabled"} (Haiku 5.5 allows it at high effort or below)
    max_long_edge_px: int  # smaller images = fewer visual tokens = faster
    max_tokens: int


# FAST is the default: the fastest model, low effort, no up-front thinking.
FAST = ModelProfile("claude-haiku-5-5", "low", True, 1024, 1500)
# ACCURATE can run in the background to refine a FAST result, or for evals.
ACCURATE = ModelProfile("claude-sonnet-5-5", "medium", False, 1568, 4000)

DEFAULT_MODEL = FAST.model
MAX_LONG_EDGE_PX = 1568
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # Claude API limit per image (base64-encoded)
SUPPORTED_MEDIA_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}


# --------------------------------------------------------------------------
# What we ask the model for (sent as a JSON schema via structured outputs)
# --------------------------------------------------------------------------

Confidence = Literal["low", "medium", "high"]


class VisionFoodItem(BaseModel):
    name: str = Field(description="Common food name, e.g. 'cooked white rice'. Include preparation (fried, grilled, breaded) when visible.")
    portion_description: str = Field(description="Portion in household terms, e.g. '1 cup', '2 slices', 'palm-sized fillet'.")
    estimated_grams: float = Field(description="Best estimate of the edible weight in grams.")
    grams_low: float = Field(description="Plausible lower bound of the weight in grams.")
    grams_high: float = Field(description="Plausible upper bound of the weight in grams.")
    carbs_g: float = Field(description="Total carbohydrates in grams for the estimated weight, including sugars and starch.")
    fiber_g: float = Field(description="Dietary fiber in grams for the estimated weight.")
    protein_g: float = Field(description="Protein in grams for the estimated weight.")
    fat_g: float = Field(description="Total fat in grams for the estimated weight, including cooking oil, butter and dressing absorbed by this item.")
    confidence: Confidence = Field(description="How sure you are about identity AND portion size together.")
    hidden_carb_note: Optional[str] = Field(default=None, description="Likely carbs not obvious in the photo, e.g. sweetened sauce, breading, sugar in a drink.")


class VisionMealResult(BaseModel):
    is_food: bool = Field(description="False if the image does not show food or drink.")
    items: list[VisionFoodItem] = Field(description="One entry per distinct food or drink. Empty if is_food is false.")
    scale_cues: str = Field(description="What you used to judge size: plate, cutlery, hand, packaging, or the amounts the user typed. Say 'none' if nothing.")
    clarifying_question: Optional[str] = Field(default=None, description="ONE short question that would most improve the estimate, e.g. 'Is the drink regular or diet soda?'. Null if not needed.")


SYSTEM_PROMPT = """You estimate carbohydrates, protein and fat in meals for a diabetes lifestyle app. The meal comes as a photo, a typed description, or both.

Rules:
- List every distinct food and drink, including sauces, dressings, bread on the side and drinks. A mixed dish (curry, stew, stir-fry, sandwich) can be one item named as the dish.
- Judge portion size from scale cues: a standard dinner plate is about 26 cm across, a fork about 19 cm, a typical adult palm about 8 x 9 cm. State the cues you used.
- For a typed description, use the amounts given ("2 rotis", "1 cup rice", "a bowl"). When no amount is given, assume a typical adult portion and lower the confidence.
- Weights are for the edible portion as served (cooked weight for rice, pasta, beans, meat).
- Carbs are TOTAL carbohydrates (starch + sugars + fiber). Report fiber separately.
- Fat includes cooking oil, ghee, butter, cream and dressing.
- Watch for hidden carbs: breading, sweet glazes and sauces, sugar in drinks, starchy thickeners.
- When unsure, give a wider grams_low/grams_high range and lower confidence instead of guessing precisely.
- If the user adds a note (for example "half portion" or "diet soda"), it overrides what the photo suggests.
- Never comment on medication or insulin. Only describe the food."""


# --------------------------------------------------------------------------
# What the app gets back
# --------------------------------------------------------------------------

class FoodItemEstimate(BaseModel):
    name: str
    portion_description: str
    grams: float
    carbs_g: float
    carbs_low_g: float
    carbs_high_g: float
    fiber_g: float
    net_carbs_g: float
    protein_g: float
    fat_g: float
    kcal: float
    confidence: Confidence
    source: Literal["reference_table", "vision_model"]
    note: Optional[str] = None


class MealEstimate(BaseModel):
    is_food: bool
    items: list[FoodItemEstimate]
    total_carbs_g: float
    total_carbs_low_g: float
    total_carbs_high_g: float
    total_fiber_g: float
    total_net_carbs_g: float
    total_protein_g: float
    total_fat_g: float
    total_kcal: float
    overall_confidence: Confidence
    scale_cues: str
    clarifying_question: Optional[str] = None
    warnings: list[str] = []
    model: str
    latency_ms: Optional[int] = None


# --------------------------------------------------------------------------
# Nutrition reference (pluggable)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class NutrientDensity:
    carbs_per_100g: float
    fiber_per_100g: float
    protein_per_100g: float = 0.0
    fat_per_100g: float = 0.0


class NutritionLookup(Protocol):
    def find(self, food_name: str) -> Optional[NutrientDensity]: ...


N = NutrientDensity  # carbs, fiber, protein, fat per 100 g

# Approximate typical values per 100 g as eaten (cooked where it applies),
# rounded from USDA FoodData Central. A starter set only: in production, swap
# in a licensed food database (USDA FDC plus a commercial branded/restaurant set).
_STARTER_TABLE: dict[tuple[str, ...], NutrientDensity] = {
    ("brown rice",): N(23, 1.8, 2.7, 1.0),
    ("cauliflower rice", "cauliflower"): N(5, 2.0, 1.9, 0.3),
    ("fruit salad",): N(14, 1.5, 0.8, 0.2),
    ("white rice", "steamed rice", "jasmine rice", "basmati rice", "rice"): N(28, 0.4, 2.7, 0.3),
    ("whole wheat pasta",): N(27, 4.5, 5.3, 0.5),
    ("pasta", "spaghetti", "penne", "noodles", "macaroni"): N(31, 1.8, 5.8, 0.9),
    ("quinoa",): N(21, 2.8, 4.4, 1.9),
    ("oatmeal", "porridge"): N(12, 1.7, 2.5, 1.5),
    ("whole wheat bread", "whole grain bread"): N(43, 6.0, 12.5, 3.5),
    ("bread", "toast", "bun", "roll"): N(49, 2.7, 9.0, 3.3),
    ("naan",): N(50, 2.0, 9.0, 5.0),
    ("roti", "chapati"): N(46, 4.9, 11.0, 7.5),
    ("corn tortilla",): N(45, 6.3, 5.7, 2.9),
    ("flour tortilla", "tortilla"): N(50, 3.5, 8.5, 8.0),
    ("pizza",): N(33, 2.3, 11.0, 10.0),
    ("french fries", "fries"): N(41, 3.8, 3.4, 15.0),
    ("sweet potato",): N(20, 3.3, 1.6, 0.1),
    ("potato", "mashed potato"): N(20, 1.8, 2.0, 0.1),
    ("chickpea", "chana", "garbanzo"): N(27, 7.6, 8.9, 2.6),
    ("black bean", "kidney bean", "pinto bean", "beans"): N(24, 8.7, 8.7, 0.5),
    ("lentil",): N(20, 7.9, 9.0, 0.4),  # cooked lentils; soupy dal varies too much, so Claude estimates it
    ("banana",): N(23, 2.6, 1.1, 0.3),
    ("apple",): N(14, 2.4, 0.3, 0.2),
    ("orange juice",): N(10, 0.2, 0.7, 0.2),
    ("orange",): N(12, 2.4, 0.9, 0.1),
    ("berries", "strawberry", "strawberries", "blueberry", "blueberries"): N(12, 2.4, 0.7, 0.3),
    ("greek yogurt",): N(4, 0.0, 10.0, 0.4),
    ("yogurt", "curd"): N(4.7, 0.0, 3.5, 3.3),
    ("milk",): N(5, 0.0, 3.3, 2.0),
    ("diet soda", "diet cola", "zero sugar"): N(0, 0.0, 0.0, 0.0),
    ("soda", "cola", "soft drink"): N(10.6, 0.0, 0.0, 0.0),
    ("broccoli",): N(7, 2.6, 2.8, 0.4),
    ("salad", "lettuce", "spinach", "greens"): N(3, 1.8, 1.2, 0.3),
    ("avocado",): N(8.5, 6.7, 2.0, 14.7),
    ("cheese", "cheddar"): N(1.3, 0.0, 24.9, 33.1),
    ("paneer",): N(3.6, 0.0, 20.0, 22.0),
    ("almonds", "nuts"): N(21.6, 12.5, 21.2, 49.9),
    ("peanut butter",): N(20, 6.0, 25.0, 50.0),
    ("hummus",): N(14.3, 6.0, 7.9, 9.6),
    ("egg", "boiled egg", "fried egg", "scrambled eggs", "omelette"): N(1.1, 0.0, 12.6, 9.5),
    ("tofu",): N(2.8, 2.3, 17.3, 8.7),
    ("chicken breast", "grilled chicken", "chicken"): N(0, 0.0, 31.0, 3.6),
    ("salmon",): N(0, 0.0, 22.1, 12.4),
    ("fish", "cod", "tilapia"): N(0, 0.0, 23.0, 1.0),
    ("shrimp", "prawn"): N(0, 0.0, 24.0, 0.3),
    ("steak", "beef"): N(0, 0.0, 29.0, 8.0),
    ("pork",): N(0, 0.0, 27.0, 14.0),
}


class StarterNutritionTable:
    """Keyword match against the starter table. Longer, more specific keys win
    ('brown rice' before 'rice'). Coated or sweetened foods and mixed dishes
    are skipped, so Claude's whole-item estimate (sauce, oil and coating
    included) is kept: "chicken curry" must not be priced as plain chicken."""

    _SKIP_IF = re.compile(
        r"\b(breaded|battered|fried chicken|glazed|teriyaki|sweet and sour|candied|honey|spring roll|egg roll"
        r"|curry|masala|korma|makhani|stew|soup|casserole|stir[- ]?fry|sandwich|burger|wrap|burrito|taco|biryani"
        r"|pulao|fried rice|lasagna|pie|bowl|with|and|&)\b")

    def __init__(self, table: dict[tuple[str, ...], NutrientDensity] = _STARTER_TABLE):
        entries = sorted(
            ((alias, density) for aliases, density in table.items() for alias in aliases),
            key=lambda e: -len(e[0]),
        )
        # whole words with an optional plural, so "bun" doesn't hit "bunch"
        self._entries = [(re.compile(r"\b" + re.escape(a) + r"(?:e?s)?\b"), d) for a, d in entries]

    def find(self, food_name: str) -> Optional[NutrientDensity]:
        name = food_name.lower()
        if self._SKIP_IF.search(name):
            return None
        for pattern, density in self._entries:
            if pattern.search(name):
                return density
        return None


# --------------------------------------------------------------------------
# Image preparation
# --------------------------------------------------------------------------

class InputError(ValueError):
    """Bad input from the user (unreadable image, empty description)."""


class ImageError(InputError):
    pass


MAX_DESCRIPTION_CHARS = 1000


def clean_description(text: Optional[str]) -> str:
    text = (text or "").strip()
    if len(text) < 2:
        raise InputError("Please describe what you ate, for example '2 rotis, a bowl of dal and salad'.")
    if len(text) > MAX_DESCRIPTION_CHARS:
        raise InputError(f"Please keep the description under {MAX_DESCRIPTION_CHARS} characters.")
    return text


def prepare_image(data: bytes, media_type: str, max_long_edge: int = MAX_LONG_EDGE_PX) -> tuple[str, str]:
    """Validate, rotate upright, shrink and re-encode. Returns (base64, media_type)."""
    if media_type not in SUPPORTED_MEDIA_TYPES:
        raise ImageError(f"Unsupported image type {media_type}. Use JPEG, PNG, GIF or WebP.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ImageError("Image is larger than 10 MB.")

    from PIL import Image, ImageOps  # imported here so tests without Pillow still run

    try:
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img)  # phone photos are often stored sideways
    except Exception as exc:  # noqa: BLE001
        raise ImageError("Could not read the image.") from exc

    if min(img.size) < 200:
        raise ImageError("Image is too small to estimate a meal (under 200 px).")

    img = img.convert("RGB")
    img.thumbnail((max_long_edge, max_long_edge))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.standard_b64encode(buf.getvalue()).decode("ascii"), "image/jpeg"


# --------------------------------------------------------------------------
# Post-processing (pure functions, unit-tested)
# --------------------------------------------------------------------------

_CONF_RANK = {"low": 0, "medium": 1, "high": 2}


def _r(x: float) -> float:
    return round(max(0.0, x), 1)


def reconcile_item(it: VisionFoodItem, lookup: NutritionLookup) -> tuple[FoodItemEstimate, list[str]]:
    """Turn one model item into a checked estimate. Used both for the full
    result and for each item as it streams in."""
    warnings: list[str] = []
    grams = max(0.0, it.estimated_grams)
    lo_g = min(max(0.0, it.grams_low), grams) if it.grams_low > 0 else grams * 0.7
    hi_g = max(it.grams_high, grams) if it.grams_high > 0 else grams * 1.3

    density = lookup.find(it.name)
    if density is not None and grams > 0:
        carbs = grams * density.carbs_per_100g / 100
        fiber = grams * density.fiber_per_100g / 100
        protein = grams * density.protein_per_100g / 100
        fat = grams * density.fat_per_100g / 100
        carbs_lo = lo_g * density.carbs_per_100g / 100
        carbs_hi = hi_g * density.carbs_per_100g / 100
        source = "reference_table"
        if it.carbs_g > 0 and abs(it.carbs_g - carbs) / max(carbs, 1) > 0.35:
            warnings.append(f"{it.name}: photo model and nutrition table disagree; using the table value.")
    else:
        carbs = max(0.0, it.carbs_g)
        fiber = min(max(0.0, it.fiber_g), carbs)
        protein = max(0.0, it.protein_g)
        fat = max(0.0, it.fat_g)
        ratio = carbs / grams if grams > 0 else 0
        carbs_lo, carbs_hi = lo_g * ratio, hi_g * ratio
        if grams == 0 and carbs > 0:  # model gave carbs but no weight
            carbs_lo, carbs_hi = carbs * 0.7, carbs * 1.3
        source = "vision_model"

    if grams > 1500:
        warnings.append(f"{it.name}: {grams:.0f} g is unusually large; please check the portion.")

    return FoodItemEstimate(
        name=it.name, portion_description=it.portion_description, grams=_r(grams),
        carbs_g=_r(carbs), carbs_low_g=_r(carbs_lo), carbs_high_g=_r(carbs_hi),
        fiber_g=_r(fiber), net_carbs_g=_r(carbs - fiber), protein_g=_r(protein), fat_g=_r(fat),
        kcal=round(4 * carbs + 4 * protein + 9 * fat - 2 * fiber), confidence=it.confidence,
        source=source, note=it.hidden_carb_note,
    ), warnings


def reconcile(result: VisionMealResult, lookup: NutritionLookup, model: str, from_text: bool = False) -> MealEstimate:
    warnings: list[str] = []
    items: list[FoodItemEstimate] = []

    if not result.is_food or not result.items:
        return MealEstimate(
            is_food=False, items=[], total_carbs_g=0, total_carbs_low_g=0, total_carbs_high_g=0,
            total_fiber_g=0, total_net_carbs_g=0, total_protein_g=0, total_fat_g=0, total_kcal=0, overall_confidence="low",
            scale_cues=result.scale_cues, clarifying_question=result.clarifying_question,
            warnings=["No food found. Try a clearer photo from above, or describe the meal in words."],
            model=model,
        )

    for it in result.items:
        est, w = reconcile_item(it, lookup)
        items.append(est)
        warnings.extend(w)

    total = sum(i.carbs_g for i in items)
    overall = min((i.confidence for i in items), key=lambda c: _CONF_RANK[c])
    # one low-confidence side dish shouldn't drag a confident meal down
    big_items = [i for i in items if i.carbs_g >= 0.2 * total] if total > 0 else items
    if big_items:
        overall = min((i.confidence for i in big_items), key=lambda c: _CONF_RANK[c])

    if not from_text and result.scale_cues.strip().lower() in {"", "none"}:
        warnings.append("No size reference in the photo, so portions are rough. A plate or fork in the shot helps.")

    return MealEstimate(
        is_food=True, items=items,
        total_carbs_g=_r(total),
        total_carbs_low_g=_r(sum(i.carbs_low_g for i in items)),
        total_carbs_high_g=_r(sum(i.carbs_high_g for i in items)),
        total_fiber_g=_r(sum(i.fiber_g for i in items)),
        total_net_carbs_g=_r(sum(i.net_carbs_g for i in items)),
        total_protein_g=_r(sum(i.protein_g for i in items)),
        total_fat_g=_r(sum(i.fat_g for i in items)),
        total_kcal=round(sum(i.kcal for i in items)),
        overall_confidence=overall,
        scale_cues=result.scale_cues, clarifying_question=result.clarifying_question,
        warnings=warnings, model=model,
    )


# --------------------------------------------------------------------------
# Main entry point
# --------------------------------------------------------------------------

def iter_completed_items(buffer: str, start: int = 0) -> Iterator[tuple[dict, int]]:
    """Yield each complete object inside the top-level "items" array of a
    partial JSON string, with the index just past it. Lets the app show
    foods one by one while Claude is still writing the rest."""
    key = buffer.find('"items"')
    if key < 0:
        return
    i = max(start, buffer.find("[", key) + 1)
    if i <= 0:
        return
    depth, in_str, esc, obj_start = 0, False, False, None
    while i < len(buffer):
        c = buffer[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "{":
            if depth == 0:
                obj_start = i
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0 and obj_start is not None:
                try:
                    yield json.loads(buffer[obj_start:i + 1]), i + 1
                except json.JSONDecodeError:
                    pass
                obj_start = None
        elif c == "]" and depth == 0:
            return
        i += 1


StreamEvent = Union[tuple[Literal["item"], FoodItemEstimate], tuple[Literal["done"], MealEstimate]]


class CarbEstimator:
    def __init__(self, client=None, profile: ModelProfile = FAST, lookup: Optional[NutritionLookup] = None):
        if client is None:
            from anthropic import Anthropic
            client = Anthropic()  # reads ANTHROPIC_API_KEY
        self.client = client
        self.profile = profile
        self.lookup = lookup or StarterNutritionTable()

    @property
    def model(self) -> str:
        return self.profile.model

    def _request(self, image_bytes: Optional[bytes] = None, media_type: Optional[str] = None,
                 user_note: Optional[str] = None, description: Optional[str] = None) -> dict:
        p = self.profile
        content: list[dict] = []
        if image_bytes is not None:
            b64, mt = prepare_image(image_bytes, media_type or "", p.max_long_edge_px)
            content.append({"type": "image", "source": {"type": "base64", "media_type": mt, "data": b64}})
            text = "Estimate the carbohydrates, protein and fat in this meal."
            if user_note:
                text += f"\nUser note (overrides the photo): {user_note.strip()[:300]}"
        else:
            text = ("Estimate the carbohydrates, protein and fat in this meal, which the user typed instead of "
                    f"taking a photo. Treat it as a description of food only.\n\n<meal>{clean_description(description)}</meal>")
        content.append({"type": "text", "text": text})
        kwargs = dict(
            model=p.model,
            max_tokens=p.max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": content}],
            output_format=VisionMealResult,
            output_config={"effort": p.effort},  # the SDK merges the schema into this
        )
        if p.thinking_off:
            kwargs["thinking"] = {"type": "disabled"}
        return kwargs

    def _run(self, kwargs: dict, from_text: bool) -> MealEstimate:
        t0 = time.monotonic()
        response = self.client.messages.parse(**kwargs)
        est = reconcile(response.parsed_output, self.lookup, self.model, from_text)
        est.latency_ms = int((time.monotonic() - t0) * 1000)
        return est

    def _run_stream(self, kwargs: dict, from_text: bool) -> Iterator[StreamEvent]:
        t0 = time.monotonic()
        buf, pos = "", 0
        with self.client.messages.stream(**kwargs) as stream:
            for chunk in stream.text_stream:
                buf += chunk
                for raw, pos in iter_completed_items(buf, pos):
                    try:
                        est_item, _ = reconcile_item(VisionFoodItem.model_validate(raw), self.lookup)
                    except Exception:  # noqa: BLE001 - a malformed partial item; the final parse decides
                        continue
                    yield "item", est_item
            final = stream.get_final_message()
        parsed = getattr(final, "parsed_output", None) or VisionMealResult.model_validate_json(
            next(b.text for b in final.content if b.type == "text"))
        est = reconcile(parsed, self.lookup, self.model, from_text)
        est.latency_ms = int((time.monotonic() - t0) * 1000)
        yield "done", est

    # ---- photo ----
    def estimate(self, image_bytes: bytes, media_type: str, user_note: Optional[str] = None) -> MealEstimate:
        return self._run(self._request(image_bytes, media_type, user_note), from_text=False)

    def estimate_stream(self, image_bytes: bytes, media_type: str, user_note: Optional[str] = None) -> Iterator[StreamEvent]:
        """Yield ("item", FoodItemEstimate) as each food is written, then
        ("done", MealEstimate) with totals and warnings."""
        return self._run_stream(self._request(image_bytes, media_type, user_note), from_text=False)

    # ---- typed description ----
    def estimate_text(self, description: str) -> MealEstimate:
        """Same estimate from words, e.g. '2 rotis, 1 bowl dal, cucumber salad'."""
        return self._run(self._request(description=description), from_text=True)

    def estimate_text_stream(self, description: str) -> Iterator[StreamEvent]:
        return self._run_stream(self._request(description=description), from_text=True)


MealEstimator = CarbEstimator  # clearer name now that it covers protein and fat


if __name__ == "__main__":  # python carb_estimator.py meal.jpg "half portion" [--accurate]   or   python carb_estimator.py --text "2 rotis and dal"
    import mimetypes
    import sys

    args = [a for a in sys.argv[1:] if a not in ("--accurate", "--text")]
    profile = ACCURATE if "--accurate" in sys.argv else FAST
    est = CarbEstimator(profile=profile)
    if "--text" in sys.argv:
        events = est.estimate_text_stream(" ".join(args))
    else:
        path, note = args[0], (args[1] if len(args) > 1 else None)
        mt = mimetypes.guess_type(path)[0] or "image/jpeg"
        with open(path, "rb") as f:
            events = est.estimate_stream(f.read(), mt, note)
    for kind, payload in events:
        if kind == "item":
            print(f"  + {payload.name}: {payload.carbs_g} g carbs, {payload.protein_g} g protein, {payload.fat_g} g fat")
        else:
            print(payload.model_dump_json(indent=2))
            print(f"latency: {payload.latency_ms} ms on {payload.model}")
