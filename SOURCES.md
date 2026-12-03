# Input sources and reuse terms

## UCL self-paced reading

Frank, Fernandez Monsalve, Thompson, and Vigliocco (2013), *Reading time data for evaluating broad-coverage models of English sentence processing*. [Publisher article and electronic supplement](https://link.springer.com/article/10.3758/s13428-012-0313-y).

The article makes the data available for model evaluation. The article's rights section links to reprint and permission requests, and the supplement README describes the files and their use. The [author's data archive](https://cls.ru.nl/~sfrank/readingdata/Data.zip) contains byte-identical copies of the two self-paced reading files and a descriptive README. These sources provided no verified redistribution terms for those files, so the archive leaves those files and the copied word text out. The [one-time setup](README.md#quick-start-reproduce-the-revision) verifies the publisher ZIP before extracting the reading-time table, participant metadata, and source README. It restores the displayed-word table and word-bearing predictors locally and verifies their original hashes. The project distributes the fitted numerical predictors keyed by sentence and position, the scientific code, and the reference results.

The frequency-sensitivity code and reference ZIP contains the original analysis code, provenance, and results. Setup combines it with the verified publisher files and reconstructed predictors to make the local analysis ZIP used by Notebook 09 and the separate frequency comparison.

## Natural Stories

The [Natural Stories notice](notebooks/revision_support/reading_three_tests/data/naturalstories/NOTICE.md) credits the corpus authors, records the upstream commit and relocated dependency parse, and links the bundled upstream CC BY-NC-SA 4.0 license. It applies to the four files listed there. See also the [three-test input index](notebooks/revision_support/reading_three_tests/SOURCES.md).

## ERP CORE

The [vertical-blink analysis](notebooks/revision_support/vertical_blink/README.md#input-provenance-and-terms) identifies the supplied score tables, diagnostics, bootstrap and trial selections, and recording-integrity records. The standard run checks these data products. Rebuilding scores from the EEG requires separately acquiring the original recordings or the verified NEMAR mirror.
