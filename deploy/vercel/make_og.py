"""Draw the link-preview images (1200x627, Open Graph) for both apps into their static/ folders.

    uv run --no-project --with pillow python deploy/vercel/make_og.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
W, H = 1200, 627
FONTS = Path("C:/Windows/Fonts")
INK, MUTED, BG = (15, 27, 45), (96, 112, 134), (246, 248, 251)

CARDS = {
    "01-advanced-rag": {
        "accent": (11, 110, 110),
        "grad": ((11, 110, 110), (19, 181, 168)),
        "eyebrow": "PROJECT 01 · ADVANCED RAG",
        "title": "Corvane Docs Assistant",
        "subtitle": "Answers from 29 company documents with citations,\nsays \"I don't know\", never leaks internal docs.",
        "stats": [("87%", "correct on answerable\nquestions"), ("100%", "refusal when the docs\ndon't have the answer"),
                  ("0", "internal documents\nleaked in public mode")],
    },
    "02-agentic-rag": {
        "accent": (91, 75, 196),
        "grad": ((91, 75, 196), (19, 181, 168)),
        "eyebrow": "PROJECT 02 · AGENTIC RAG · LANGGRAPH",
        "title": "Corvane Agentic Assistant",
        "subtitle": "Routes each question to docs or a SQL database, retries\nbad searches and checks its own answer.",
        "stats": [("60%", "correct, vs 27% for\nsingle-pass RAG"), ("5 of 8", "database questions correct,\nvs 1 of 8 for single-pass"),
                  ("+1.5 s", "median latency for\nthe extra agent steps")],
    },
}


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def gradient_square(size: int, c1, c2) -> Image.Image:
    sq = Image.new("RGB", (size, size))
    px = sq.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * size - 2)
            px[x, y] = tuple(int(a + (b - a) * t) for a, b in zip(c1, c2, strict=True))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 4, fill=255)
    out = Image.new("RGBA", (size, size))
    out.paste(sq, (0, 0), mask)
    return out


def draw(project: str, card: dict) -> Path:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 10), fill=card["accent"])

    logo = gradient_square(76, *card["grad"])
    img.paste(logo, (72, 64), logo)
    d.text((110, 102), "C", font=font("segoeuib.ttf", 46), fill="white", anchor="mm")
    d.text((168, 72), "Corvane Payments", font=font("segoeuib.ttf", 26), fill=INK)
    d.text((168, 106), "fictional client · AI engineering portfolio", font=font("segoeui.ttf", 20), fill=MUTED)

    d.text((72, 186), card["eyebrow"], font=font("seguisb.ttf", 20), fill=card["accent"])
    d.text((70, 214), card["title"], font=font("segoeuib.ttf", 60), fill=INK)
    d.multiline_text((72, 300), card["subtitle"], font=font("segoeui.ttf", 26), fill=(59, 74, 95), spacing=8)

    x, y, w, h, gap = 72, 418, 338, 140, 24
    for value, label in card["stats"]:
        d.rounded_rectangle((x, y, x + w, y + h), radius=16, fill="white", outline=(227, 232, 239), width=2)
        d.text((x + 24, y + 18), value, font=font("segoeuib.ttf", 46), fill=card["accent"])
        d.multiline_text((x + 24, y + 78), label, font=font("segoeui.ttf", 19), fill=MUTED, spacing=4)
        x += w + gap

    out = REPO / "projects" / project / "static" / "og.png"
    img.save(out, optimize=True)
    return out


if __name__ == "__main__":
    for project, card in CARDS.items():
        print(draw(project, card))
