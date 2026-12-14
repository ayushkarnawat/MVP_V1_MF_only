from pathlib import Path
import subprocess
import sys
import unittest

from packet_ref import render_state


class PacketReferenceTests(unittest.TestCase):
    def test_cli_prints_utf8_states_in_order_and_accepts_stem(self):
        command = [sys.executable, "-B", str(Path(__file__).with_name("packet_ref.py")), "S2"]
        result = subprocess.run(command, capture_output=True, check=True,
                                text=True, encoding="utf-8")
        output = result.stdout
        headings = ["S2 1: a. Results in groups", "S2 2: b. No results",
                    "S2 3: c. Only fund not held"]
        positions = [output.index(heading) for heading in headings]
        self.assertEqual(positions, sorted(positions))
        result = subprocess.run(command + ["01-a-results-in-groups"],
                                capture_output=True, check=True, text=True, encoding="utf-8")
        self.assertEqual(result.stdout.rstrip(),
                         render_state("S2", 1).rstrip())

    def test_s2_state_one_has_exact_drawing_strings_only(self):
        output = render_state("S2", 1)
        strings = output.split("Strings:\n", 1)[1].split("\n\nElements:", 1)[0]
        self.assertEqual(strings.splitlines(), [
            "meri", "×", "Your funds", "ME", "Meridian Flexi Cap Fund",
            "Direct · Flexi Cap · held by Ravi", "You hold this", "All funds",
            "ME", "Meridian Large Cap Fund",
            "Direct · Large Cap · Meridian Mutual Fund", "open", "ME",
            "Meridian Midcap Opportunities", "Direct · Mid Cap · Meridian Mutual Fund",
            "open", "ME", "Meridian Tax Saver (ELSS)",
            "Direct · ELSS · Meridian Mutual Fund", "open", "⌄", "See all 9 results",
            "expand", "Ask", "M", "Ask Mira about “meri”", "soon",
            "↑↓ move", "Enter open", "Esc close",
        ])
        for text in ("zzq", "No funds match “zzq”.",
                     "Try the fund house name, the fund name, or an ISIN such as INF…",
                     "Ask Mira about “zzq”"):
            self.assertNotIn(text, output)
        self.assertIn("div.m-sbox.focus.nw | min-width:100%; padding:8px 11px; "
                      "font-size:11px; position:relative", output)
        self.assertIn("span.m-sic |", output)

    def test_script_and_style_content_are_excluded(self):
        output = render_state("S24", "01-sip-and-lumpsum-calculator")
        self.assertIn("What if I had invested?", output)
        self.assertIn("₹5,000", output)
        for text in ("/*c24*/", "function rng", "document.getElementById", "body{margin"):
            self.assertNotIn(text, output)

    def test_notes_are_printed_in_full(self):
        self.assertEqual(render_state("S3", 1).split("Notes:\n", 1)[1],
            "1. Explainer. One SEBI definition in plain words with its source and date, "
            "from the content file (Q7).\n"
            "2. Filters and sort. Fund house, cost and size dropdowns, chips for what is on, "
            "and an optional “Hide funds I hold” (Q5).\n"
            "3. Table. Same cells as the app: logo, name, percentages, ring. The held badge, "
            "the “Limited data” chip and “Under 3 years” show how rows with missing data read "
            "(Q8). A dash is shown for a missing figure, never a zero. "
            "Risk labels exist for equity only.")


if __name__ == "__main__":
    unittest.main()
