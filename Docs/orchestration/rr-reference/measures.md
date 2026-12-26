# Measurements of the approved screens (light, 1440 x 900)

Taken from the artifact by program. `x y w h` in px from the top left corner of the page area, the drawer or the dialog; then font size / weight. Text is cut at 60 letters. Text colours: 17 = `--ui-text`, 75 = `--shell-text-body`, 113 = `--ui-text-muted`.
The real sidebar is 12 px wider than in the pictures, so widths that depend on the window may be up to 12 px smaller. Everything else must agree within 2 px.


## inbox-1-needs-a-decision

```
[pg]  0 0 1216 819  14/400  17
<h1> Rule radar  24 24 423 30  24/600  17
.sub What regulators published, what it touches, and what we deci  24 62 423 20  14/400  75
.btn o s Check now  1077 24 115 32  13/600  17
.kpi (box)  24 106 1168 107  14/400  17
.cd (box)  24 106 280 107  14/400  17
.eyebrow Needs a decision  41 123 246 17  11.5/600  113
.big 3  41 146 246 32  28/700  17
.sm mu Newest: 18 Dec  41 178 246 18  12.5/400  113
.cd (box)  320 106 280 107  14/400  17
.eyebrow Next date  337 123 246 17  11.5/600  113
.big 9 days  337 146 246 32  28/700  17
.sm mu 4 Jan · large, mid and small cap list  337 178 246 18  12.5/400  113
.cd (box)  616 106 280 107  14/400  17
.eyebrow Action  633 123 246 17  11.5/600  113
.big 1  633 146 246 32  28/700  17
.sm mu With a developer  633 178 246 18  12.5/400  113
.cd (box)  912 106 280 107  14/400  17
.eyebrow Published this month  929 123 246 17  11.5/600  113
.big 9  929 146 246 32  28/700  17
.sm mu SEBI circulars  929 178 246 18  12.5/400  113
.seg (box)  24 229 460 37  14/400  17
.on Needs a decision  28 233 129 29  13/600  17
<span> Action  159 233 64 29  13/500  113
<span> Dates ahead  225 233 100 29  13/500  113
<span> Everything published  327 233 153 29  13/500  113
.cd (box)  24 282 1168 213  14/400  17
<th> Title  37 291 660 32  11/600  113
<th> Source  697 291 108 32  11/600  113
<th> Published  805 291 96 32  11/600  113
<th> Touches  901 291 178 32  11/600  113
<th> Dates found  1080 291 99 32  11/600  113
<b> Common Advertisement Code for Specified SEBI Regulated Entit  47 344 422 18  13/700  17
<td> SEBI circular  697 324 108 61  13/400  17
<td> 18 Dec 2026  805 324 96 61  13/400  17
<td> Disclaimers, returns, scores  901 324 178 61  13/400  17
<td> 8 Apr 2027  1080 324 99 61  13/400  17
<b> Norms for sharing and usage of price data for educational pu  47 396 421 18  13/700  17
<td> SEBI circular  697 384 108 42  13/400  17
<td> 8 May 2026  805 384 96 42  13/400  17
<td> Stock prices  901 384 178 42  13/400  17
<td> 1 Jul 2026  1080 384 99 42  13/400  17
<td> Securities and Exchange Board of India (Mutual Funds) Regula  37 426 660 60  13/400  17
<b> Securities and Exchange Board of India (Mutual Funds) Regula  47 438 460 18  13/700  17
<td> SEBI regulation  697 426 108 60  13/400  17
<td> 10 Oct 2026  805 426 96 60  13/400  17
<td> Categories, expense ratios  901 426 178 60  13/400  17
<td> None  1080 426 99 60  13/400  17
```

## inbox-2-quiet-day (only what differs from the first screen)

```
.big 0  41 146 246 32  28/700  17
.sm mu All clear  41 178 246 18  12.5/400  113
.big 0  633 146 246 32  28/700  17
.sm mu Nothing open  633 178 246 18  12.5/400  113
.ghost Nothing needs a decision.  24 282 1168 57  13/400  113
```

## inbox-3-dates-ahead (only what differs from the first screen)

```
.seg (box)  24 106 459 37  14/400  17
<span> Needs a decision  28 110 127 29  13/500  113
<span> Action  157 110 64 29  13/500  113
.on Dates ahead  223 110 101 29  13/600  17
<span> Everything published  326 110 153 29  13/500  113
.cd (box)  24 159 1168 259  14/400  17
<th> Date  37 168 153 32  11/600  113
<th> What to do  190 168 555 32  11/600  113
<th> Comes from  744 168 221 32  11/600  113
<th> Emails  965 168 214 32  11/600  113
<b> 4 Jan 2027  47 212 68 18  13/700  17
<td> Add AMFI’s 31 December large, mid and small cap list  190 201 555 42  13/400  17
<td> Yearly list  744 201 221 42  13/400  17
<td> 4 Jan  965 201 214 42  13/400  17
<b> 1 Feb 2027  47 254 68 18  13/700  17
<td> Budget day: compare with our tax rules  190 242 555 42  13/400  17
<td> Yearly list  744 242 221 42  13/400  17
<td> 1 Feb  965 242 214 42  13/400  17
<b> 15 Feb 2027  47 296 76 18  13/700  17
<td> Advertisement code and data protection: ask the lawyer  190 284 555 42  13/400  17
<td> Yearly list  744 284 221 42  13/400  17
<td> 15 Feb  965 284 214 42  13/400  17
<b> 15 Mar 2027  47 338 77 18  13/700  17
<td> Tax rules for the new year reviewed and tested  190 326 555 42  13/400  17
<td> Yearly list  744 326 221 42  13/400  17
<td> 15 Mar  965 326 214 42  13/400  17
<b> 8 Apr 2027  47 379 67 18  13/700  17
<td> Common Advertisement Code in force  190 368 555 41  13/400  17
<td> SEBI circular, 18 Dec  744 368 221 41  13/400  17
<td> 9 Mar, 25 Mar, 5 Apr  965 368 214 41  13/400  17
```

## inbox-4-everything-published (only what differs from the first screen)

```
.seg (box)  24 106 461 37  14/400  17
<span> Needs a decision  28 110 127 29  13/500  113
<span> Action  157 110 64 29  13/500  113
<span> Dates ahead  223 110 100 29  13/500  113
.on Everything published  325 110 155 29  13/600  17
.cd (box)  24 159 1168 272  14/400  17
<th> Title  37 168 687 32  11/600  113
<th> Published  724 168 102 32  11/600  113
<th> Match  825 168 99 32  11/600  113
<th> Decision  924 168 255 32  11/600  113
<td> Common Advertisement Code for Specified SEBI Regulated Entit  37 201 687 44  13/400  17
<td> 18 Dec 2026  724 201 102 44  13/400  17
.chip k-w Emailed  835 212 65 21  12/600  180.83.9
<td> Open  924 201 255 44  13/400  17
<td> Rationalisation and harmonisation of disclosures relating to  37 245 687 44  13/400  17
<td> 15 Dec 2026  724 245 102 44  13/400  17
.chip k-w Emailed  835 256 65 21  12/600  180.83.9
<td> Not relevant  924 245 255 44  13/400  17
<td> Framework for net settlement of funds for transactions under  37 289 687 44  13/400  17
<td> 5 Nov 2026  724 289 102 44  13/400  17
.chip k-w Emailed  835 301 65 21  12/600  180.83.9
<td> Not relevant: work of the fund houses  924 289 255 44  13/400  17
<td> Introduction of Credit Risk-o-Meter as an additional disclos  37 334 687 44  13/400  17
<td> 7 Oct 2026  724 334 102 44  13/400  17
.chip k-w Emailed  835 345 65 21  12/600  180.83.9
<td> Noted  924 334 255 44  13/400  17
<td> Master Circular for Debenture Trustees  37 378 687 44  13/400  17
<td> 28 Sep 2026  724 378 102 44  13/400  17
.chip k-m No match  835 390 75 21  12/600  75
<td> None  924 378 255 44  13/400  17
```

## item-1-new

```
[drw]  0 0 600 900  14/400  17
.h2 Common Advertisement Code for Specified SEBI Regulated Entit  25 24 551 47  18/600  17
.sm mu SEBI circular · 18 Dec 2026 · 5 pages  25 71 551 18  12.5/400  113
.eyebrow Dates found in the document  25 105 551 17  11.5/600  113
.rw (box)  25 122 551 40  13.5/400  17
.bd “…shall come into force with effect from April 08, 2027.”  25 132 335 20  13.5/400  75
<b> 8 Apr 2027  507 132 69 20  13.5/700  17
.eyebrow Words that matched  25 177 551 17  11.5/600  113
<div> advertisement  25 194 551 20  14/400  17
.eyebrow Touches in our app  25 230 551 17  11.5/600  113
<div> Disclaimers, how we show returns and scores  25 247 551 20  14/400  17
.mono mu services/legal/ · content versions · text files  25 271 551 17  12/400  113
.eyebrow Usually needs  25 304 551 17  11.5/600  113
<div> A lawyer first, then text changes  25 321 551 20  14/400  17
.lnk Open the PDF  25 357 551 20  14/600  21.128.61
.btn Copy for Claude  25 398 141 40  14/600  255
.btn o Action needed  176 394 131 40  14/600  17
.btn o Noted  317 394 75 40  14/600  17
.btn o Not relevant  402 394 116 40  14/600  17
```

## item-2-copied: toast only

```
[toast]  -335 828 431 44  13.5/400  255
```

## item-3-action-needed

```
[dlg]  0 0 500 375  14/400  17
.h2 Action needed  24 24 452 23  18/600  17
.lbl Deadline  24 63 452 19  13/600  17
.inp 8 Apr 2027  24 88 452 40  14/400  17
.hint Emails go out 30, 14 and 3 days before.  24 133 452 17  12/400  113
.lbl Note  24 167 452 19  13/600  17
.inp ta Ask the lawyer whether the code covers us.  24 191 452 96  14/400  17
.btn Save  24 307 66 40  14/600  255
.btn o Cancel  100 303 81 40  14/600  17
```
