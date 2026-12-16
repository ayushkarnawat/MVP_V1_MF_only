"""Advisory visual compare of a built screen against a mockup render.
Usage: python compare_qf.py <n> <screenshot.png> [--dark]
Scales the screenshot to the mockup width, reports mean difference per horizontal band, writes diff-<n>.png.
PASS when overall mean difference <= 12 and no band > 25 (tuned loosely: the mockup has no app shell)."""
from pathlib import Path
import sys
from PIL import Image, ImageChops, ImageStat

HERE = Path(__file__).resolve().parent
n, shot = int(sys.argv[1]), Path(sys.argv[2])
ref = Image.open(HERE / f"mk-{n}{'.dark' if '--dark' in sys.argv else ''}.png").convert("RGB")
img = Image.open(shot).convert("RGB")
img = img.resize((ref.width, int(img.height * ref.width / img.width)))
h = min(ref.height, img.height)
a, b = ref.crop((0, 0, ref.width, h)), img.crop((0, 0, ref.width, h))
d = ImageChops.difference(a, b)
d.save(HERE / f"diff-{n}.png")
bands = [ImageStat.Stat(d.crop((0, y, ref.width, min(h, y + 100)))).mean for y in range(0, h, 100)]
bm = [sum(x) / 3 for x in bands]
overall = sum(bm) / len(bm)
print(f"mockup {n}: overall {overall:.1f}, worst band {max(bm):.1f}, heights ref {ref.height} built {img.height}")
print("PASS" if overall <= 12 and max(bm) <= 25 else "FAIL (see diff png; human judgement still decides)")
