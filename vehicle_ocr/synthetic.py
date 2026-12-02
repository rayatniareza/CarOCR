"""Render explicitly synthetic cards and independent annotated ground truth."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .extraction import png_bytes
from .geometry import homography, pixels, project
from .rendering import render_text, verify_font
from .templates import TemplateRegistry


def load_cases(path):
    dataset = json.loads(Path(path).read_text(encoding="utf-8"))
    if dataset.get("scope") != "synthetic_only_not_real_card_accuracy":
        raise ValueError("Synthetic renderer accepts synthetic annotations only")
    resolved = {}
    for spec in dataset["cases"]:
        case = copy.deepcopy(resolved[spec["base"]]) if spec.get("base") else {}
        case.update({k: v for k, v in spec.items() if k != "overrides"})
        case["fields"].update(spec.get("overrides", {}))
        resolved[case["id"]] = case
    dataset["cases"] = list(resolved.values())
    return dataset


def render_case(case, registry, font_path):
    template = next(item for item in registry.templates if item["id"] == case["templateId"])
    if template["kind"] != "synthetic":
        raise ValueError("Synthetic renderer cannot use a real-card template")
    image = Image.new("RGB", tuple(template["size"]), "white")
    draw = ImageDraw.Draw(image)
    for landmark in template["alignment"]["landmarks"]:
        x, y = landmark["point"][0] * image.width, landmark["point"][1] * image.height
        draw.rectangle((x - 15, y - 15, x + 15, y + 15), fill=tuple(landmark["color"]))
    renderings = []

    def paste(text, region, font_size=38):
        x0, y0, x1, y1 = pixels(region, image.size)
        if text:
            rendered, evidence = render_text(text, (x1 - x0, y1 - y0), font_path, font_size)
            image.paste(rendered, (x0, y0))
            renderings.append(evidence)

    for anchor in template["anchors"]:
        paste("UNSUPPORTED" if case["capture"] == "unsupported" else anchor["text"], anchor["region"], 54)
    for key, spec in template["fields"].items():
        label = "WRONG" if case["capture"] == "wrong_label" and key == "color" else spec["label"]
        paste(label, spec["labelRegion"])
        paste(case["fields"].get(key, {}).get("raw", ""), spec["region"])
    # A visible warning outside all field/anchor regions prevents confusion with
    # an official document. It never contains expected identifier values.
    paste("SYNTHETIC TEST ONLY", [.2, .92, .8, .96], 26)
    transform = None
    if case["capture"] == "rotate90":
        image = image.rotate(90, expand=True)
    elif case["capture"] == "perspective":
        width, height = image.size
        original = [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]]
        distorted = [[65, 45], [width - 85, 15], [width - 25, height - 55], [25, height - 15]]
        inverse = homography(distorted, original)
        transform = homography(original, distorted)
        image = image.transform(image.size, Image.Transform.PERSPECTIVE, inverse,
                                Image.Resampling.BICUBIC, fillcolor="white")
    elif case["capture"] == "low_quality":
        image = ImageEnhance.Contrast(image.filter(ImageFilter.GaussianBlur(3))).enhance(0.08)
    annotations = copy.deepcopy(case)
    annotations["rendering"] = {"fontSha256": hashlib.sha256(Path(font_path).read_bytes()).hexdigest(),
                                "backends": sorted({r["backend"] for r in renderings}),
                                "persianShaping": [r for r in renderings if r.get("rtl")],
                                "coordinateFrame": "submitted_image_pixels"}
    for key, field in annotations["fields"].items():
        field["normalizedRegion"] = template["fields"][key]["region"]
        box = pixels(field["normalizedRegion"], template["size"])
        x0, y0, x1, y1 = box
        polygon = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
        if transform:
            polygon = [project(transform, point) for point in polygon]
        if case["capture"] == "rotate90":
            polygon = [[y, template["size"][0] - x] for x, y in polygon]
        field["sourcePolygon"] = polygon
        field["visibility"] = "absent" if field["canonical"] is None else "legible"
    return png_bytes(image), annotations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", default="tests/fixtures/synthetic/annotations.json")
    parser.add_argument("--templates", default="vehicle_ocr/templates/synthetic-v1.json")
    parser.add_argument("--font", required=True, help="Local Persian-capable TrueType font")
    parser.add_argument("--output", required=True, help="Directory for synthetic PNGs and resolved annotations")
    args = parser.parse_args()
    verify_font(args.font)
    registry = TemplateRegistry(args.templates)
    dataset = load_cases(args.annotations)
    output = Path(args.output)
    output.mkdir(parents=False, exist_ok=True)
    for case in dataset["cases"]:
        image, annotation = render_case(case, registry, args.font)
        path = output / (case["id"] + ".png")
        if path.exists():
            raise ValueError("Refusing to overwrite an existing rendered fixture")
        with path.open("xb") as handle:
            handle.write(image)
        case.update(annotation)
        case["image"] = path.name
    annotation_path = output / "annotations.json"
    if annotation_path.exists():
        raise ValueError("Refusing to overwrite existing annotations")
    with annotation_path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(dataset, ensure_ascii=False, indent=2))
    print(f"Rendered {len(dataset['cases'])} synthetic cases; not real-card evidence")


if __name__ == "__main__":
    main()
