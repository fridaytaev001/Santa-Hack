# Strategist run 2: 2026-12-12 05:40 PT (real clock)

**Verdict:** on track, ahead. A demoable product exists before doors open (mock model, simulated `op run`). The whole risk now sits in the first two hours on site: real 1Password Environments and real Grok.

## Highest-leverage change
**Get one real elf running under `op run --environment` with Grok by 12:45 (issues #2, #4, #5).** Everything else is polish; if this fails, the fallback is honest but weaker ("simulated op run").

## If the event ended now, what would we submit?
The mock build: both replays, tests, README. Demoable, but every number is from a scripted model. Judges from 1Password will ask "is that real `op run`?", and today the answer is no.

## Prize map
| Prize | Targeted / abandoned | Reason | Evidence a judge will see |
|---|---|---|---|
| Finalist / top award | Targeted | Thesis is 1Password's own principles as a before/after | Dashboard: red inbox vs DENIED + ice; tally 3 vs 0 |
| $100 Grok credits ×2 | Targeted | Starter for both of you, before noon | Ledger rows |
| Sweater contest | Free | | Sweaters |

## Criteria scorecard (page's words)
| Criterion | 1–5 | Gap | Fix | Minutes |
|---|---|---|---|---|
| "useful" | 3 | Framed as a demo | Line in the pitch: "this is how you should wire any agent team that touches money" | 0 |
| "unexpected" | 4 | Needs a real leak from real Grok | Issue #10, tune Krampus wording | 30 |
| "funny" | 4 | — | Krampus inbox, ice block | 0 |
| "A live demo. One agent. One job." | 3 | We show a team | Say "one Chief, one job: keep the workshop running safely" | 0 |
| "what worked, what surprised you" | 3 | No real numbers yet | Hit rate from issue #10 | run |

## Hour arithmetic
On site 11:45 → ~16:30 = 4.75 h × 2 people. The remaining work is in the tickets: about 1 h real 1Password setup, 1 h real Grok tuning, 1 h dashboard polish, 1 h recording, demo script, rehearsals. Fits with ~1.5 person-hours spare.

## Three questions judges will ask that the build can't answer yet
1. "Is this real `op run`?" → only after #4/#5. Until then the dashboard says "op run simulated locally".
2. "How often does Grok fall for Krampus?" → #10, report the n.
3. "Did you write this before the event?" → Yes, Claude wrote the mock scaffold overnight with your go-ahead; commit times show it. Ask organizers at kickoff (#3) and be upfront.
