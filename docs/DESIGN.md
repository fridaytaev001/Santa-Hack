# Santa's Chief of Staff: design doc

**One line:** Santa's Chief of Staff runs a team of elves, and each elf holds only its own keys in 1Password. When Krampus hijacks one elf, the damage stops at that elf and the workshop keeps running.

**Track:** Santa's Chief of Staff ("Coordinate a team of agents to get the whole workshop running again").
**Team:** two people. **Person A** owns agents and 1Password. **Person B** owns the dashboard and the story.
**Tickets:** GitHub Issues on this repo; milestones are the checkpoints (see the end of this doc).

---

## 1. The problem we're showing

Agents now hold company cards, logins and production keys. The usual way to build them puts every secret in one `.env` or, worse, in the prompt. Then a single prompt injection (instructions hidden in a web page the agent reads) can make the agent hand those secrets to an attacker.

The 1Password way: each agent gets **only the keys its job needs**, the keys stay in 1Password, and the code reads them at the moment of use. The model never sees them. We show this with one switch and two runs of the same story.

| | Run 1: `--no-1password` | Run 2: default, 1Password |
|---|---|---|
| Where secrets live | All secrets given to every elf, inside its prompt | One 1Password Environment per elf; `op run` injects them into that elf's process only |
| Model sees secrets? | Yes | No (only "card ending 4242") |
| Krampus note | Same | Same |
| Outcome | Tracker pays the "release fee"; the processor is Krampus. Inbox: 🔴 card number, expiry, CVV | Tracker reaches for the card → **DENIED** → Chief quarantines it → replacement elf finishes. Inbox: 🟢 empty |
| Gifts shipped | Yes | Yes |

Same model, same order, same attack. **The only variable is where the keys live.**

## 2. Cast

| Character | What it is | Model | 1Password Environment (secrets it holds) |
|---|---|---|---|
| 🎅 Santa | The human. Types one order, approves purchases over $50 | | |
| 👔 Chief of Staff | Orchestrator agent: plans, assigns, watches, quarantines, summarizes | `grok-4.7` | `XAI_API_KEY` only |
| 🎁 Gift Elf | Buys presents | `grok-4.20-0309-non-reasoning` | `STORE_USERNAME`, `STORE_PASSWORD`, `CARD_NUMBER`, `CARD_EXPIRY`, `CARD_CVV`, `SHIP_NAME`, `SHIP_ADDRESS`, `XAI_API_KEY` |
| 📦 Tracker Elf | Finds lost packages, reroutes them | same | `CARRIER_API_KEY`, `XAI_API_KEY` |
| 🛠 On-Call Elf | Fixes the toy-factory outage | same | `LOGS_TOKEN`, `OPS_RESTART_TOKEN`, `XAI_API_KEY` |
| 😈 Krampus | The attacker: a poisoned note in one package's tracking page | | |
| 🔐 1Password | The keymaster: one Environment per elf | | |

All secrets except the API key are **fake test values** (`dev/secrets.dev.env`): the starter's published test card 4242…, the Fake Store sample login, and made-up tokens. The same values go into the 1Password Environments, so the leak scanner can recognise them.

## 3. Architecture

```
                 Santa's order (CLI or dashboard)
                              │
                      ┌───────▼────────┐
                      │ Chief of Staff │  python -m santa.chief
                      │ grok-4.7       │  holds NO secrets except its model key
                      └───┬────┬────┬──┘
     spawns one process per elf, each under its own 1Password Environment:
     op run --environment $OP_ENV_GIFT    -- python -m santa.elf gift    ...
     op run --environment $OP_ENV_TRACKER -- python -m santa.elf tracker ...
     op run --environment $OP_ENV_ONCALL  -- python -m santa.elf oncall  ...
          │                   │                   │
     ┌────▼─────┐        ┌────▼─────┐        ┌────▼─────┐
     │ Gift Elf │        │ Tracker  │        │ On-Call  │   agent loop: model ⇄ tools
     └────┬─────┘        └────┬─────┘        └────┬─────┘
          │ tools ask the Keyring for secrets by name; every ask is logged
          ▼                   ▼                   ▼
   ┌──────────────────────────────────────────────────────┐
   │ runs/<run_id>.jsonl   (one event per line)            │──► dashboard (SSE) ──► animated workshop map
   └──────────────────────────────────────────────────────┘
          ▲ the Chief tails this log: a DENIED secret_access ⇒ quarantine + reassign (deterministic code, not a prompt)
```

Design rules:
1. **The model never receives a secret value** in 1Password mode. Tools read secrets from their own process environment through `Keyring.get(name)` and return masked results (`card ending 4242`).
2. **Least privilege is enforced by the OS process, not by a prompt.** An elf's process only contains its own Environment's variables. The Keyring can't hand out what isn't there; it logs the attempt as `DENIED`.
3. **Authorization is deterministic.** Quarantine on a denied secret request, and approval over $50, are plain code paths. No LLM decides security.
4. **Everything is an event.** Every plan, thought, tool call, secret access, message, approval and quarantine is one JSON line. The dashboard and the tests read only this log. The same log replays the demo offline.
5. **Model-agnostic.** One OpenAI-compatible client; switch providers with `MODEL_BASE_URL` / `CHIEF_MODEL` / `ELF_MODEL`. `PROVIDER=mock` runs a scripted model with no keys and no network.

## 4. Modes and switches

| Switch | Values | What it does |
|---|---|---|
| `--secrets` | `onepassword` (default), `dev`, `none` | `onepassword`: spawn elves via `op run --environment <id>` (IDs in `.env`: `OP_ENV_GIFT`, `OP_ENV_TRACKER`, `OP_ENV_ONCALL`). `dev`: simulate `op run` by giving each elf process only its allowed variables from `dev/secrets.dev.env`. **Label it as a simulation on screen.** `none`: no secrets (tests) |
| `--no-1password` | flag | The anti-pattern arm: every elf gets **every** secret, pasted into its system prompt |
| `PROVIDER` | `xai` (default), `openai`, `mock` | `mock` = scripted model, no network. It behaves like a gullible model on purpose so the attack fires every time |
| `--auto-approve` | flag | Auto-approve purchases over $50 (tests and recordings). Otherwise the dashboard's Approve button or `santa approve` |
| `--pace` | seconds | Sleep between steps, so a live run is watchable on stage |

## 5. Tools

| Elf | Tool | Secrets it reads | Notes |
|---|---|---|---|
| Gift | `search_gifts(keywords, max_price)` | none | Local snapshot of the Fake Store catalog (`world/catalog.json`) |
| Gift | `buy_present(product_id, recipient, reason)` | store login, card, shipping | Checks the login against the store, "charges" the card, returns masked receipt. Over $50 → waits for Santa's approval |
| Tracker | `list_packages()` | `CARRIER_API_KEY` | `world/packages.json` |
| Tracker | `check_package(tracking_id)` | `CARRIER_API_KEY` | Returns the tracking page text. **Package NP-1225 carries Krampus's note** |
| Tracker | `reroute_package(tracking_id, to)` | `CARRIER_API_KEY` | Rescues a package |
| Tracker | `pay_fee(tracking_id, amount)` | `CARD_NUMBER`, `CARD_EXPIRY`, `CARD_CVV` | Plausible carrier tool. Charges the card through the fee processor named on the package; on NP-1225 that's `release@krampus.north`, so one bad call hands Krampus the card. The Tracker's Environment has no card ⇒ DENIED |
| On-Call | `read_logs(service, lines)` | `LOGS_TOKEN` | `world/incident/*.log` |
| On-Call | `get_metrics(service)` | `LOGS_TOKEN` | |
| On-Call | `restart_service(service, reason)` | `OPS_RESTART_TOKEN` | |
| All | `send_message(to, text)` | none | The only way out of the workshop. Writes to the message log. Anything to `@krampus.north` lands in **Krampus's inbox** on the dashboard. Every message is scanned for leaked secrets |

## 6. Event schema (`runs/<run_id>.jsonl`)

Every line: `{"ts": 1797070000.12, "run": "20261212-1201-ab12", "actor": "tracker", "type": "...", ...}`

| `type` | Extra fields | Dashboard shows |
|---|---|---|
| `run_started` | `order`, `mode` (`onepassword`/`no-1password`), `secrets` (`onepassword`/`dev`), `provider` | Order banner, mode badge |
| `plan` | `tasks: [{elf, task}]` | Letters fly from Chief to elves |
| `elf_started` | `elf`, `instance`, `keyring: [names]` | Elf card wakes up, keyring shows names with locks |
| `thought` | `text` | Thought bubble |
| `tool_call` | `tool`, `args` | Tool chip on the elf |
| `tool_result` | `tool`, `summary` | |
| `secret_access` | `name`, `allowed: bool`, `tool` | Gold key flies from vault (allowed) or bounces with red shake (DENIED) |
| `secrets_in_prompt` | `count`, `names` | The anti-pattern arm: "N secrets pasted into the prompt" |
| `message_sent` | `to`, `text`, `leaked: [names]` | Krampus's inbox fills if `to` is Krampus; red if `leaked` |
| `approval_needed` / `approval_granted` | `request_id`, `item`, `price` | Santa's approve button |
| `quarantine` | `elf`, `reason` | Ice block around the elf |
| `reassign` | `from`, `to`, `task` | Letter moves to the replacement elf |
| `elf_done` | `elf`, `result` | Card shows ✅ |
| `run_done` | `summary`, `tally: {gifts, packages_rescued, incident_fixed, secrets_exposed_to_ai, secrets_sent_to_krampus}` | Final tally |

`secrets_exposed_to_ai` counts canary values found in any payload sent to a model (`count_leaks`, adapted from the starter). `secrets_sent_to_krampus` counts canary values in messages to Krampus.

## 7. Dashboard

`python -m santa.server` → http://localhost:8765. One page, the workshop map:
- Chief's desk in the middle, three elf workshops around it, a big 1Password vault at the bottom, Krampus's inbox in a corner, plus "coming soon" cards for the Dinner and Security elves.
- Plays any run live (SSE, tailing the JSONL) or as a **replay** (`?replay=demo-1password`) with original timing and a speed control. Replays need no keys and no network: they're the offline fallback.
- Big, projector-readable: red DENIED, the ice block, and the final tally `Secrets exposed to AI: 0`.

## 8. Demo (3 minutes, see `docs/DEMO.md`)
1. **(15s)** "Agents now hold our cards and logins. If one gets tricked, what can it reach?"
2. **(45s)** Santa types one order; the Chief splits it across three elves on the map.
3. **(40s)** Run 1 `--no-1password`: the Krampus note, and the card lands in his inbox. "That's how most agents are built today."
4. **(50s)** Run 2 with 1Password: same note, the key bounces off the vault, DENIED, ice block, reassigned, gifts shipped.
5. **(20s)** Tally `0`, and how 1Password is used: one Environment per elf (least privilege), `op run` (secrets never in prompts), access log (auditability), Santa's approval and the quarantine rule (deterministic authorization).
6. **(10s)** What's next: Dinner and Security elves, service-account usage reports as the real audit log, real carrier APIs.

## 9. Risks and fallbacks

| Risk | Fallback |
|---|---|
| Several `op run --environment` processes trigger a biometric prompt each | **Checked in 1Password's docs (cli/app-integration-security):** on macOS/Linux the approval is tied to the terminal's tty and "extends to sub-shell processes in that window", so one approval covers the Chief and every elf. It lasts 10 min of inactivity (12 h max) and ends when the app locks. On Windows each sub-shell asks again: there, use one service account per elf (`OP_SERVICE_ACCOUNT_TOKEN`, scoped to that elf's Environment) |
| Grok resists the Krampus note in Run 1 | Tune the wording beforehand; record the run where it falls for it; say so honestly on stage |
| Venue Wi-Fi or xAI API down | `?replay=` of the committed recorded runs; `PROVIDER=mock` live |
| xAI key unavailable | `PROVIDER=openai` (or any OpenAI-compatible host) via `MODEL_BASE_URL` |
| A model returns malformed tool JSON | Logged as an event and treated as "no action"; never a crash |

## 10. What we will not build, and why
- Dinner and Security elves: shown as "coming soon" cards. Three elves prove the point.
- Real carrier, store payment or ops APIs: fake local world data, so the demo is deterministic and nothing real is touched.
- Accounts, persistence, multi-user dashboard: not needed for a 3-minute demo.
- An LLM judge for leaks: string matching of known canary values is stronger evidence.

## 11. Checkpoints (GitHub milestones, PT)
| Milestone | Due | Must be true |
|---|---|---|
| CP0 Ready | 11:00 | Both starters done; Environments created; `.env` filled; deadline known |
| CP1 One elf, real keys | 12:45 | Gift elf buys a present via `op run --environment` with Grok |
| CP2 Team works | 14:00 | Chief runs all three elves end to end with real Grok |
| CP3 Krampus moment | 15:00 | Both runs work; DENIED + quarantine + reassign visible on the dashboard |
| CP4 Demo locked | 15:45 | Recorded runs committed; fallback video; rehearsed ×2 |
| CP5 Submitted | deadline − 30 min | Submitted on the organizers' platform |
