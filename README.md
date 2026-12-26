# P4 Envelope v10r1

This package contains the executable envelope and the saved evidence for the
35 episode executions reported in the paper. It adds a code-generated results
table, source links, historical version snapshots and provenance for new runs.

**Start with [the 35-episode table](results/paper35/PAPER35_RESULTS.md).**
It is also supplied as [PDF](results/paper35/PAPER35_RESULTS.pdf),
[CSV](results/paper35/PAPER35_RESULTS.csv),
[JSON](results/paper35/PAPER35_RESULTS.json), and
[appendix LaTeX](results/paper35/PAPER35_APPENDIX.tex).

| Reported pass | Episodes | Accepted solutions | Rejected responses | Confirmed no local solution |
| --- | ---: | ---: | ---: | ---: |
| Earlier E1 | 11 | 10 | 0 | 1 |
| Second E1 | 11 | 9 | 1 | 1 |
| E2 | 7 | 2 | 1 | 4 |
| E3 | 6 | 4 | 1 | 1 |
| Total | 35 | 25 | 3 | 7 |

These are episode executions, not 35 independent problems. Tasks recur with
different KS states or permissions. E1 and E3 propagate state within a pass.
A rejected response is distinct from a confirmed no-local-solution response.
The table is regenerated from saved data, not from hard-coded expected answers.

## The historical records

[results/paper35/](results/paper35/) contains outcome summaries for all 35
episodes, complete raw archives for all 11 episodes of the second E1 pass and
the last two E3 episodes, their original ZIPs, a source hash manifest and an
episode index. The other 22 entries have summary-level evidence; their original
complete raw records are not included. Missing model/client metadata remain
unspecified. Existing current profile settings are never substituted for them.

The three rejections remain in the archive and table:

- E1, second pass, `T6_post`: a false no-local-solution claim; replay found a route.
- E2T3: the proposed F3 route was unsupported by the reference streams.
- E3T4: the reusable description failed admission, despite matching solution steps.

The complete 13 raw records can be replayed offline. Summaries are not presented
as raw responses or counted as replayable calls. No new LLM calls were made
when assembling this release. See [the archive guide](results/paper35/README.md).

## Start in Spyder or a terminal

Extract the whole ZIP into a **new folder**. Python 3.10 or later is required.
Restart the Spyder kernel if an older envelope has already been imported.
Run the Python scripts in the main folder:

```text
CHECK_PACKAGE.py          check release integrity
RUN_TESTS.py              run the offline test suite
BUILD_PAPER_RESULTS.py    regenerate the historical 35-row table; no model call
CHECK_PAPER_ARCHIVE.py    verify sources/table and replay the 13 raw records
START_ENVELOPE.py         interactive menu
```

Menu `T` rebuilds the historical table, `A` checks its archive, and `P` starts
a **new** sequence of two E1 passes, E2 and E3. Model selection is not required
for offline table or archive operations. The existing E1/E2/E3 launchers remain.

## New live experiments

Live experiments require an installed, authenticated Codex CLI and access to
the explicitly selected model. Use menu `C` or `CONFIGURE_CODEX.py` to select
the executable if Spyder cannot find it. `P4_CODEX_PATH` can also provide the
full executable path. The program can refresh its process PATH from standard
Windows npm locations and registry paths; it does not edit the registry.

Use the health check before a new curriculum. A 401 response is an authentication
failure, not a KSU decision. Authenticate the installed CLI in a terminal and
rerun `RUN_HEALTH.py`. The program never substitutes a model silently. The
PAPER/LEGACY model names are historical requested identifiers; current provider
availability and resolved weights are not guaranteed. LEGACY changes reasoning
effort, not provider weights.

```text
python START_ENVELOPE.py
python RUN_E1.py
python RUN_E2.py
python RUN_E3.py
python RUN_PAPER35.py
python run_envelope.py --model YOUR_MODEL paper35
python runner/run_envelope.py --model YOUR_MODEL experiment --id E3
```

`RUN_PAPER35.py` explicitly requests two new E1 passes, one E2 pass and one E3
pass: 35 planned invocations. Each pass starts at its declared initial KS.
Within each pass, the original stop/state policy remains: E1/E3 stop on an
uncontained rejection; E2 uses fixed-state controls. The batch proceeds to the
next independent pass after a scientific rejection, but stops on a transport
failure. Thus fewer than 35 calls may be attempted. Every planned episode
still has a table row, with unattempted episodes labeled **Not attempted**.
A started request without a completed result is labeled **Incomplete record**
(I), including an interruption before a KSU decision could be saved.
No expected answer, repaired response or prepared later checkpoint replaces
a failure. There are no envelope automatic retries.

New results go to `runs/V10R1_.../`, including per-call requests, responses,
KS states, checks and metadata. Each curriculum has `RUN_PROVENANCE.json`,
`RUN_STATUS.json` and `EPISODE_RESULTS.{md,csv,json,tex}`. A new 35-episode
batch has its consolidated table and `BATCH_MANIFEST.json`/`BATCH_STATUS.json`
in the batch folder. New records never overwrite `results/paper35/`.

Spyder/IPython launchers return normally and expose `EXIT_CODE`. Terminal
launchers return process exit codes:

| Code | Meaning |
| --- | --- |
| 0 | Completed under the episode policy; inspect individual decisions. |
| 1 | Unexpected Python/internal error. |
| 2 | Package/configuration/selection problem. |
| 4 | Scientific KSU rejection outside a contained control case. |
| 5 | Client, authentication, provider, JSON or transport-protocol failure. |
| 130 | User interrupted the run. |

## Version relationship

**v10r1 is an archive/reporting and runtime release, not the version label of
the historical observations.** The scientific prompt is still v09r3 and the
checked serialization remains `KS_CHECKED_V09`. The KSU, P0, tasks, controls,
schemas and model profiles are unchanged from v09r3. New executions explicitly
record the runtime release and prompt revision separately.

[historical_versions/](historical_versions/) contains the complete v09r2 and
v09r3 packages, with SHA-256 identities. The v09r3 F3 clarification required
fields in both rule and schema descriptions; it did not change KSU. All 13
saved complete requests in the paper archive contain that clarification.
R1 also reports v09r3 for the earlier completed E1 pass, but its complete
requests are unavailable here. The other summary-only calls are not assigned
a prompt revision by inference. The interrupted v09r2 development attempt is
not one of the 35 reported episodes. See [VERSION_HISTORY.md](VERSION_HISTORY.md).

## Appendix and repository publication

Place `PAPER35_APPENDIX.tex` at the end of the manuscript's appendix, before
the bibliography. It requires `longtable` and `hyperref`; it is generated from
the same rows as the archived Markdown/CSV/JSON table. The supplied PDF previews
that LaTeX fragment. The caption links to the repository copy of the same table.

This folder is ready to copy to the GitHub repository root. **It has not been
uploaded by this release-building session.** The generated public links target
`ajakovac/P4_paper` on `main` and become available after upload. The package
contains all linked results locally now. For a permanent paper link, publish
a release/tag or commit, set `repository_ref` in
`results/paper35/ARCHIVE_MANIFEST.json` to that fixed ref, regenerate the table,
and refresh the release hash manifest using `tools/update_release_hashes.py`.
Retain the historical ZIPs and their identities.

Git attributes preserve scientific and archived source bytes on Windows and
Unix. New uncurated run folders are ignored by Git; the curated `results/`
folder is included. `V10_SHA256.json` checks the release files, while
`SCIENTIFIC_SHA256.json` independently checks the unchanged scientific files.
The included Actions workflow checks integrity, tests and archived replay on
Linux and Windows; local results and limits are stated in `VALIDATION.txt`.
