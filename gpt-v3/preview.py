from PIL import Image, ImageOps
import pymupdf as fitz
from pathlib import Path
import sys

src, output = map(Path, sys.argv[1:3])
output.mkdir(exist_ok=True, parents=True)
for folder in sorted(src.glob("co-*")):
    items = sorted(folder.glob("*.pdf"))
    grid = Image.new("RGB", (5 * 246, 3 * 319), "#b2bac0")
    for n, p in enumerate(items):
        with fitz.open(p) as doc:
            pix = doc[0].get_pixmap(matrix=fitz.Matrix(1.3, 1.3))
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            img.save(output / (p.parent.name + "-" + p.name + ".png"))
            grid.paste(
                img.resize((242, 314), Image.Resampling.LANCZOS),
                (n % 5 * 246, n // 5 * 319),
            )
    grid.save(output / (folder.name + ".jpg"), quality=92)
