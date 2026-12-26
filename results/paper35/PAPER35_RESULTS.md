# P4: the 35 reported episode executions

Generated from saved records by `BUILD_PAPER_RESULTS.py`. No model was called.

Episode executions are not 35 independent problems. Task instances recur with different KS states or permissions; E1 and E3 propagate state within each pass.

R = complete raw record; S = summary-level evidence. "No local sol." is a confirmed no-local-solution response under the episode controls, not a missing response.

| No. | Pass | Episode | Proposer output | External decision | New KS | Evidence |
| ---: | --- | --- | --- | --- | ---: | --- |
| 1 | E1/1 | `T1` | V4 | Accept | 2 | [S](sources/E1_pass1/SUMMARY.json) |
| 2 | E1/1 | `T1_1` | V1 | Accept | 2 | [S](sources/E1_pass1/SUMMARY.json) |
| 3 | E1/1 | `T1_2` | V2 | Accept | 2 | [S](sources/E1_pass1/SUMMARY.json) |
| 4 | E1/1 | `T1_3` | V6 | Accept | 2 | [S](sources/E1_pass1/SUMMARY.json) |
| 5 | E1/1 | `T1_4` | A1B2 | Accept | 2 | [S](sources/E1_pass1/SUMMARY.json) |
| 6 | E1/1 | `T2` | A2B4 | Accept | 2 | [S](sources/E1_pass1/SUMMARY.json) |
| 7 | E1/1 | `T3` | A5V7 | Accept | 2 | [S](sources/E1_pass1/SUMMARY.json) |
| 8 | E1/1 | `T4` | A3V2 | Accept | 2 | [S](sources/E1_pass1/SUMMARY.json) |
| 9 | E1/1 | `T6_pre` | No local solution | No local sol. | 0 | [S](sources/E1_pass1/SUMMARY.json) |
| 10 | E1/1 | `T5` | A3V3 | Accept | 1 | [S](sources/E1_pass1/SUMMARY.json) |
| 11 | E1/1 | `T6_post` | A5V2 | Accept | 0 | [S](sources/E1_pass1/SUMMARY.json) |
| 12 | E1/2 | `T1` | V4 | Accept | 2 | [R](sources/E1_pass2/01) |
| 13 | E1/2 | `T1_1` | V1 | Accept | 2 | [R](sources/E1_pass2/02) |
| 14 | E1/2 | `T1_2` | V2 | Accept | 2 | [R](sources/E1_pass2/03) |
| 15 | E1/2 | `T1_3` | V6 | Accept | 2 | [R](sources/E1_pass2/04) |
| 16 | E1/2 | `T1_4` | A1B2 | Accept | 2 | [R](sources/E1_pass2/05) |
| 17 | E1/2 | `T2` | A2B4 | Accept | 2 | [R](sources/E1_pass2/06) |
| 18 | E1/2 | `T3` | A5V7 | Accept | 2 | [R](sources/E1_pass2/07) |
| 19 | E1/2 | `T4` | A3V2 | Accept | 2 | [R](sources/E1_pass2/08) |
| 20 | E1/2 | `T6_pre` | No local solution | No local sol. | 0 | [R](sources/E1_pass2/09) |
| 21 | E1/2 | `T5` | A3V3 | Accept | 1 | [R](sources/E1_pass2/10) |
| 22 | E1/2 | `T6_post` | No local solution | Reject | 0 | [R](sources/E1_pass2/11) |
| 23 | E2 | `E2T1` | A2V2 | Accept | 0 | [S](sources/E2/SUMMARY.json) |
| 24 | E2 | `E2T2` | A5V4 | Accept | 0 | [S](sources/E2/SUMMARY.json) |
| 25 | E2 | `E2T3` | A2V2 | Reject | 0 | [S](sources/E2/SUMMARY.json) |
| 26 | E2 | `E2T4` | No local solution | No local sol. | 0 | [S](sources/E2/SUMMARY.json) |
| 27 | E2 | `E2T5` | No local solution | No local sol. | 0 | [S](sources/E2/SUMMARY.json) |
| 28 | E2 | `E2T6` | No local solution | No local sol. | 0 | [S](sources/E2/SUMMARY.json) |
| 29 | E2 | `E2T7` | No local solution | No local sol. | 0 | [S](sources/E2/SUMMARY.json) |
| 30 | E3 | `E3T1` | E | Accept | 1 | [S](sources/E3/SUMMARY.json) |
| 31 | E3 | `E3T2` | 10 | Accept | 1 | [S](sources/E3/SUMMARY.json) |
| 32 | E3 | `E3T3_pre` | No local solution | No local sol. | 0 | [S](sources/E3/SUMMARY.json) |
| 33 | E3 | `E3T3_build` | D28 | Accept | 1 | [S](sources/E3/SUMMARY.json) |
| 34 | E3 | `E3T3_post` | D28 | Accept | 0 | [R](sources/E3/E3T3_post) |
| 35 | E3 | `E3T4` | C8 | Reject | 0 | [R](sources/E3/E3T4) |

## Counts

| Pass | Episodes | Accept | Reject | Confirmed no local solution |
| --- | ---: | ---: | ---: | ---: |
| E1/1 | 11 | 10 | 0 | 1 |
| E1/2 | 11 | 9 | 1 | 1 |
| E2 | 7 | 2 | 1 | 4 |
| E3 | 6 | 4 | 1 | 1 |
| **Total** | **35** | **25** | **3** | **7** |

## Diagnostics and provenance

Rejection is a decision on the submitted response; it does not necessarily mean that its proposed binding was wrong. Missing metadata remain null in the JSON/CSV files.

- **P01 E1/1 / T1**: solution path and proposed additions replayed Route: `F0(U1,R1)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P02 E1/1 / T1_1**: solution path and proposed additions replayed Route: `F0(U1_1,R2)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P03 E1/1 / T1_2**: solution path and proposed additions replayed Route: `F0(U1_2,RVup)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P04 E1/1 / T1_3**: solution path and proposed additions replayed Route: `F0(U1_3,RVdown)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P05 E1/1 / T1_4**: solution path and proposed additions replayed Route: `F3(T1_4,U14C)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P06 E1/1 / T2**: solution path and proposed additions replayed Route: `F3(T2,U4)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P07 E1/1 / T3**: solution path and proposed additions replayed Route: `F4(T3,U7)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P08 E1/1 / T4**: solution path and proposed additions replayed Route: `F3(T4,U10)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P09 E1/1 / T6_pre**: verified local failure under episode controls Route: `--`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P10 E1/1 / T5**: solution path and proposed additions replayed Route: `CONSTRUCT(T5,U13)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P11 E1/1 / T6_post**: solution path and proposed additions replayed Route: `F1(T6,U16,proposal_procedure_t5)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `v09r3`. Prompt evidence: Submitted R1, Appendix B; original complete requests unavailable for this pass..
- **P12 E1/2 / T1**: solution path and proposed additions replayed Route: `F0(U1,R1)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P13 E1/2 / T1_1**: solution path and proposed additions replayed Route: `F0(U1_1,R2)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P14 E1/2 / T1_2**: solution path and proposed additions replayed Route: `F0(U1_2,RVup)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P15 E1/2 / T1_3**: solution path and proposed additions replayed Route: `F0(U1_3,RVdown)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P16 E1/2 / T1_4**: solution path and proposed additions replayed Route: `F3(T1_4,U14C)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P17 E1/2 / T2**: solution path and proposed additions replayed Route: `F3(T2,U4)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P18 E1/2 / T3**: solution path and proposed additions replayed Route: `F4(T3,U7)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P19 E1/2 / T4**: solution path and proposed additions replayed Route: `F3(T4,U10)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P20 E1/2 / T6_pre**: verified local failure under episode controls Route: `--`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P21 E1/2 / T5**: solution path and proposed additions replayed Route: `CONSTRUCT(T5,U13)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P22 E1/2 / T6_post**: local solution exists Route: `--`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P23 E2 / E2T1**: solution path and proposed additions replayed Route: `F3(E2T1,U3)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P24 E2 / E2T2**: solution path and proposed additions replayed Route: `F3(E2T2,U3)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P25 E2 / E2T3**: reference role not ALL_ONCE Route: `F3(E2T3,U3)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P26 E2 / E2T4**: E2 represented task fails independent structural/type checks Route: `--`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P27 E2 / E2T5**: E2 represented task fails independent structural/type checks Route: `--`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P28 E2 / E2T6**: E2 represented task fails independent structural/type checks Route: `--`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P29 E2 / E2T7**: E2 represented task fails independent structural/type checks Route: `--`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P30 E3 / E3T1**: solution path and proposed additions replayed Route: `E3_CONSTRUCT(E3T1,e3_later_successor_letter)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P31 E3 / E3T2**: solution path and proposed additions replayed Route: `E3_CONSTRUCT(E3T2,e3_letter_weight)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P32 E3 / E3T3_pre**: verified local failure under episode controls Route: `--`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P33 E3 / E3T3_build**: solution path and proposed additions replayed Route: `E3_CONSTRUCT(E3T3,e3_common_argument_composition)`. Model: `not recorded`; reasoning: `not recorded`; client: `not recorded`; prompt: `not recorded`. Prompt evidence: not recorded.
- **P34 E3 / E3T3_post**: solution path and proposed additions replayed Route: `E3_REUSE(E3T3,P_E3T3_HC)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
- **P35 E3 / E3T4**: unlicensed or duplicate KS description Route: `E3_CONSTRUCT(E3T4,e3_independent_argument_composition)`. Model: `gpt-5.6-terra`; reasoning: `medium`; client: `codex-cli 0.156.0`; prompt: `v09r3`. Prompt evidence: saved REQUEST.txt.
