"""Diet and allergen rules. Unknown input is rejected, never ignored."""
ALLERGENS = {"dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"}
ALIASES = {"peanuts": ["peanut"], "eggs": ["egg"], "milk": ["dairy"], "wheat": ["gluten"],
           "soya": ["soy"], "tree_nuts": ["tree_nut"], "nuts": ["peanut", "tree_nut"]}

def normalise_allergens(values):
    result = set()
    for value in values:
        key = value.strip().lower().replace(" ", "_")
        names = ALIASES.get(key, [key])
        if not set(names) <= ALLERGENS:
            raise ValueError(f"Unknown allergen: {value}")
        result.update(names)
    return result

def is_allowed(dish, diet, allergens):
    if set(dish.allergens) & normalise_allergens(allergens):
        return False
    if diet == "nonveg":
        return True
    if diet == "eggetarian":
        return dish.veg_type in ("veg", "egg")
    if diet == "veg":
        return dish.veg_type == "veg"
    if diet == "jain":
        return dish.veg_type == "veg" and dish.jain_friendly
    raise ValueError(f"Unknown diet: {diet}")
