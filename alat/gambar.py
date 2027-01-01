"""Mengubah tangkapan layar PNG menjadi WebP dua ukuran: python3 alat/gambar.py <folder png>"""
import sys
from pathlib import Path
from PIL import Image
tujuan = Path(__file__).parent.parent / "aset/rakit"
for p in sorted(Path(sys.argv[1]).glob("*.png")):
    g = Image.open(p).convert("RGB")
    for l in (480, 720): g.resize((l, round(g.height * l / g.width)), Image.LANCZOS).save(tujuan / f"{p.stem}-{l}.webp", quality=84, method=6)
