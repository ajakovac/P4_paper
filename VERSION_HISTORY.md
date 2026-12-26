# Version and evidence history

| Version | Role | Scientific change |
| --- | --- | --- |
| v09r2 | Historical package; preceded the completed E1 record reported in R1 | Original checked F3 description instructions |
| v09r3 | Historical prompt clarification | Required existing F3 fields in both rule and schema descriptions; KSU unchanged |
| v09r4 | Runtime maintenance parent of v10r1 | Startup discovery, Spyder status handling, transport diagnostics, run status and offline replay; prompt/checker unchanged |
| v10r1 | Current executable and curated evidence distribution | No scientific change; adds historical archive, generated 35-row table, provenance and separate new 35-episode batching |

The checked output serialization `KS_CHECKED_V09` identifies a data contract,
not the current runtime release. It remains valid in v10r1. The runtime records
`runtime_release=v10r1` and `prompt_revision=v09r3` separately in new-run metadata.

## Evidence for prompt versions

- Every complete request in `results/paper35/sources/E1_pass2/` contains the
  v09r3 protocol text: 11 of 11 requests.
- Both complete E3 requests supplied here contain the v09r3 text.
- The earlier completed E1 pass is identified as v09r3 in submitted R1,
  Appendix B. This is a manuscript statement; original complete requests are
  not included for independent prompt recovery.
- No prompt revision is inferred for the other summary-only calls.
- The interrupted v09r2 development attempt is excluded from the 35 observations.

The complete historical v09r2/v09r3 packages are preserved in
`historical_versions/`. Their ZIP and scientific-file hashes are recorded there.
The 65 scientific files listed in the current manifest are byte-identical
to their v09r3 counterparts.
Historical results keep their original configuration and KS identifiers; they
are not relabeled as observations made using v10r1.

## R2 archive addition

`results/paper35/` now supplies the original outcome summaries, the original
available raw archives, convenience extraction, per-row evidence/metadata
coverage and the same consolidated table intended for the paper appendix.
The distribution does not claim that all 35 complete raw transcripts survive.
The missing raw coverage is 22 episodes, with saved outcome summaries retained.
