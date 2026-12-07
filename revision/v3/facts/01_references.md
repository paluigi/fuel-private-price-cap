# 01 — References checked against Crossref (W0.6)

Date: 2026-12-05. Script: `uv run python -I revision/check_references.py`
(needs the network once; the records are then cached in
`revision/v3/sources/crossref/`). Report: `crossref_report.csv` in this
folder, one row per entry and field.

## Result

48 entries in `adoption/literature/references.bib`, 44 with a DOI, 17 cited
in the paper. After the corrections below: 281 field matches; one field
Crossref does not give (the last page of Maskin and Tirole, 1988); one DOI
Crossref does not hold (a repository DOI, uncited); one warning (the third
author's surname of Contín-Pilart et al., 1999).

Before the corrections 52 fields differed from the Crossref record. The
file's header said "metadata verified; volumes/pages checked against
publisher records"; that did not hold.

## Cited entries corrected

| Key | Was | Now (Crossref) |
|---|---|---|
| tappata2009 | RAND 40(3): 468–495 | 40(4): 673–687 |
| atil2014 (was atil2013) | 2013, Energy Policy 63: 1367–1376 | 2014, 65: 567–573 |
| borenstein2002 | RAND 33(2): 315–337 | 33(1): 116–139 |
| carranza2015 | JIE 83(1): 46–63 | 63(1): 152–198 |
| sen2011 | ALER 13(2): 522–547 | 532–564 |
| contin1999 | no pages | Energy Journal 20(4): 1–14 |
| pennerstorfer2020 | IER 61(2): 437–468 | 871–899 |
| rossi2016 (was rossi2015) | 2015, JMR 52(5): 669–684 | 2016, 53(3): 407–423 |
| atkinson2009 (was atkinson2008) | Economic Inquiry 47(4): 669–685 | 47(3): 568–588 |
| kim2021 (was kim2019) | 2019, OEP 71(4): 1010–1036 | 2021, 73(1): 350–370 |
| amir2006 (was amir2007) | "…Bertrand Oligopoly", IJIO 26(3): 579–594, 2008 | "…Bertrand duopoly", Games and Economic Behavior 55(1): 1–20, 2006 |
| gatsios2026 | no DOI | 10.2139/ssrn.6438081 |
| pesaran2001 | no DOI | 10.1002/jae.616 |

Unchanged and verified: bettendorf2003, zhang2020, quiguanas2025,
pellegrino2025. Ten of the seventeen cited entries carried a wrong volume,
issue or page range; in-text author-year labels change for four (Atil et
al. 2014; Rossi and Chintagunta 2016; Kim et al. 2021; Amir and Stepanova
2006).

## Entries not cited, corrected as well

eckert2004 (245–273); noel2012 (34(4): 942–954); deltas2008 (56(3):
613–628); lewis2011 (20(2): 409–449); hastings2005 (53(4): 469–492);
cabral1991 (155–165, and `@incollection`, it is a book chapter);
reinganum1979 (87(4): 851–858); chandra2011 (42(4): 681–704); noel2018
(66(3): 701–738); guren2018 (126(3): 1172–1218); manzano2011 (47(3):
346–369); jones2005 (5(4): 420–443); burton2003 (47(1): 29–54);
sjoquist2007 (27(1): 20–40); cox1972regression (187–202);
drazen1994 (was braeutigam1993, a key that named another author: QJE
109(3): 735–754, 1994). Two DOIs Crossref does not know were removed
(stiglitz1982, amiti2016).

Proper nouns in titles are protected with braces: biblatex-apa had printed
"bertrand", "dutch", "spanish", "colombia", "italian", "canada".

## Sources other than Crossref

- borenstein2002: Crossref registers the first page only (116); the last
  page, 139, was read on the author's copy of the article
  (faculty.haas.berkeley.edu/borenste/download/Rand02Gasinv.pdf, "pp.
  116–139").
- amir2006: Crossref's search returns the SSRN posting ("…Bertrand
  Oligopoly", 10.2139/ssrn.967639) and the journal article ("…Bertrand
  duopoly", 10.1016/j.geb.2005.03.004); the entry now describes the
  journal article.
- maskin1988: Crossref gives the first page (571); the range 571–599 of the
  entry is kept.

## Open points for the author

1. **Contín-Pilart, Correlje and Huerta Arribas (1999).** Crossref lists
   the third author as "Huerta", the entry as "Emilio Huerta Arribas". The
   byline of the Energy Journal article decides; the check reports the
   difference as a warning.
2. **Amir and Stepanova.** The published title says "Bertrand duopoly"; the
   paper's sentence on price leadership reads the same with either title.
3. **Gatsios, Genakos and Papadokonstantaki (2026)** is an SSRN posting.
   The entry's journal field reads "Working paper"; APA style wants the
   site or the series name. To be settled with the trimmed reference list
   of Phase 5.
4. **Entries without a DOI in Crossref:** stiglitz1982 (AER papers of 1982
   have no Crossref DOI), haucap2015 (DICE discussion paper),
   borenstein1997 (QJE 1997; Crossref's search returns only the NBER
   working paper), amiti2016 (AEJ: Macroeconomics 2020; the search returns
   the NBER working paper). None is cited.
5. **To be added in Phase 5:** Istat (2023), *Indici dei prezzi al consumo*,
   ISBN 978-88-458-2098-4 (a book: no Crossref record; to be checked on
   the ISBN), the Weekly Oil Bulletin of the European Commission, and the
   ten or so references the trimmed list will keep.
