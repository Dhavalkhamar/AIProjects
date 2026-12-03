# GlucoLife recipe library (200 recipes)

| Cuisine | Recipes | Vegetarian or vegan | Non-vegetarian |
| --- | --- | --- | --- |
| Indian | 60 | 42 | 18 |
| Western (American, European, Latin American) | 60 | 42 | 18 |
| Asian (East and Southeast Asian) | 60 | 42 | 18 |
| Mediterranean (Greek, Levantine, Turkish, North African, Spanish) | 20 | 14 | 6 |
| **Total** | **200** | **140 (70%)** | **60** |

Of the 140 vegetarian recipes, 87 are vegan. Eggs count as vegetarian and are flagged with `contains_egg`.

## Diabetes-friendly rules (checked by `build.py`)

- Carbs per serving: at most 45 g for mains, soups and salads; 40 g for breakfasts; 25 g for snacks and sides.
- Result: median 17 g carbs per serving, maximum 44 g, 164 recipes under 30 g.
- Whole grains, legumes and vegetables over refined starch; no added sugar except where noted as optional.
- Lighter mains (under 250 kcal) carry a `serving_tip` on how to round them into a full meal.

## How the numbers are made

Each recipe lists ingredients by weight. `build.py` multiplies each weight by approximate per-100 g values in `ingredients.py` (rounded from USDA FoodData Central) and divides by servings. It also works out the diet label from the ingredients, so a recipe can't be mislabelled vegetarian. Spices are listed as seasoning and not counted.

Before launch: have a registered dietitian review the recipes, and recompute nutrition with the licensed food database.

## Files

- `recipes.json`: what the app loads (id, name, cuisine, diet, meal, time, servings, per-serving nutrition, ingredients, seasoning, steps, serving tip)
- `recipes.csv`: the same data for spreadsheets
- `r_indian.py`, `r_western.py`, `r_asian.py`, `r_med.py`: the recipe sources
- `ingredients.py`, `common.py`, `build.py`: nutrition table and build script (`python build.py`)
