#!/usr/bin/env python3
"""Throw-away: cut the small gold NAV-gap fixture out of the 16 Dec 2026 staging export.

Usage: python scripts/dev/make_gold_nav_gap_fixture.py <export.txt> <out.json>

Keeps six ETFs (several unit sizes, the Invesco ETF blocked on 15 Oct, the ETFs at both ends of the
15 Dec spread), every RBI anchor, their stored backing rows (window-mean NAV and ratio, exactly as
staging holds them, stale ones included), the 11/14/15 Dec NAVs and the stored 24k rates. The export
holds no personal data. The date of the last NAV before staging's gap is not in the export: every
backing row from 15 Oct onward carries that same NAV, so it is written as 9 Oct 2026 (a Friday before
the 12-14 Oct window), marked `assumed` in the file.
"""
import json
import sys

KEEP = {
    '505220c2-83c9-4fa1-8713-9bd08052a34d',  # 360 ONE
    'dd5c91d2-d47f-4121-9408-ed48401b7828',  # Nippon BeES
    '329c16d8-1c27-4e85-ad5c-a6a71f6f45b5',  # UTI
    'e47c0b46-8260-443f-a687-fb28d89b0139',  # The Wealth Company (high end on 15 Dec)
    '67f3cf9e-f58f-46c4-b8ac-44852bf7dacd',  # HDFC
    'f6173b07-ce2f-4ea2-a211-5a6e02f94f25',  # Invesco (blocked 1.53% on 15 Oct)
}


def main(src: str, out: str) -> None:
    section = None
    data = {'etfs': {}, 'anchors': [], 'rates': [],
            'last_pre_gap_nav_date': {'value': '2026-10-09', 'assumed': True}}
    for line in open(src, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('=== '):
            section = line[4:]
            continue
        if not line:
            continue
        p = line.split('|')
        if section == 'calibrations' and p[1] == '2026-12-14':
            data['calibration_2026_12_14_drift'] = p[2]
        elif section == 'backing' and p[0] in KEEP:
            data['etfs'].setdefault(p[0], {'backing': [], 'navs': {}})['backing'].append([p[1], p[6], p[7]])
        elif section == 'anchors':
            data['anchors'].append({'anchor_date': p[0], 'window_start': p[1], 'window_end': p[2],
                                    'price': p[3], 'kind': p[4]})
        elif section and section.startswith('etf navs') and p[0] in KEEP:
            data['etfs'][p[0]]['name'] = p[1]
            data['etfs'][p[0]]['navs'][p[2]] = p[3]
        elif section == 'rates':
            data['rates'].append({'date': p[0], 'purity': p[1], 'price': p[2], 'inputs': int(p[3]), 'spread_pct': p[4]})
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, indent=0, sort_keys=True)
        fh.write('\n')


if __name__ == '__main__':
    main(*sys.argv[1:3])
