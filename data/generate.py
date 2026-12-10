"""Generate a reproducible, template-based diagnostic dataset."""
import json
from itertools import product
from pathlib import Path

PARTS = [
    ("Charging port", "charging port"), ("बॅटरी", "battery"),
    ("Display connector", "display connector"), ("मायक्रोफोन", "microphone"),
]
PRICES = [("आठशे रुपये", "₹800"), ("₹१,५००", "₹1500"), ("९५० रुपये", "₹950"), ("दोनशे रुपये", "₹200")]
DAYS = [("सोमवारी", "Monday"), ("शुक्रवारी", "Friday"), ("रविवारी", "Sunday")]
POWER = [("५ V", "5 V"), ("१२ व्होल्ट", "12 V"), ("६५ W", "65 W"), ("४५ वॅट", "45 W")]


def row(group, source, reference, *details):
    return {"group": group, "source": source, "reference": reference,
            "details": [{"kind": kind, "value": value} for kind, value in details]}


def cases():
    for (part, en), (price, canonical), (day, weekday) in product(PARTS, PRICES, DAYS):
        yield row("quote", f"{part} बदलायला {price} लागतील. फोन {day} घेऊन जा.",
                  f"It will cost {canonical} to replace the {en}. Pick up the phone on {weekday}.",
                  ("Part", en), ("Price", canonical), ("Day", weekday))
        yield row("approval", f"{part} साठी {price} मंजूर करा. मी {day} फोन आणतो.",
                  f"Approve {canonical} for the {en}. I'll bring the phone on {weekday}.",
                  ("Part", en), ("Price", canonical), ("Day", weekday))
    for model, (power, canonical), (part, en) in product(["A125", "SM-A546E", "XT2201", "X200"], POWER, PARTS):
        yield row("bench", f"{model} मध्ये {part} तपासा. चाचणीसाठी {power} वापरा.",
                  f"Check the {en} in the {model}. Use {canonical} for the test.",
                  ("Model", model), ("Part", en), ("Measurement", canonical))


if __name__ == "__main__":
    path = Path(__file__).with_name("text_benchmark.jsonl")
    rows = ({"id": f"text-{index:03d}", **case} for index, case in enumerate(cases(), 1))
    path.write_text("".join(json.dumps(case, ensure_ascii=False) + "\n" for case in rows), encoding="utf-8")
