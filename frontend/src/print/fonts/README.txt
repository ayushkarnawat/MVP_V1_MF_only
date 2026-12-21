Fonts for the Unifolio PDF print template (frontend/src/print/fonts).

DM Sans (Bold 700) and Manrope (variable, weights 400 to 700): Latin subset only, WOFF2.
Source: Google Fonts, fetched 19 Nov 2026 (copied from frontend/public/email/fonts).
Licence: SIL Open Font License 1.1 (https://openfontlicense.org), which allows
self-hosting and redistribution. Copyright the DM Sans Project Authors and the Manrope Project Authors.

Bundled directly with the print template so headless Chromium and print preview never contact a third party.

Manrope-{400,500,600,700}-rupee.woff2: a one-glyph subset (the rupee sign, U+20B9) of Manrope, fetched from Google Fonts
on 21 Dec 2026, SIL Open Font License 1.1. The Latin subsets above have no rupee glyph; "Unifolio Rupee" (unicode-range
U+20B9) is listed first in the print font stacks so the sign never falls back to a system font.
