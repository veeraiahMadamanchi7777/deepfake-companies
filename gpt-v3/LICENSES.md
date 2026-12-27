# Tools and fonts

All generation and verification steps run offline with free, open-source software. This inventory covers the generation, file review and publication pipeline. Versions describe this run.

| Tool | Use | License |
|---|---|---|
| [CPython 3.12.14](https://www.python.org/) and standard library | Source checks, supplemental records, orchestration and data calculations | PSF License 2.0 |
| [ReportLab 4.4.9](https://www.reportlab.com/opensource/) | Vector PDF creation and standard PDF font metrics | BSD license |
| [XlsxWriter 3.2.9](https://xlsxwriter.readthedocs.io/) | Excel tables, formulas and print layout | BSD-2-Clause |
| [python-calamine 0.11.0](https://github.com/dimastbk/python-calamine) and [Calamine](https://github.com/tafia/calamine) | Independent Excel parser for every workbook | MIT |
| [PyMuPDF 1.26.6](https://github.com/pymupdf/PyMuPDF) and [MuPDF 1.26.11](https://mupdf.com/) | Reopen, extract text and render PDF pages | GNU AGPL v3, open-source option |
| [Pillow 13.0.0](https://python-pillow.org/) | Pilot page images and contact sheets | MIT-CMU |
| [charset-normalizer 3.5.2](https://github.com/jawah/charset_normalizer) | ReportLab dependency | MIT |
| [zlib 1.3.2](https://zlib.net/) | PDF and XLSX compression | zlib License |
| [Black](https://github.com/psf/black) | Python formatting | MIT |
| [Bash](https://www.gnu.org/software/bash/) and [GNU coreutils](https://www.gnu.org/software/coreutils/) | Batch coordination and file inspection | GPL-3.0-or-later |
| [Git 2.56.1](https://git-scm.com/) and [GitHub CLI](https://cli.github.com/) | Repository transfer and access checks | Git GPL-2.0-only, GitHub CLI MIT |

PDFs reference the standard PDF font names Helvetica, Helvetica-Bold and Times-Bold. No commercial font binaries are embedded or distributed. The open-source MuPDF renderer supplies the URW Nimbus Sans Regular and Bold and Nimbus Roman Bold substitutes. [URW Base 35](https://github.com/ArtifexSoftware/urw-base35-fonts) uses AGPL-3.0 with a font embedding exception. Other viewers may substitute different standard faces. Workbooks specify [Liberation Sans](https://github.com/liberationfonts/liberation-fonts) Regular and Bold, SIL Open Font License 1.1. Install the family locally for consistent Excel viewing. No font files are included.
