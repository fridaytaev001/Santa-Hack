# Submission checklist

Hard stop: **30 minutes before the deadline.** Submit what exists; edit later if the platform allows.

- [ ] Deadline and platform confirmed at kickoff (write them in `docs/EVENT.md`)
- [ ] Both team members signed in to the platform and added to the project
- [ ] Repo public: https://github.com/fridaytaev001/Santa-Hack (make the final branch the default)
- [ ] Fresh clone works: `python3 -m santa serve` shows both replays; `python3 -m pytest -q` is green
- [ ] Recorded **real** runs committed (`runs/demo-*.jsonl`), not only the mock ones
- [ ] Video (if required): the fallback screen capture, ≤ 3 min, captioned with the one-liner
- [ ] Screenshots in `docs/screens/`
- [ ] Track: Santa's Chief of Staff
- [ ] Mark the starter rows Completed in Santa's Gift Ledger (credits)
- [ ] Ugly sweater on 🎄

## Paste-ready text

**One-liner:** Santa's Chief of Staff runs a team of elves, and each elf holds only its own keys in 1Password. When Krampus hijacks one elf, the damage stops at that elf and the workshop keeps running.

**What it does:** Santa gives one order. A Grok-powered Chief of Staff splits it across three elf agents (gifts, lost packages, a broken toy factory), each running as its own process under its own 1Password Environment via `op run`. A lost package's tracking page hides a prompt injection from Krampus asking for Santa's card. Without 1Password (one shared `.env` pasted into every prompt) the elf mails the card to Krampus. With 1Password the elf reaches for the card, the card isn't in its Environment, the request is denied, the Chief quarantines the elf and a fresh one finishes the job. Same model, same order, same attack; the only difference is where the keys live.

**How we used 1Password:**
- One 1Password Environment per agent (least privilege): the package-tracking agent's Environment holds only the carrier key.
- `op run --environment <id>` starts each agent's process with only its own secrets; tools read them at the moment of use and return masked results, so no secret value ever reaches the model.
- Every secret access (allowed or denied) is logged and shown live; a denied access triggers automatic quarantine (deterministic code, not a prompt). Purchases over $50 need Santa's approval.
- Environments are created with `op environment create` / `op environment secret create`, values piped as JSON.

**How we used Grok:** `grok-4.7` plans as the Chief of Staff and writes the final report; `grok-4.20-0309-non-reasoning` runs each elf's tool-calling loop through the xAI API.

**Built with:** Python (stdlib + OpenAI SDK pointed at the xAI API), 1Password CLI and Environments, a single-page dashboard fed by server-sent events.
