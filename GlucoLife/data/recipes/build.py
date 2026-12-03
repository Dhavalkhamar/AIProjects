"""Build recipes.json / recipes.csv: derive diet from ingredients, compute
per-serving nutrition, and check the cuisine/diet mix and carb limits."""
import csv, json, re, sys
from collections import Counter
from ingredients import I
import r_indian, r_western, r_asian, r_med

CARB_LIMIT = {"Breakfast": 40, "Main": 45, "Soup": 45, "Salad": 45, "Snack or side": 25}
TARGET = {"Indian": (60, 42), "Western": (60, 42), "Asian": (60, 42), "Mediterranean": (20, 14)}

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def fmt_g(g):
    return f"{int(g)} g" if g >= 10 else f"{g:g} g"

out, problems = [], []
for mod in (r_indian, r_western, r_asian, r_med):
    for r in mod.RECIPES:
        tot = dict(kcal=0, carbs=0, fiber=0, protein=0, fat=0); flags = set(); ings = []
        for key, g in r["items"]:
            if key not in I: problems.append(f"{r['name']}: unknown ingredient {key}"); continue
            label, kcal, c, f, p, fat, fl = I[key]
            for k, v in zip(("kcal","carbs","fiber","protein","fat"), (kcal, c, f, p, fat)): tot[k] += v * g / 100
            flags |= set(fl.split()) if fl else set()
            ings.append(f"{fmt_g(g)} {label}")
        n = r["servings"]; per = {k: round(v / n, 1) for k, v in tot.items()}
        per["kcal"] = round(tot["kcal"] / n); per["net_carbs"] = round(per["carbs"] - per["fiber"], 1)
        diet = "Non-vegetarian" if flags & {"meat", "fish"} else ("Vegetarian" if flags & {"dairy", "egg", "honey"} else "Vegan")
        if per["carbs"] > CARB_LIMIT[r["meal"]]:
            problems.append(f"{mod.CUISINE} | {r['name']}: {per['carbs']} g carbs > {CARB_LIMIT[r['meal']]} for {r['meal']}")
        tip = None
        if r["meal"] == "Main" and per["kcal"] < 250:
            tip = ("Make it a full meal with 1 small whole wheat roti or half a cup of brown rice (about 20 g more carbs)."
                   if mod.CUISINE == "Indian" else
                   "Make it a full meal with a protein side or half a cup of a whole grain (about 20 g more carbs).")
        out.append({
            "id": slug(f"{mod.CUISINE}-{r['name']}"), "name": r["name"], "cuisine": mod.CUISINE, "diet": diet,
            "contains_egg": "egg" in flags, "contains_dairy": "dairy" in flags,
            "meal": r["meal"], "minutes": r["minutes"], "servings": n,
            "per_serving": per, "ingredients": ings, "seasoning": r["seasoning"], "steps": r["steps"], "serving_tip": tip,
        })

# checks
ids = Counter(x["id"] for x in out); problems += [f"duplicate id {k}" for k, v in ids.items() if v > 1]
for cu, (total, veg) in TARGET.items():
    rs = [x for x in out if x["cuisine"] == cu]; v = sum(x["diet"] != "Non-vegetarian" for x in rs)
    if len(rs) != total or v != veg: problems.append(f"{cu}: {len(rs)} recipes ({v} veg), want {total} ({veg} veg)")

print(f"{len(out)} recipes")
print(Counter(x["cuisine"] for x in out)); print(Counter(x["diet"] for x in out)); print(Counter(x["meal"] for x in out))
if problems:
    print("\nPROBLEMS:"); print("\n".join(problems)); sys.exit(1)

json.dump(out, open("recipes.json", "w"), ensure_ascii=False, indent=1)
with open("recipes.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id","name","cuisine","diet","meal","minutes","servings","kcal","carbs_g","fiber_g","net_carbs_g","protein_g","fat_g","ingredients","seasoning","steps","serving_tip"])
    for x in out:
        p = x["per_serving"]
        w.writerow([x["id"],x["name"],x["cuisine"],x["diet"],x["meal"],x["minutes"],x["servings"],p["kcal"],p["carbs"],p["fiber"],p["net_carbs"],p["protein"],p["fat"],"; ".join(x["ingredients"]),x["seasoning"]," | ".join(x["steps"]),x["serving_tip"] or ""])
print("wrote recipes.json and recipes.csv")
