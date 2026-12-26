# Saved evidence for the 35 reported episodes

Open [PAPER35_RESULTS.md](PAPER35_RESULTS.md) for all 35 rows and links to their
source summaries or raw directories. Equivalent outputs are supplied in CSV,
JSON, LaTeX and PDF. Run `BUILD_PAPER_RESULTS.py` from the package root to
regenerate the table without Codex; `--check` verifies it without writing.
`--pdf` additionally compiles the table using an installed pdfLaTeX.

## Source coverage

| Directory | Reported episodes | Complete raw records |
| --- | ---: | ---: |
| [sources/E1_pass1](sources/E1_pass1/) | 11 | 0 |
| [sources/E1_pass2](sources/E1_pass2/) | 11 | 11 |
| [sources/E2](sources/E2/) | 7 | 0 |
| [sources/E3](sources/E3/) | 6 | 2 |

The last two E3 records are `E3T3_post` and `E3T4`. A complete raw record includes
the response, original prompt, visible KS, task, KSU decision, resulting KS and
the available client/model metadata. The `original_archives/` folder preserves
the uploaded ZIP bytes. `SOURCE_SHA256.json` lists the preserved file hashes.
Extracted convenience copies also retain their original bytes.

The JSON summaries and readable summaries cover all 35 observations. For 22
entries, only summary-level evidence was supplied; their complete original
raw records cannot be replayed here. This limitation is recorded per row.
If the original run folders are recovered, archive them without replacing
existing evidence and update `ARCHIVE_MANIFEST.json`/`SOURCE_SHA256.json` only
after matching the pass, episode, outcome and KS hashes. Never substitute
fresh LLM executions for missing historical observations.

## What the checks establish

The builder checks source hashes, pass coverage/order, summary agreement,
state-chain continuity and agreement with raw response/result files wherever
available. It does not infer a provider snapshot or missing generation settings.
The requested model, effort and client version in saved raw records are exposed
in the JSON/CSV files. The earlier E1 prompt revision is identified as a statement
from submitted R1, rather than as metadata recovered from original requests.

Run `CHECK_PAPER_ARCHIVE.py` to replay the 13 raw records under the unchanged
checker and compare decisions, reasons, admitted elements and KS hashes/text.
This makes no provider request. A summary-only entry is not counted as replayed.

The table distinguishes accepted solutions, rejected responses and externally
confirmed no-local-solution responses. It is not a success-rate benchmark.
It counts executions; task instances recur, episode permissions differ, and
the KS develops during E1 and E3. The two E1 post-tests have different recorded
outcomes, and the E3T4 whole-response rejection is retained even though its
binding and solution steps matched replay.

## Appendix insertion

Add `\usepackage{longtable}` if the manuscript class does not already load it.
Copy the contents of `PAPER35_APPENDIX.tex` to the end of the appendix, or put
that file beside the main manuscript and use `\input{PAPER35_APPENDIX.tex}`.
Do not add another `\appendix` command. The generated caption includes the
non-independence qualification and a link to this same archived table.

Public GitHub links are prepared for publication, not evidence that an upload
has already occurred. The root README explains how to set a permanent ref.
