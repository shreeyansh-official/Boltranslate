"""Normalize source details and compare them with the translation."""
import re
from decimal import Decimal
from collections import Counter

DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
NUMBER = r"\d+(?:,\d+)*(?:\.\d+)?"
MONEY = re.compile(rf"(?:₹|\brs\.?\s*|\binr\s*)\s*({NUMBER})|({NUMBER})\s*(?:रुपये|रुपया|rupees\b|inr\b)", re.I)
MARATHI_PRICES = {
    "शंभर": 100, "दीडशे": 150, "दोनशे": 200, "तीनशे": 300, "चारशे": 400,
    "पाचशे": 500, "सहाशे": 600, "सातशे": 700, "आठशे": 800, "नऊशे": 900,
    "एक हजार": 1000, "दीड हजार": 1500, "दोन हजार": 2000,
}
UNITS = {"व्होल्ट": "V", "volts": "V", "volt": "V", "v": "V",
         "वॅट": "W", "watts": "W", "watt": "W", "w": "W", "mah": "mAh", "gb": "GB",
         "मिमी": "mm", "mm": "mm", "amp": "A", "amps": "A", "अँपिअर": "A", "a": "A"}
UNIT_PATTERN = re.compile(rf"(?<![\w.])({NUMBER})\s*({'|'.join(UNITS)})(?!\w)", re.I)
DAYS = {
    "Monday": "सोमवार", "Tuesday": "मंगळवार", "Wednesday": "बुधवार", "Thursday": "गुरुवार",
    "Friday": "शुक्रवार", "Saturday": "शनिवार", "Sunday": "रविवार",
}
PARTS = {
    "charging port": ("चार्जिंग पोर्ट", "चार्जिंग सॉकेट", "charging socket"),
    "battery": ("बॅटरी",),
    "display connector": ("डिस्प्ले कनेक्टर", "screen connector"),
    "speaker": ("स्पीकर", "loudspeaker"),
    "microphone": ("मायक्रोफोन", "माइक", "mic"),
    "power button": ("पॉवर बटण", "पावर बटन"),
    "camera module": ("कॅमेरा मॉड्यूल",),
    "flex cable": ("फ्लेक्स केबल", "ribbon cable"),
}
MODEL = re.compile(r"\b(?:[A-Z]{2,}-)?[A-Z]+[ -]?\d{2,}[A-Z0-9-]*\b")
DATE = re.compile(r"(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?!\d)")
SENTINEL = re.compile(r"(?<!\w)ZQ\s*(\d+)\s*QZ(?!\w)", re.I)


def normalize(text):
    text = text.translate(DIGITS)
    for words, amount in sorted(MARATHI_PRICES.items(), key=lambda item: -len(item[0])):
        text = re.sub(rf"(?<!\w){words}\s*रुपये", f"₹{amount}", text)
    return text


def numeric(value):
    return format(Decimal(value.replace(",", "")).normalize(), "f")


def spans(source):
    text = normalize(source)
    matches = []
    for match in MONEY.finditer(text):
        amount = numeric(next(group for group in match.groups() if group))
        matches.append((match.start(), match.end(), "Price", f"₹{amount}"))
    for match in UNIT_PATTERN.finditer(text):
        number, unit = match.groups()
        matches.append((match.start(), match.end(), "Measurement", f"{numeric(number)} {UNITS[unit.lower()]}"))
    for match in DATE.finditer(text):
        day, month, year = match.groups()
        matches.append((match.start(), match.end(), "Date", f"{int(day):02}/{int(month):02}/{year}"))
    day_aliases = {day: (marathi, marathi + "ी") for day, marathi in DAYS.items()}
    for name, aliases in (day_aliases | PARTS).items():
        kind = "Day" if name in DAYS else "Part"
        for alias in (name, *aliases):
            suffix = r"(?:ला|पर्यंत|चा|ची|चे|मध्ये)?" if re.search(r"[\u0900-\u097f]", alias) else r"(?:s)?"
            for match in re.finditer(rf"(?<!\w){re.escape(alias)}{suffix}(?![\w\u0900-\u097f])", text, re.I):
                end = match.start() + len(alias)
                matches.append((match.start(), end, kind, name))
    for match in MODEL.finditer(text):
        matches.append((match.start(), match.end(), "Model", match.group().replace(" ", "")))
    selected = []
    for item in sorted(matches, key=lambda item: (item[0], -(item[1] - item[0]))):
        if not selected or item[0] >= selected[-1][1]:
            selected.append(item)
    return text, selected


def prepare(source):
    text, found = spans(source)
    if SENTINEL.search(text):
        return text, []
    for index, (start, end, _, _) in reversed(list(enumerate(found))):
        text = f"{text[:start]} ZQ{index}QZ {text[end:]}"
    return text, [item[3] for item in found]


def restore(translation, expected):
    seen = Counter(int(match.group(1)) for match in SENTINEL.finditer(translation))
    if seen != Counter(range(len(expected))):
        return None
    return SENTINEL.sub(lambda match: expected[int(match.group(1))], translation)


def values(text):
    return Counter((kind, value) for _, _, kind, value in spans(text)[1])


def compare(source, translated):
    original, result = values(source), values(translated)
    return [
        {"kind": kind, "value": value, "expected": original[kind, value],
         "found": result[kind, value], "ok": original[kind, value] == result[kind, value]}
        for kind, value in sorted(original.keys() | result.keys())
    ]
