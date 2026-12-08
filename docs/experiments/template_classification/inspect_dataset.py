"""Private redacted family/feature inspection; no OCR or normalization."""
import argparse
import json
from pathlib import Path
import sys
from PIL import Image, ImageFilter, ImageDraw, ImageOps


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--experiment", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    sys.path.insert(0, str(Path.cwd()))
    from vehicle_ocr.windows import create_private_directory, check_private
    for folder in (args.output.parent.parent, args.output.parent, args.output):
        if not folder.exists():
            create_private_directory(folder)
            check_private(folder)
    rows = json.loads((args.experiment/"comparison.json").read_text(encoding="utf-8"))["records"]
    sheet = Image.new("RGB",(1200,15*215),"#eee")
    d = ImageDraw.Draw(sheet)
    for index,row in enumerate(rows):
        candidate = next((c for c in row["candidates"] if c["method"]=="E"),None)
        name = candidate["id"] if candidate else "NO NORMALIZED CANDIDATE"
        d.text((5,index*215+2),row["folder"]+" / "+name,fill="black")
        for column,path in enumerate([
            args.experiment/row["folder"]/"original-display.png",
            args.experiment/row["folder"]/candidate["standardized"]["full"] if candidate else None]):
            if not path or not path.exists():
                continue
            with Image.open(path) as image:
                # Whole-frame irreversible downsample/blur for assistant inspection.
                small=ImageOps.contain(image.convert("RGB"),(140,90)).filter(ImageFilter.GaussianBlur(2.2))
                display=ImageOps.contain(small.resize(image.size),(540,190))
                sheet.paste(display,(column*600,index*215+22))
    sheet.save(args.output/"redacted-layout-sheet.png")
    print("Private redacted source/candidate sheet prepared; no new field ROIs or OCR.")


if __name__=="__main__":
    main()
