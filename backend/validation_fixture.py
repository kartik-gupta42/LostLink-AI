"""Synthetic field scenarios. Pair identity is fixed by the manifest, never inferred."""

import json
from datetime import date, timedelta
from pathlib import Path
from PIL import Image, ImageDraw

# Object, category, colour, make, loss account, finder account, discovery lag,
# finder colour, finder brand, missing image side. All records are fictional.
CASES = [
    (
        "Bifold",
        "Wallets",
        "black",
        "Fossil",
        "Leather billfold with coin flap",
        "Worn folding purse, snap pocket",
        1,
        "black",
        "",
        None,
    ),
    (
        "Card case",
        "Wallets",
        "black",
        "Puma",
        "Slim with a white diagonal stripe",
        "Flat card sleeve with pale slash",
        3,
        "black",
        "Puma",
        "found",
    ),
    (
        "Handset",
        "Phones",
        "blue",
        "Samsung",
        "Cracked camera cover, clear shell",
        "Galaxy in transparent case, lens chipped",
        0,
        "navy",
        "Samsung",
        None,
    ),
    (
        "Smartphone",
        "Phones",
        "blue",
        "Samsung",
        "Silicone cover with star sticker",
        "Blue phone",
        2,
        "blue",
        "",
        "lost",
    ),
    (
        "Notebook PC",
        "Laptops",
        "silver",
        "Dell",
        "Small dent by charging port",
        "Metal laptop with damaged power socket",
        -3,
        "silver",
        "Dell",
        None,
    ),
    (
        "Daypack",
        "Bags",
        "red",
        "Wildcraft",
        "Mesh bottle pocket and taped strap",
        "Rucksack with repaired shoulder strap",
        4,
        "red",
        "Wildcraft",
        None,
    ),
    (
        "Key ring",
        "Keys",
        "gold",
        "",
        "Two brass keys, red loop",
        "Pair of keys on thin red string",
        1,
        "",
        "",
        "both",
    ),
    (
        "Folder",
        "Documents",
        "green",
        "",
        "Blank forms inside plastic sleeve",
        "Green file",
        1,
        "green",
        "",
        "lost",
    ),
    (
        "Sweatshirt",
        "Clothing",
        "black",
        "Nike",
        "Hood with grey drawstrings",
        "Dark hoodie, grey cords",
        2,
        "black",
        "Adidas",
        None,
    ),
    (
        "Watch",
        "Accessories",
        "brown",
        "Titan",
        "Round dial and worn strap",
        "Analogue wristwatch, leather band",
        1,
        "brown",
        "Titan",
        None,
    ),
    (
        "Textbook",
        "Books",
        "orange",
        "",
        "Paperback on graph algorithms",
        "Graph theory book, soft binding",
        6,
        "orange",
        "",
        None,
    ),
    (
        "Earbuds",
        "Electronics",
        "white",
        "Sony",
        "Charging case has a tiny scratch",
        "White audio buds inside scuffed dock",
        0,
        "white",
        "Sony",
        None,
    ),
    (
        "Travel bag",
        "Bags",
        "red",
        "Skybags",
        "Red duffel with broken zipper",
        "Sports bag, zip pull missing",
        1,
        "red",
        "Skybags",
        "found",
    ),
    (
        "Power bank",
        "Electronics",
        "white",
        "Mi",
        "Short cable, two USB sockets",
        "Portable battery and lead",
        1,
        "white",
        "Mi",
        None,
    ),
]
# Same-type unpaired objects on each side have different identities.
EXTRAS = [
    (0, "Wallet with bicycle logo", "Bifold with train pass"),
    (2, "Handset with spiderweb cracks", "Blue phone in clear shell"),
    (5, "Backpack with mesh pocket", "Small red school bag"),
    (11, "Wireless buds, marked lid", "White earbuds with blue sticker"),
]
PLACES = [
    "Library desk",
    "East gate",
    "Terminal lounge",
    "Cafe",
    "Hotel lobby",
    "Lab 3",
]


def draw(path, category, colour, side, index):
    # Shared shapes and viewing conditions across labels. No embedded identifiers.
    im = Image.new("RGB", (240, 180), ("#c6c9cc", "#ded7c7")[side])
    d = ImageDraw.Draw(im)
    if category == "Keys":
        for x in (70, 132):
            d.ellipse((x, 20, x + 34, 54), outline=colour, width=8)
            d.line((x + 17, 54, x + 17, 133, x + 38, 133), fill=colour, width=10)
    elif category == "Accessories":
        d.rectangle((98, 5, 142, 174), fill=colour)
        d.ellipse((76, 45, 164, 133), fill="ivory", outline="black", width=5)
        d.line((90, 89, 120, 89, 130, 60), fill="black", width=3)
    else:
        x, y = {
            "Phones": (82, 17),
            "Bags": (56, 31),
            "Books": (70, 21),
            "Clothing": (53, 24),
            "Laptops": (19, 28),
            "Documents": (66, 17),
        }.get(category, (47, 46))
        if category == "Bags":
            d.arc((94, 10, 146, 60), 180, 360, fill=colour, width=7)
        d.rounded_rectangle(
            (x, y, 240 - x, 180 - y), 12, fill=colour, outline="#444444", width=3
        )
        if category == "Phones":
            d.ellipse((92, 26, 113, 47), fill="black", outline="white")
        else:
            d.line((x + 4, 105, 236 - x, 105), fill="grey", width=3)
        if index % 3 == 0:
            d.rectangle((x + 12, y + 17, x + 33, y + 24), fill="ivory")
    im.rotate(9 if side else -5, fillcolor=im.getpixel((0, 0))).save(path)


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rows = []

    def emit(i, side, label, description):
        title, category, colour, make, _, _, lag, seen, brand, missing = CASES[i]
        kind = ("lost", "found")[side]
        rid = len(rows) + 1
        day = date(2026, 3, 7) + timedelta(days=i % 5 + (lag if side else 0))
        row = dict(
            id=rid,
            item=label,
            author=f"actor-{rid}",
            kind=kind,
            category={
                "Phones": "Electronics",
                "Laptops": "Electronics",
                "Documents": "Other",
            }.get(category, category),
            title=title if not side else description.split(",")[0][:40],
            colour=seen if side else colour,
            brand=brand if side else make,
            location=PLACES[(i + int(side and i % 3 == 0)) % len(PLACES)],
            description=description,
            day=day.isoformat(),
        )
        if missing not in (kind, "both"):
            row["image"] = f"scene-{rid}.png"
            draw(folder / row["image"], category, colour, side, i)
        rows.append(row)

    for side in range(2):
        for i, case in enumerate(CASES):
            emit(i, side, f"pair-{i}", case[4 + side])
        for i, a, b in EXTRAS:
            emit(i, side, f"unpaired-{side}-{i}", (a, b)[side])
    path = folder / "scenarios.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf8")
    return path


if __name__ == "__main__":
    print(generate(Path("../.local/phase3/scenarios")))
