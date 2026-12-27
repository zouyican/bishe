"""A small template-based diagnostic set, not independent public-benchmark samples."""
from __future__ import annotations

import json
from math import isqrt
from pathlib import Path

from PIL import Image, ImageDraw

from .fixtures import font, graph, triangle
from .schema import load_dataset
from .storage import write_json


def cuboid(path: Path, width: int, depth: int, height: int):
    im = Image.new("RGB", (640, 640), "white")
    draw = ImageDraw.Draw(im)
    # Diagrammatic projection; explicit edge labels, not pixel lengths, define dimensions.
    origin, x, y, z = (130, 470), (300, 0), (105, -100), (0, -240)
    def point(i, j, k):
        return (origin[0]+i*x[0]+j*y[0]+k*z[0],
                origin[1]+i*x[1]+j*y[1]+k*z[1])
    for i in (0, 1):
        for j in (0, 1):
            draw.line((point(i,j,0), point(i,j,1)), fill="#1565c0", width=3)
    for k in (0, 1):
        for j in (0, 1):
            draw.line((point(0,j,k), point(1,j,k)), fill="#1565c0", width=3)
        for i in (0, 1):
            draw.line((point(i,0,k), point(i,1,k)), fill="#1565c0", width=3)
    draw.text((270, 490), str(width), fill="black", font=font(28))
    draw.text((495, 418), str(depth), fill="black", font=font(28))
    draw.text((80, 340), str(height), fill="black", font=font(28))
    draw.text((155, 60), "Rectangular prism", fill="black", font=font(24))
    im.save(path)


def choices_for(old: int, new: int, index: int) -> list[str]:
    candidates = list(dict.fromkeys([old, new, max(0,old-1), new+1, old+2, new+3]))
    next_value = max(old,new)+4
    while len(candidates) < 4:
        if next_value not in candidates:
            candidates.append(next_value)
        next_value += 1
    values = candidates[:4]
    # Each topic's eight originals have two correct answers in each letter position.
    values = values[-(index % 4):]+values[:-(index % 4)] if index % 4 else values
    return list(map(str, values))


def create_exploration(directory: Path) -> Path:
    path = directory/"items.jsonl"
    if directory.exists() and any(directory.iterdir()):
        raise ValueError("Exploration dataset output must be empty")
    (directory/"images").mkdir(parents=True, exist_ok=True)
    items = []

    def add(topic, i, question, old, new, parameters, changed, renderer, method):
        if old == new:
            raise ValueError("Counterfactual must change reference answer")
        uid = f"explore-{topic}-{i+1:02d}"
        original_image, changed_image = f"images/{uid}.png", f"images/{uid}-cf.png"
        renderer(directory/original_image, **parameters)
        renderer(directory/changed_image, **changed)
        choices = choices_for(old, new, i)
        items.append({
            "id":uid, "dataset":"synthetic_exploration_v1", "question":question,
            "choices":choices, "answer":choices.index(str(old)), "image":original_image,
            "topic":topic, "difficulty":"easy", "image_required":True,
            "provenance":{"type":"synthetic", "generator":topic+"_v1",
                          "template_family":topic, "parameters":parameters,
                          "reference_calculation":old},
            "counterfactual":{"image":changed_image, "answer":choices.index(str(new)),
                "verification":{"status":"verified", "method":method,
                    "evidence":{"parameters":changed, "value":new, "old_value":old,
                        "unique_choice":choices.count(str(new)) == 1,
                        "question_and_choices_unchanged":True}}}})

    for i,(m,b,cm,cb,x) in enumerate([
        (1,0,2,0,1), (1,1,2,1,2), (2,0,1,0,3), (1,2,2,2,2),
        (2,1,1,1,1), (1,3,2,3,2), (2,2,1,2,3), (2,3,1,3,1)]):
        add("function",i,
            f"The blue straight line is shown in the coordinate system. What is y when x = {x}?",
            m*x+b,cm*x+cb,{"slope":m,"intercept":b},{"slope":cm,"intercept":cb},
            graph,"exact_integer_linear_evaluation")
        items[-1]["provenance"]["evaluation_x"] = x
        items[-1]["counterfactual"]["verification"]["evidence"]["x"] = x

    triples = [(3,4),(5,12),(8,15),(7,24),(9,12),(12,16),(15,20),(20,21)]
    changed_triples = [(6,8),(10,24),(16,30),(14,48),(12,16),(15,20),(18,24),(40,42)]
    for i,((a,b),(ca,cb)) in enumerate(zip(triples,changed_triples)):
        old,new = isqrt(a*a+b*b),isqrt(ca*ca+cb*cb)
        if old*old != a*a+b*b or new*new != ca*ca+cb*cb:
            raise ValueError("Not an integer Pythagorean triple")
        add("plane_geometry",i,
            "The diagram shows a right triangle. What is the length of the side marked '?'?",
            old,new,{"a":a,"b":b},{"a":ca,"b":cb},triangle,"exact_integer_pythagorean_identity")

    dimensions = [(2,3,4),(3,4,5),(2,5,6),(4,3,7),(5,2,8),(3,5,4),(6,2,3),(4,5,6)]
    for i,(w,d,h) in enumerate(dimensions):
        # One explicitly labeled dimension changes; the requested quantity remains volume.
        add("solid_geometry",i,
            "The diagram shows a rectangular prism. Its three edge lengths are labeled. What is its volume?",
            w*d*h,(w+1)*d*h,{"width":w,"depth":d,"height":h},
            {"width":w+1,"depth":d,"height":h},cuboid,"exact_integer_cuboid_volume")
    path.write_text("".join(json.dumps(t,ensure_ascii=False)+"\n" for t in items),encoding="utf-8")
    load_dataset(path)
    write_json(directory/"provenance.json",{
        "type":"synthetic_exploration","n":24,"topics":{"function":8,"plane_geometry":8,"solid_geometry":8},
        "language":"English","difficulty":"easy","n_template_families":3,
        "warning":"Template-based convenience diagnostic set. Related items are not independent benchmark evidence.",
        "counterfactual_policy":"Same question and choices; change image-carried parameters only; exact integer reference.",
        "independent_model_review_performed":False})
    return path

