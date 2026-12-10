"""Run with the backend venv: python -m unittest discover -s Docs/orchestration/gre-mockups."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import extract_gre
import packet_ref_gre


class ExtractGreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.rows = extract_gre.extract(output=cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_manifest_has_56_rows_and_unique_ids(self):
        # The page has 57 frames: G1b is an additional gold dashboard.
        self.assertEqual(len(self.rows), 57)
        self.assertEqual(len({(r['set'], r['state']) for r in self.rows}), 57)
        self.assertEqual(len({r['file'] for r in self.rows}), 57)
        self.assertEqual(json.loads((self.root / 'manifest.json').read_text(encoding='utf-8')), self.rows)
        self.assertTrue(all(r['state'] == 1 for r in self.rows))
        self.assertTrue(all(set(r) == {'set', 'state', 'label', 'caption', 'file', 'narrow', 'in_program'} for r in self.rows))

    def test_in_program_false_only_for_G15_S6_S7(self):
        self.assertEqual({r['set'] for r in self.rows if not r['in_program']}, {'G15', 'S6', 'S7'})

    def test_state_html_has_no_script_tags(self):
        for row in self.rows:
            text = (self.root / row['file']).read_text(encoding='utf-8')
            self.assertNotRegex(text.lower(), r'<script\b')
            self.assertIn('href="../_plan.css"', text)
        source = extract_gre.PAGE.read_text(encoding='utf-8')
        self.assertEqual((self.root / '_plan.css').read_text(encoding='utf-8'), extract_gre.styles(source))

    def test_narrow_flag_matches_plan_source(self):
        frames = extract_gre.capture_states(extract_gre.PAGE)
        self.assertEqual({r['set']: r['narrow'] for r in self.rows},
                         {f['set']: f['narrow'] for f in frames})
        # Source markers take precedence over the handoff's abbreviated list.
        flags = {r['set']: r['narrow'] for r in self.rows}
        for key in ('V1', 'V2', 'V4', 'W2', 'W4', 'W5', 'W8'):
            self.assertTrue(flags[key], key)
        for key in ('V3', 'W6'):
            self.assertFalse(flags[key], key)

    def test_every_state_keeps_its_numbered_notes(self):
        frames = extract_gre.capture_states(extract_gre.PAGE)
        for frame in frames:
            row = next(r for r in self.rows if r['set'] == frame['set'])
            text = (self.root / row['file']).read_text(encoding='utf-8')
            self.assertTrue(frame['_notes'], frame['set'])
            self.assertIn(frame['_notes'], text)
            parser = packet_ref_gre.MockupParser()
            parser.feed(frame['_notes'])
            annotation = next(n for n in parser.root.walk() if 'mock-annot' in n.classes)
            expected = []
            for i, item in enumerate(annotation.children, 1):
                if isinstance(item, packet_ref_gre.Element):
                    content = next(n for n in item.children if isinstance(n, packet_ref_gre.Element) and n.tag == 'span')
                    expected.append(str(len(expected) + 1) + '. ' + packet_ref_gre.collapse(''.join(content.text_nodes())))
            with patch.object(packet_ref_gre, 'ROOT', self.root):
                actual = packet_ref_gre.render_state(row['set'], row['state']).split('Notes:\n', 1)[1]
            self.assertEqual(actual.splitlines(), expected)

    def test_extract_is_deterministic_two_runs_equal(self):
        before = {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        extract_gre.extract(output=self.root)
        after = {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_packet_ref_prints_strings_elements_notes_for_G1(self):
        output = io.StringIO()
        with patch.object(packet_ref_gre, 'ROOT', self.root), patch.object(sys, 'argv', ['packet_ref_gre.py', 'G1']), contextlib.redirect_stdout(output):
            packet_ref_gre.main()
        text = output.getvalue()
        self.assertIn('G1 1: Gold dashboard, family combined', text)
        self.assertIn('Strings:\n', text)
        self.assertIn('Total gold value', text)
        self.assertIn('Elements:\n', text)
        self.assertIn('div.mock', text)
        self.assertIn('Notes:\n1.', text)
        self.assertIn('\n5.', text)
        self.assertNotIn('Mockup G1', text.split('Strings:\n', 1)[1].split('\n\nElements:', 1)[0])


if __name__ == '__main__':
    unittest.main()
