"""Applies the opening of patch_fe.py and one of its parts: python lab_only.py <patch_fe.py> 9"""
import re, sys
s = open(sys.argv[1], encoding="utf8").read(); parts = re.split(r"(?m)^(?=# LT-)", s)
exec(parts[0] + next(p for p in parts if re.match(rf"# LT-{sys.argv[2]}\b", p)))
