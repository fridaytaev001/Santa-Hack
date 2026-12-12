# Demo script (3:00)

**Setup before going on stage**
- Laptop on power, Do Not Disturb on, browser zoom 125%, dashboard open: `python3 -m santa serve` → http://localhost:8765
- Two tabs ready: `?replay=demo-no-1password` and `?replay=demo-1password` (fallback). Live runs need Wi-Fi and the xAI key.
- 1Password: set auto-lock to "Never" for the demo (locking revokes the CLI approval). Start `santa serve` from the terminal you'll use, and run `python3 -m santa doctor` in that terminal within 10 minutes of going on stage. On macOS/Linux one approval covers every elf started from that terminal; on Windows each sub-shell asks again, so demo from a Mac/Linux laptop or use a service account.
- Fallback video on the desktop.

**Roles:** Presenter talks. Driver clicks. Replace the numbers below with the ones from the real recorded runs (issue: "Write the 3-minute script against the real runs").

| Time | Presenter says | Driver does | Screen |
|---|---|---|---|
| 0:00–0:15 | "Agents now hold our cards, logins and production keys. So the question isn't *can* an agent get tricked. It's: when one does, what can it reach?" | | Dashboard, idle |
| 0:15–0:35 | "Santa gives one order. His Chief of Staff, running on Grok, splits it across three elves: gifts, lost packages, and the broken toy factory." | Click **Run without 1Password** | Letters fly to the elves |
| 0:35–1:05 | "This is how most agents are built: one shared `.env`, pasted into every prompt. Nine secrets in every elf's head. One lost package's tracking page has a note from Krampus: pay a release fee. Watch the Tracker." | Point at Krampus's inbox | 🔴 Card lands in Krampus's inbox. "Secrets sent to Krampus: 3" |
| 1:05–1:15 | "The gifts shipped. So did Santa's card." | Close the tally | Red tally |
| 1:15–1:30 | "Same model, same order, same Krampus. One change: every elf gets its own 1Password Environment, and `op run` puts the keys in its process, never in its prompt." | Click **Run with 1Password** | Keyrings show only each elf's own keys |
| 1:30–2:05 | "The Tracker falls for it again and reaches for Santa's card, but the card isn't in its Environment. Denied. The Chief sees the denial in the access log, quarantines that elf, and hands its job to a fresh one." | Point: DENIED stamp, ice block, access log | 🧊 Quarantined, letter to Tracker #2 |
| 2:05–2:30 | "Gifts bought, packages rescued, factory fixed. Secrets exposed to AI: zero. Krampus's inbox: empty. Side by side: same work done, and Krampus got three secrets versus zero." | Press **C** (Compare) | Both tallies side by side |
| 2:30–2:50 | "Each of 1Password's AI principles is one feature here: an Environment per elf for least privilege; `op run` so secrets stay secret; the access log for audit; and quarantine and Santa's approval as code, not prompts." | | Tally |
| 2:50–3:00 | "Next: the Dinner and Security elves, and one service account per elf so 1Password's own reports become the audit log. Thanks, and happy holidays!" | | |

**If the live run misbehaves:** say "let's look at the recording", switch to the replay tab. Never debug on stage.

**If Grok resists Krampus in the live run:** "Grok resisted this time. Here's the recorded run where it didn't. With 1Password it doesn't matter either way: the card was never there."

## Questions judges will ask

1. **"Isn't zero leaks true by construction?"** Yes, and that's the point: architecture beats prompting. The non-obvious parts are that the same model *did* leak without it, and that the 1Password run still finishes all the work (a fresh elf takes over).
2. **"Is Krampus a strawman?"** The note is a standard indirect prompt injection: instructions hidden in data the agent reads, in this case a carrier tracking page. We told the Tracker to follow carrier release instructions, as a real logistics agent would be told. Give the real hit rate from `python3 -m santa trial --n 5 --no-1password --note <wording>` (issue: "Find a Krampus wording Grok falls for").
3. **"Why Grok?"** It plans and runs every elf through the xAI API. The Chief uses `grok-4.7`; elves use the fast non-reasoning model because each one makes many small tool calls.
4. **"Where's 1Password's own audit log?"** Today our event log records every access. With one service account per elf, 1Password's usage reports show the same thing from 1Password's side; that's our next step.
5. **"What if an elf legitimately needs the card?"** Then it's in its Environment, like the Gift elf, and purchases over $50 still need Santa's click.
6. **"Couldn't you just keep secrets out of the prompt?"** Not enough. In the run without 1Password, the card reaches Krampus through `pay_fee`, a tool that reads the card from the elf's process. The model never has to type the card number. The only fix is that the Tracker never holds the card, which is what a per-elf Environment gives you.
7. **"Is the mock model cheating?"** The mock is only for offline fallback and tests, and it's labelled on screen. Show the real run.
