"""Synthetic, programmatically verified fixtures; not a public benchmark."""
from __future__ import annotations

from fractions import Fraction
from math import isqrt
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .storage import write_json
import json


def font(size=20):
    for name in ("C:/Windows/Fonts/arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def graph(path: Path, slope: int, intercept: int):
    im = Image.new("RGB", (640, 640), "white")
    d = ImageDraw.Draw(im)
    left, top, right, bottom = 70, 55, 580, 565
    def p(x, y):
        return left+(x+1)*85, bottom-(y+1)*51
    for x in range(-1, 6):
        d.line((p(x, -1), p(x, 9)), fill="#dddddd")
        d.text((p(x, 0)[0]-6, p(x, 0)[1]+10), str(x), fill="black", font=font(17))
    for y in range(-1, 10):
        d.line((p(-1, y), p(5, y)), fill="#dddddd")
        if y != 0:
            d.text((p(0, y)[0]-32, p(0, y)[1]-8), str(y), fill="black", font=font(17))
    d.line((p(-1, 0), p(5, 0)), fill="black", width=2)
    d.line((p(0, -1), p(0, 9)), fill="black", width=2)
    # Clip endpoints mathematically to the plotted rectangle.
    points = []
    for x in (-1, 5):
        y = slope*x+intercept
        if -1 <= y <= 9: points.append(p(x, y))
    for y in (-1, 9):
        x = (y-intercept)/slope
        if -1 <= x <= 5: points.append(p(x, y))
    # Corner intersections may occur twice. Choose the farthest pair, rather than
    # first/last entries, which can be the same corner and collapse the line.
    from itertools import combinations
    endpoints = list(dict.fromkeys(points))
    if len(endpoints) < 2:
        raise ValueError("Line does not cross the plotting rectangle in two distinct points")
    start, end = max(combinations(endpoints, 2),
                     key=lambda pair: (pair[0][0]-pair[1][0])**2+(pair[0][1]-pair[1][1])**2)
    d.line((start, end), fill="#1565c0", width=4)
    d.text((595, p(0, 0)[1]-15), "x", fill="black", font=font())
    d.text((p(0, 0)[0]+10, 20), "y", fill="black", font=font())
    im.save(path)


def triangle(path: Path, a: int, b: int):
    im = Image.new("RGB", (640, 640), "white")
    d = ImageDraw.Draw(im)
    # Scale matches leg lengths; diagonal is the unknown hypotenuse.
    scale = 370/max(a, b)
    x, y = 135, 510
    upper, right = (x, y-a*scale), (x+b*scale, y)
    d.line((upper, (x, y), right, upper), fill="#1565c0", width=4)
    d.line(((x, y-23), (x+23, y-23), (x+23, y)), fill="black", width=2)
    d.text((x-65, (upper[1]+y)/2), str(a), fill="black", font=font(27))
    d.text(((x+right[0])/2, y+16), str(b), fill="black", font=font(27))
    d.text(((x+right[0])/2+16, (upper[1]+y)/2-30), "?", fill="black", font=font(27))
    im.save(path)


def create_demo(directory: Path) -> Path:
    path = directory / "items.jsonl"
    if path.exists():
        raise ValueError("Demo dataset already exists; use it or choose a new output directory")
    image_dir = directory / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    items = []
    params = [(1, 1, 2, 1), (2, 0, 1, 0), (1, 2, 2, 2), (2, 1, 1, 1)]
    for i, (m, b, cm, cb) in enumerate(params):
        uid = f"demo-function-{i+1:02d}"
        old, new = 2*m+b, 2*cm+cb
        choices = list(dict.fromkeys([old, new, old+1, new+2, -1]))[:4]
        choices = choices[i % 4:] + choices[:i % 4]
        images = [f"images/{uid}.png", f"images/{uid}-cf.png"]
        graph(directory/images[0], m, b)
        graph(directory/images[1], cm, cb)
        # Fraction evaluation provides an exact reference, independent of raster rendering.
        assert Fraction(cm)*2+Fraction(cb) == new
        items.append({"id": uid, "dataset": "synthetic_demo", "question":
                      "The blue straight line is shown in the coordinate system. What is y when x = 2?",
                      "choices": list(map(str, choices)), "answer": choices.index(old), "image": images[0],
                      "topic": "function", "difficulty": "easy", "image_required": True,
                      "provenance": {"type": "synthetic", "generator": "linear_graph_v1",
                                     "parameters": {"slope": m, "intercept": b}},
                      "counterfactual": {"image": images[1], "answer": choices.index(new),
                          "verification": {"status": "verified", "method": "exact_fraction_evaluation",
                              "evidence": {"x": 2, "slope": cm, "intercept": cb,
                                           "value": new, "unique_choice": True}}}})
    for i, (a, b, ca, cb) in enumerate([(3,4,6,8), (5,12,10,24), (6,8,3,4), (8,15,5,12)]):
        uid = f"demo-geometry-{i+1:02d}"
        old, new = isqrt(a*a+b*b), isqrt(ca*ca+cb*cb)
        assert old*old == a*a+b*b and new*new == ca*ca+cb*cb
        choices = list(dict.fromkeys([old, new, old+2, new+3, 99]))[:4]
        choices = choices[(i+1) % 4:] + choices[:(i+1) % 4]
        images = [f"images/{uid}.png", f"images/{uid}-cf.png"]
        triangle(directory/images[0], a, b)
        triangle(directory/images[1], ca, cb)
        items.append({"id": uid, "dataset": "synthetic_demo", "question":
                      "The diagram shows a right triangle. What is the length of the side marked '?'?",
                      "choices": list(map(str, choices)), "answer": choices.index(old), "image": images[0],
                      "topic": "plane_geometry", "difficulty": "easy", "image_required": True,
                      "provenance": {"type": "synthetic", "generator": "right_triangle_v1",
                                     "parameters": {"leg_a": a, "leg_b": b}},
                      "counterfactual": {"image": images[1], "answer": choices.index(new),
                          "verification": {"status": "verified", "method": "integer_pythagorean_check",
                              "evidence": {"leg_a": ca, "leg_b": cb, "hypotenuse": new,
                                           "squared_identity": f"{ca}^2+{cb}^2={new}^2",
                                           "unique_choice": True}}}})
    path.write_text("".join(json.dumps(x, ensure_ascii=False)+"\n" for x in items), encoding="utf-8")
    write_json(directory/"provenance.json", {"type": "synthetic_demo", "n": len(items),
        "warning": "Pipeline fixtures only. Not a public benchmark or evidence of model capability.",
        "topics": ["function", "plane_geometry"], "solid_geometry": False})
    return path

