from types import SimpleNamespace
import pytest
from app.safety import is_allowed

def dish(veg="veg", jain=False, allergens=()):
    return SimpleNamespace(veg_type=veg, jain_friendly=jain, allergens=list(allergens))

def test_plural_allergen_blocks():
    assert not is_allowed(dish(allergens=["peanut"]), "veg", ["Peanuts"])

def test_diets():
    assert is_allowed(dish("egg"), "eggetarian", [])
    assert not is_allowed(dish("egg"), "veg", [])
    assert not is_allowed(dish(), "jain", [])
    assert is_allowed(dish(jain=True), "jain", [])

def test_unknown_allergen_rejected():
    with pytest.raises(ValueError):
        is_allowed(dish(), "veg", ["sesame"])
