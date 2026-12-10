"""Extract the rendered gold/property plan frames; run with the backend venv."""
import argparse
from html import escape
import json
from pathlib import Path
import re

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
PAGE = ROOT.parents[1] / 'gold-real-estate/plan/2026-11-21-gold-real-estate-plan.html'
CONTAINERS = ('mk-gold', 'mk-estate', 'mk-shared', 'v2mocks', 'mk-w')
OUT_OF_PROGRAM = frozenset({'G15', 'S6', 'S7'})


def styles(source: str) -> str:
    return '\n'.join(re.findall(r'<style[^>]*>([\s\S]*?)</style>', source, re.I))


def slug(caption: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', caption.lower()).strip('-')[:80].rstrip('-') or 'state'


def state_key(row):
    match = re.fullmatch(r'([A-Z]+)(\d+)([a-z]?)', row['set'])
    if match is None:
        raise ValueError('Unexpected mockup ID: ' + row['set'])
    return match[1], int(match[2]), match[3], row.get('state', 1)


def capture_states(source: Path) -> list[dict]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(viewport={'width': 1440, 'height': 810}, color_scheme='light')
            page.route('**/*', lambda route: route.continue_() if route.request.url.startswith('file:') else route.abort())
            page.goto(source.resolve(strict=True).as_uri(), wait_until='load')
            page.wait_for_function('(ids) => ids.every(id => document.getElementById(id)?.querySelector(".mock"))', arg=list(CONTAINERS))
            return page.evaluate('''(ids) => {
                const clean = el => {
                    if (!el) return '';
                    const clone = el.cloneNode(true);
                    clone.querySelectorAll('script').forEach(script => script.remove());
                    return clone.outerHTML;
                };
                return ids.flatMap(id => Array.from(document.querySelectorAll('#' + id + ' .mock')).map(mock => {
                    const previous = mock.previousElementSibling;
                    const note = previous?.classList.contains('mocknote') ? previous : null;
                    const head = note ? note.previousElementSibling : previous;
                    if (!head?.classList.contains('mockhead')) throw new Error('Frame has no heading');
                    const next = mock.nextElementSibling;
                    const notes = next?.classList.contains('mock-annot') ? next : null;
                    return {
                        set: head.querySelector('.id').textContent.trim(),
                        label: head.querySelector('h3').textContent.trim(),
                        caption: note?.textContent.trim() || '',
                        narrow: mock.classList.contains('narrow'),
                        _container: id, _head: clean(head), _note: clean(note),
                        _mock: clean(mock), _notes: clean(notes)
                    };
                }));
            }''', list(CONTAINERS))
        finally:
            browser.close()


def extract(source: Path = PAGE, output: Path = ROOT) -> list[dict]:
    frames = capture_states(source)
    output.mkdir(parents=True, exist_ok=True)
    (output / '_plan.css').write_text(styles(source.read_text(encoding='utf-8')), encoding='utf-8', newline='\n')
    counts = {}
    manifest = []
    # A reworded caption changes the slug: remove stale state files (and their renders) so none is orphaned.
    for sid in {f['set'] for f in frames}:
        for stale in (output / sid).glob('[0-9][0-9]-*'):
            stale.unlink()
    for frame in sorted(frames, key=state_key):
        sid = frame['set']
        counts[sid] = counts.get(sid, 0) + 1
        state = counts[sid]
        filename = f"{sid}/{state:02d}-{slug(frame['caption'] or frame['label'])}.html"
        row = {key: frame[key] for key in ('set', 'label', 'caption', 'narrow')}
        row.update(state=state, file=filename, in_program=sid not in OUT_OF_PROGRAM)
        doc = ('<!doctype html><html lang="en" data-theme="light" data-app="light"><head>'
               '<meta charset="utf-8"><meta name="viewport" content="width=1440">'
               f'<title>{escape(sid + " " + frame["label"])}</title>'
               '<link rel="stylesheet" href="../_plan.css">'
               '<style>body{margin:0;padding:16px}</style></head><body>'
               f'<div id="{frame["_container"]}" class="mkroot">'
               + frame['_head'] + frame['_note'] + frame['_mock'] + frame['_notes']
               + '</div></body></html>\n')
        target = output / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc, encoding='utf-8', newline='\n')
        manifest.append(row)
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT)
    args = parser.parse_args()
    rows = extract(output=args.output)
    print(f'{len(rows)} states; {sum(row["in_program"] for row in rows)} in program')


if __name__ == '__main__':
    main()
