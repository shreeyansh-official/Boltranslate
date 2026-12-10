from collections import Counter

import pytest

from details import compare, prepare, restore, values
from models import translate


def test_extracts_devanagari_currency_aliases_measurements_model_and_weekday():
    text = "SM-A546E चा चार्जिंग पोर्ट बदलायला आठशे रुपये. शुक्रवारी ६५ W वापरा."
    assert values(text) == Counter({
        ("Model", "SM-A546E"): 1, ("Price", "₹800"): 1, ("Part", "charging port"): 1,
        ("Day", "Friday"): 1, ("Measurement", "65 W"): 1,
    })


def test_comparison_flags_new_lost_and_repeated_values():
    rows = compare("₹१,५००. Battery. Battery.", "It costs Rs 150. Replace the battery.")
    assert {(row["value"], row["expected"], row["found"]) for row in rows if not row["ok"]} == {
        ("₹1500", 1, 0), ("₹150", 0, 1), ("battery", 2, 1),
    }


def test_restore_checks_every_slot_once():
    _, slots = prepare("५ V वापरा. खर्च ₹९५०.")
    assert restore("Pay ZQ1QZ and use ZQ 0 QZ.", slots) == "Pay ₹950 and use 5 V."
    assert restore("ZQ0QZ ZQ0QZ", slots) is None
    assert restore("ZQ0QZ ZQ4QZ", slots) is None


@pytest.mark.parametrize(
    ("candidate", "strategy"),
    [("Use ZQ0QZ and pay ZQ1QZ.", "protected"), ("Use ZQ0QZ and pay.", "review"),
     ("Use ZQ0QZ and ZQ1QZ. Add Rs 500.", "review")],
)
def test_fallback_and_detail_preservation(monkeypatch, candidate, strategy):
    responses = iter(["Use 8 V and pay Rs 50.", candidate])
    monkeypatch.setattr("models.translate_batch", lambda _: [next(responses)])
    result = translate("५ V वापरा. खर्च ₹९५०.")
    assert result["strategy"] == strategy
    assert all(row["ok"] for row in result["details"]) == (strategy == "protected")
