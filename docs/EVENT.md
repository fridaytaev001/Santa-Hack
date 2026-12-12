# 🎅 1Password x Grok Bot Santa's Agenthon: event facts

Source: Luma page https://luma.com/1password-hra2 (fetched 2026-12-12 03:00 PT by Claude), attendee T&C PDF (fetched same time, text in `docs/terms-and-conditions.txt`).
Location: **Homemade**, San Francisco, SoMa (venue named in the starter doc) · In person · Team size: not stated ("come with a team or find your crew here")
Organizer: AgileBits Inc. dba 1Password, calendar "1Password Developers". Hosts: Alex Archuleta, Mariane Bekker, Kristen Patton. 747 registered, approval required.
Theme: "Your mission: Build AI agents to save the Holidays."

## Schedule (PT, Saturday Dec 12 2026)
- Before arrival: starter project (optional, $100 Grok Bot credits, see below), must check in by **12:00 PT**
- **10:00** check-in opens
- **11:45** building starts
- Ugly Holiday Sweater Contest, then "live finalist demos and awards"
- **19:00** event ends
- **Submission deadline: TBD, ask at kickoff.** Not on the page. Working assumption: ~16:30.
- Judging format: "A live demo. One agent. One job." Finalists demo live.

In-building build hours: 11:45 → ~16:30 = 4.75 h, minus lunch ~0.5 h = **~4.25 h** (assumes the 16:30 deadline guess).

## Prizes
"🎁 **$15,000 in prizes and credits** across the event, including Mac minis, gift cards, Grok Bot credits, 1Password Individual memberships, and a raffle for Meta glasses."

| Prize | Reward | Sponsor | What "best use" means here |
|---|---|---|---|
| Starter-project credits | $100 Grok Bot credits, first 20 eligible finishers | Grok Bot | Finish starter before arrival, mark complete in "Santa's Gift Ledger", check in by noon PT |
| Finalist awards | Mac minis, gift cards (split TBD) | 1Password / Grok Bot | TBD: ask at kickoff |
| Memberships | 1Password Individual | 1Password | TBD |
| Raffle | Meta glasses | | Luck |
| Ugly Holiday Sweater Contest | TBD | | Wear the sweater |

## Judging criteria (VERBATIM, only what the page says)
No formal rubric published. The page's own words are the rubric until we get one:
- "We want agents that are **useful, unexpected, or funny enough that everyone asks for the link**."
- "**A live demo. One agent. One job.**"
- "Show us **what worked, what surprised you, and how your agent helped save the Holidays**."

TBD: ask at kickoff whether there is a written rubric, track-specific prizes, and a sponsor prize for "best use of 1Password".

## Missions (verbatim)
- **The Gift Whisperer:** Find the perfect gift for everyone on the list, within budget.
- **Where's My Present?** Track missing packages and figure out what needs rescuing.
- **The Dinner Elf:** Plan Holiday dinner around everyone's allergies, budget, and questionable preferences.
- **The On-Call Elf:** Investigate an incident so the engineer can get back to Holiday dinner.
- **Santa's Security Elf:** Find exposed credentials and risky permissions before someone else does.
- **Santa's Chief of Staff:** Coordinate a team of agents to get the whole workshop running again.
- "Have a better idea? Build it."

## Judging mechanics
Live finalist demos on stage. Length, number of finalists, slides allowed: **TBD**.

## Submission requirements
Not published. **TBD at kickoff:** platform (Devpost? form?), repo public?, video?, team sign-in.
- [ ] Platform known and every member signed in
- [ ] Repo public
- [ ] Demo video (if required)
- [ ] Sponsor-tool usage written up (1Password + Grok)

## Eligibility (from T&C)
- "You are at least **21 years old**." (§2.1) Hard gate.
- Valid ID / proof of registration at check-in (§4.1).
- Registration requires host approval. Confirm the approval email arrived.
- Nothing about pre-built code. The starter project is explicitly meant to be done before arrival. **TBD:** ask whether other code may be written before 11:45.
- Recording sessions without approval is prohibited (§3.3); recording your own demo screen is fine.

## Judges
Not announced. Hosts are 1Password DevRel/community. Featured guests (may or may not judge): Alicia Lin (community/partnerships), Jerel Velarde ("Builder, Hacker, Shipper"), Alfred Mao (founder, "backing bold builders"), Ankit Shah (CEO, Aubric), Sonia Faizy, Sidra Miconi, Sneha Gupta, Aasim, Johnson K, Djzs.ai.

| Who | Will care about | Likely question |
|---|---|---|
| 1Password DevRel hosts | Secrets never in plaintext or LLM context; their tools used idiomatically (Environments, SDK, `op run`, service accounts, secret references) | "Where does the secret actually live, and could the model ever see it?" |
| Grok Bot people | Grok in the path that matters, a link people want to try | "Why Grok here?" |
| Founder / builder guests | Story, polish, "who is this for" | "Would anyone use this tomorrow?" |

## Sponsors, credits, resources
- Starter project: https://tinyurl.com/agenthon-starter → a published Google Doc, copied verbatim to `docs/STARTER.md`. Stack: xAI API (`grok-4.7` via the OpenAI SDK, base_url `https://api.x.ai/v1`), 1Password **Environments** + `op run --environment <id>` (CLI ≥ 2.41.0), Fake Store API as the shop, Grok Build or Cursor as the coding agent.
  - Credits: "first 20 who complete and pick it up before noon Sat. 12/12 in SF at Homemade". Ranked by the order rows are marked **Completed** in Santa's Gift Ledger (Google Sheet, link in the starter doc). "Winners show a mentor a quick demo."
  - The ledger has a **"Secrets leaked"** column, filled by the agent with `count_leaks()`. The organizers already count leaks; our idea measures exactly that.
  - Help: mentors on site, 1Password Developer Slack.
- Grok Build (xAI's coding agent CLI) needs SuperGrok or X Premium Plus. The xAI API is billed separately.
- 1Password dev docs: https://www.1password.dev/llms.txt. The relevant pages are "Use 1Password with AI agents" (`/security-for-ai.md`), Environments, SDKs (Python/JS/Go), service accounts, agent hooks, Credential Broker.
- 1Password's stated AI principles: "secrets staying secret, deterministic authorization, auditability, and least privilege". Judges from 1Password will be listening for these words.

## Organizer advice (verbatim)
- "Show us what worked, what surprised you, and how your agent helped save the Holidays."
- "Wear your ugliest holiday sweater."
