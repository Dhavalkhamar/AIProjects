MEALS = {"B": "Breakfast", "M": "Main", "S": "Soup", "L": "Salad", "N": "Snack or side"}


def R(name, meal, minutes, servings, ingredients, seasoning, steps):
    """ingredients: 'key:grams key:grams ...' using keys from ingredients.py"""
    items = []
    for tok in ingredients.split():
        key, grams = tok.split(":")
        items.append((key, float(grams)))
    return {
        "name": name, "meal": MEALS[meal], "minutes": minutes, "servings": servings,
        "items": items, "seasoning": seasoning, "steps": steps,
    }
