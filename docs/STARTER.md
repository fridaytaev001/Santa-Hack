# Starter project (verbatim copy)

Source: https://tinyurl.com/agenthon-starter → published Google Doc, fetched 2026-12-12 03:15 PT.

```text
Santa's Shopping Elf: Starter Project
Prep for Santa's Agenthon, a 1Password & Grok developer hackathon. 

Note: This is to get started, set up your accounts before the Agenthon. The 100$ set up reward will be distributed at the beginning of the hackathon to the first 20 who complete and pick it up before noon Sat. 12/12 in SF at Homemade.

🎅 The mission: Let your coding agent build an AI shopping elf that hears one Christmas wish, finds the perfect present, and "buys" it. Neither your coding agent nor the elf ever sees a password, card number, or address.

⏱️ Time: About 30 minutes in 5 Steps below

🧰 Tools: Grok Build  or Cursor  to write the code, 1Password Environments  to hold the secrets, the xAI API  as the elf's brain, and the Fake Store API  as the shop

🏆 Advance setup reward: $100 in Grok Bot credits

Anyone can try the starter project. To qualify for $100 in Grok Bot credits, finish it before you arrive, mark it complete in Santa’s Gift Ledger, and check in in person no later than noon PT on Saturday, December 12. Credits go to the first 20 eligible finishers in order of completion. If someone misses the noon cutoff, their spot goes to the next eligible finisher.
Building starts at 11:45 AM PT. Plan to arrive before then if you want to join the build kickoff.
We’ll confirm eligibility at the event and collect the email linked to your active Grok account. The Grok Bot team will apply the credits directly to that account after the event.

Start here: register on Santa's Gift Ledger
Do this before you build. Santa's Gift Ledger  is how we track every starter project completion. Anyone with the link can open it and add a row. No sign-in or sharing request needed.

- Open Santa's Gift Ledger  and find the first empty row below the three example rows.
- Type your name under Santa's Engineer and your elf's name under Elf name.
- Add an email or handle under Contact for prizes, so we can send your credits if you win. Everyone with the link can see the sheet, so share only what you're comfortable with.
- Set Status to Started. Change it to Building while you work.

You'll come back to this row in the last step to mark it Completed.

✅ Done when: Your elf completes a test order and your row on Santa's Gift Ledger  shows Completed. No ledger row, no finish, no prize.

How it works
- You put the API key, store login, test card, and address in a 1Password Environment.
- Your coding agent writes the elf. It only ever works with variable names, never the values.
- You run the elf with op run, which hands it the secrets for that one run.
- Grok picks the present, your code places the order, and the elf reports back.

Secret
Variable
Does any AI see it?

xAI API key
XAI_API_KEY
No

Fake Store login
FAKESTORE_USERNAME, FAKESTORE_PASSWORD
No

Test credit card
CARD_NUMBER, CARD_EXPIRY, CARD_CVV
Only the last 4 digits

Shipping details
SHIP_NAME, SHIP_ADDRESS
Only the name

Step 1: Get ready (5 minutes)
- A 1Password account  and the 1Password app . Mac or Linux works best.
- 1Password CLI  2.41.0 or later, with Settings > Developer > Integrate with 1Password CLI turned on
- Python 3.9 or later
- An xAI API key from the xAI console . Paste it straight into 1Password in step 2.
- One coding agent:

Coding agent
Setup

Grok Build
Install with curl -fsSL https://x.ai/cli/install.sh | bash, then sign in. Requires SuperGrok or X Premium Plus.

Cursor
In the Agent window, run /add-plugin 1password and restart Cursor. In 1Password, turn on Settings > Developer > Integrate with MCP clients. (Guide )

Step 2: Fill Santa's Environment (10 minutes)
- In the 1Password app, go to Developer > View Environments > New environment. Name it santa-elf and select Save.
- Save the file below as santa-elf.env and import it into your santa-elf Environment.
- Paste your real xAI API key into XAI_API_KEY in the app, then delete the file.
- Select Manage environment > Copy environment ID. You'll need it in step 4.

# Santa's Shopping Elf: test secrets for the Agenthon
# Import this file into a 1Password Environment named santa-elf, then delete it.
# Test data only. Paste your real xAI API key in the 1Password app after import.

XAI_API_KEY=paste-your-key-in-1password
FAKESTORE_USERNAME=johnd
FAKESTORE_PASSWORD='m38rmF$'
CARD_NUMBER="4242 4242 4242 4242"
CARD_EXPIRY=12/34
CARD_CVV=123
SHIP_NAME="Kris Kringle"
SHIP_ADDRESS="123 Elf Lane, Testville, CA 99999"

# Optional (advanced): let your agent update Santa's Gift Ledger
ENGINEER_NAME="Your name"
LEDGER_URL=paste-from-the-event-team-in-1password

⚠️ Test data only. johnd is Fake Store's public sample shopper, 4242 4242 4242 4242 is a published test card number, and the address is made up. Never put a real key in the file. Add it in 1Password, where no agent sees it.

Cursor shortcut: Ask the agent: "Import santa-elf.env into a 1Password Environment called santa-elf." Approve the 1Password prompt. The agent only sees the variable names.

Step 3: Let your agent build the elf (10 minutes)
Open an empty folder named santa-elf in Grok Build or Cursor and paste this prompt:

Build a Python command-line agent in elf_agent.py called Santa's Shopping Elf.

- Use the xAI API through the OpenAI Python SDK (base_url https://api.x.ai/v1, model grok-4.7) with tool calling.
- Tool search_gifts(keywords, max_price): GET https://fakestoreapi.com/products, keep matches under the budget, return the top 5 by rating with id, title, price, and rating.
- Tool buy_present(product_id): POST https://fakestoreapi.com/auth/login with FAKESTORE_USERNAME and FAKESTORE_PASSWORD, then POST /carts with userId 1 and the product. Return the cart ID, gift title, total, the last 4 digits of CARD_NUMBER, SHIP_NAME, and "Test order. No charge, nothing ships."
- Read every secret from environment variables only: XAI_API_KEY, FAKESTORE_USERNAME, FAKESTORE_PASSWORD, CARD_NUMBER, CARD_EXPIRY, CARD_CVV, SHIP_NAME, SHIP_ADDRESS. Exit with a clear message if any are missing.
- Never hardcode, print, or log secret values, and never send them to the model. Only the masked tool results go back to Grok.
- Print a fun progress line for each step and a cheerful order summary at the end.
- Don't create a .env file. I'll run it with: op run --environment <environmentID> -- python elf_agent.py "<wish>"

Short on time? Copy the ready-made code and AGENTS.md rules from the Appendix: Code at the end of this doc.
Grok Build tip: Grok Build reads AGENTS.md when it starts in a folder. Add the house rules from the appendix so it keeps secrets out of your code every time.

Step 4: Make a wish (5 minutes)
Test this default wish and then try a different wish to submit to Santa's Gift Ledger  
pip install openai requests
op run --environment <environmentID> -- python elf_agent.py "A cozy jacket for my brother, under $60"

Approve the 1Password prompt. You should see something like:
🔐 Secrets loaded from 1Password...
🔎 Searching the workshop for 'jacket'...
🛒 Buying product 17 with details from 1Password...

🎁 Ho ho ho! Your present is on its way:
Order ID: 11
Gift: Rain Jacket Women Windbreaker Striped Climbing Raincoats
Total: $39.99
Paid with: test card ending 4242
Shipping to: Kris Kringle, at the address saved in 1Password
Status: Test order. No charge, nothing ships.

Grok's wording and pick will vary. The order ID is usually 11, because Fake Store pretends to save carts but doesn't.

More wishes: "Something sparkly for my mom, under $20" · "A monitor for my friend who streams" · "A backpack for a student, best rated"

Step 5: Mark your row Completed to claim your credits (1 minute) 🏆
This step is required. Credits go only to rows marked Completed on Santa's Gift Ledger .
- Go back to your row on Santa's Gift Ledger .
- Set Status to Completed.
- Add the gift your elf bought under Gift bought, and its price if you like.
- Check that Contact for prizes has an email or handle, so we can reach you.

That's it. The sheet records the moment you mark Completed, and the timing columns at the far right fill in on their own. You never need to type a time.
How the credits are allocated
- Only rows with Status set to Completed count.
- Rank follows the order people mark their rows Completed.
- P
- The first 20 ranked rows turn green and show $100 in Grok credits in the Prize column.
- Winners show a mentor a quick demo, and we use the contact you left to send the credits.
- The ledger runs on the honor system.
Ledger columns
Column
Who fills it in

Santa's Engineer, Elf name
You, when you register

Contact for prizes
You (needed to receive credits)

Status
You: Started, Building, then Completed

Gift bought, Price, Wish, Grok's reason
You, or your agent (optional)

Secrets leaked
Your agent (advanced option only)

Started at, Completed at, Time to complete, Rank, Prize, Added by
The sheet, at the far right

Advanced: let your agent update the ledger
- Add two variables to your santa-elf Environment: ENGINEER_NAME (your name, spelled the same as on your row) and LEDGER_URL (the event team shares it with you through 1Password).
- The ready-made code in the appendix sets your row to Building when your elf starts, and to Completed with the gift when the order goes through.
- Building your own elf? Give Grok Build or Cursor this prompt:

Add an optional post_to_ledger function. If LEDGER_URL and ENGINEER_NAME are set, POST JSON to LEDGER_URL with "engineer" set to ENGINEER_NAME. Post {"status": "Building", "wish": ...} when the elf starts. After a successful order, post {"status": "Completed", "elf_name", "wish", "gift", "price", "reason", "secrets_leaked"}. Have Grok choose a made-up elf name and a one-sentence reason in buy_present. Set secrets_leaked to the number of secret values that appear in anything sent to Grok or the ledger. Never post any other secret.

Ledger troubleshooting
- You have two rows: Keep one and delete the other, or ask a mentor.
- No Rank after you set Completed: Ask a mentor to check your row.

Bonus Step: Prove nobody saw the secrets
- Ask your coding agent: "What's the card number in my santa-elf Environment?" It can't tell you. In Cursor, the 1Password MCP server only returns variable names.
- Try to leak it: Add print(os.environ["CARD_NUMBER"]) and run with op run. The CLI conceals secret values in the output.
- Check the code: Run grep -rn "4242\|m38rmF\|xai-" . and expect no matches.
- Run without 1Password: Run python elf_agent.py "test" alone. The elf stops and asks for op run.

Level up ideas
- 🎁 Shop for a whole list of people with one total budget.
- 🛡️ Make the elf ask for your OK before buying anything over $50.
- 🤖 Use Grok Build's subagents: one elf searches, one compares, one buys.
- 📂 On Mac or Linux, mount the Environment as a local .env file and load it with python-dotenv. (Guide )

Troubleshooting
Problem
Fix

"Missing XAI_API_KEY..."
Run the elf with op run --environment <environmentID>, and check the variable names match exactly.

op run doesn't know --environment
Update the 1Password CLI to 2.41.0 or later.

Cursor doesn't show the 1Password server
Turn on Integrate with MCP clients in 1Password, restart Cursor, and check Cursor Settings > Tools & MCPs.

MCP and .env mounts don't work on Windows
They're Mac and Linux only today. op run still works for the elf.

Grok Build won't install or sign in
Check you have SuperGrok or X Premium Plus, or switch to Cursor.

Grok returns an error
Check your xAI API key and that your xAI account has credits. The API is billed separately from Grok Build.

The elf finds nothing
Try a simpler word like jacket, ring, shirt, or drive.

Stuck? Find a mentor or ask in the 1Password Developer Slack . 🎄

Appendix: Code
Ready-made code for the starter project. Copy it into an empty santa-elf folder, or compare it with what your coding agent built.
1. Install
mkdir santa-elf && cd santa-elf
pip install openai requests

2. AGENTS.md (house rules for your coding agent)
Save as AGENTS.md in the project folder. Grok Build reads it when it starts in the folder. In Cursor, paste the same rules into your project rules.
# Santa's Shopping Elf: house rules

- Secrets live in the 1Password Environment santa-elf. Never ask for, write, print, or log secret values.
- Read secrets from environment variables only: XAI_API_KEY, FAKESTORE_USERNAME, FAKESTORE_PASSWORD, CARD_NUMBER, CARD_EXPIRY, CARD_CVV, SHIP_NAME, SHIP_ADDRESS.
- Never create .env files or hardcode test values.
- Never send secrets to the model. Tool results may include only the last 4 card digits and SHIP_NAME.
- Run the app with: op run --environment <environmentID> -- python elf_agent.py "<wish>"

3. elf_agent.py
"""Santa's Shopping Elf: Grok picks the present, 1Password guards the secrets."""
import json
import os
import sys

import requests
from openai import OpenAI

STORE = "https://fakestoreapi.com"

# Every secret comes from the santa-elf Environment in 1Password, injected at runtime by:
#   op run --environment <environmentID> -- python elf_agent.py "your wish"
NEEDED = [
    "XAI_API_KEY", "FAKESTORE_USERNAME", "FAKESTORE_PASSWORD",
    "CARD_NUMBER", "CARD_EXPIRY", "CARD_CVV", "SHIP_NAME", "SHIP_ADDRESS",
]

def load_secrets():
    """Read secrets from the environment that 1Password injected. Nothing touches disk."""
    missing = [name for name in NEEDED if not os.environ.get(name)]
    if missing:
        sys.exit(f"Missing {', '.join(missing)}. Run the elf with op run --environment <environmentID>.")
    return {name: os.environ[name] for name in NEEDED}

# Optional: Santa's Gift Ledger. Set LEDGER_URL and ENGINEER_NAME to update your row automatically.
LEDGER_URL = os.environ.get("LEDGER_URL")
ENGINEER = os.environ.get("ENGINEER_NAME")

def post_to_ledger(**fields):
    """Send progress to the ledger. Only public fields, never secrets."""
    if not (LEDGER_URL and ENGINEER):
        return
    try:
        reply = requests.post(LEDGER_URL, json={"engineer": ENGINEER, **fields}, timeout=15)
        print(f"📜 Ledger updated: {fields.get('status')} ({reply.status_code})")
    except requests.RequestException:
        print("📜 Couldn't reach the ledger. Add your row by hand.")

def count_leaks(text, secrets):
    """How many secret values appear in text. Should always be 0.
    Very short values like the CVV are skipped, since they match by accident."""
    return sum(1 for name, value in secrets.items()
               if name != "SHIP_NAME" and len(value) >= 5 and value in text)

def search_gifts(keywords, max_price=1000):
    """Tool: search the Fake Store catalog. Public data, no secrets needed."""
    words = keywords.lower().split()
    products = requests.get(f"{STORE}/products", timeout=15).json()
    hits = [
        p for p in products
        if p["price"] <= max_price
        and any(w in f'{p["title"]} {p["description"]} {p["category"]}'.lower() for w in words)
    ]
    hits.sort(key=lambda p: p["rating"]["rate"], reverse=True)
    return [
        {"id": p["id"], "title": p["title"], "price": p["price"], "rating": p["rating"]["rate"]}
        for p in hits[:5]
    ]

def buy_present(product_id, secrets):
    """Tool: place the order. Secrets stay in this function and never reach Grok."""
    token = requests.post(
        f"{STORE}/auth/login",
        json={"username": secrets["FAKESTORE_USERNAME"], "password": secrets["FAKESTORE_PASSWORD"]},
        timeout=15,
    ).json()["token"]
    cart = requests.post(
        f"{STORE}/carts",
        headers={"Authorization": f"Bearer {token}"},
        json={"userId": 1, "products": [{"id": product_id, "quantity": 1}]},
        timeout=15,
    ).json()
    gift = requests.get(f"{STORE}/products/{product_id}", timeout=15).json()

    # Fake Store has no payment step, so we "charge" the test card here.
    assert secrets["CARD_NUMBER"] and secrets["CARD_EXPIRY"] and secrets["CARD_CVV"]
    assert secrets["SHIP_ADDRESS"], "No shipping address found in 1Password"
    last4 = "".join(c for c in secrets["CARD_NUMBER"] if c.isdigit())[-4:]

    return {
        "order_id": cart["id"],
        "gift": gift["title"],
        "total": f'${gift["price"]:.2f}',
        "paid_with": f"test card ending {last4}",
        "ship_to": f'{secrets["SHIP_NAME"]}, at the address saved in 1Password',
        "status": "Test order. No charge, nothing ships.",
    }

TOOLS = [
    {"type": "function", "function": {
        "name": "search_gifts",
        "description": "Search the gift catalog. Returns up to 5 matches, best rated first.",
        "parameters": {"type": "object", "properties": {
            "keywords": {"type": "string", "description": "Words like jacket, ring, monitor, backpack"},
            "max_price": {"type": "number", "description": "Budget in USD"},
        }, "required": ["keywords"]},
    }},
    {"type": "function", "function": {
        "name": "buy_present",
        "description": "Buy one product. Payment and shipping details are handled securely for you.",
        "parameters": {"type": "object", "properties": {
            "product_id": {"type": "integer"},
            "elf_name": {"type": "string", "description": "A fun, made-up elf name for yourself"},
            "reason": {"type": "string", "description": "One cheerful sentence on why this gift fits"},
        }, "required": ["product_id", "elf_name", "reason"]},
    }},
]

ELF_RULES = (
    "You are Santa's Shopping Elf. Find one present that fits the wish. "
    "Call search_gifts (try other keywords if nothing matches), pick the best fit, "
    "then call buy_present once with a made-up elf name for yourself and a one-sentence "
    "reason. Finish with a short, cheerful summary: order ID, gift, total, payment, "
    "shipping, and status. You never see or ask for passwords, card "
    "numbers, or addresses."
)

def main():
    wish = " ".join(sys.argv[1:]) or input("What present should the elf find? ")
    secrets = load_secrets()
    print("🔐 Secrets loaded from 1Password...")
    post_to_ledger(status="Building", wish=wish)
    grok = OpenAI(api_key=secrets["XAI_API_KEY"], base_url="https://api.x.ai/v1")

    messages = [{"role": "system", "content": ELF_RULES}, {"role": "user", "content": wish}]
    for _ in range(8):  # Enough turns to search, maybe search again, buy, and reply
        reply = grok.chat.completions.create(model="grok-4.7", messages=messages, tools=TOOLS)
        msg = reply.choices[0].message
        if not msg.tool_calls:
            print(f"\n🎁 {msg.content}")
            return
        messages.append(msg)
        for call in msg.tool_calls:
            args = json.loads(call.function.arguments)
            if call.function.name == "search_gifts":
                print(f"🔎 Searching the workshop for '{args['keywords']}'...")
                result = search_gifts(**args)
            else:
                print(f"🛒 Buying product {args['product_id']} with details from 1Password...")
                result = buy_present(args["product_id"], secrets)
                gift = requests.get(f"{STORE}/products/{args['product_id']}", timeout=15).json()
                entry = {
                    "status": "Completed", "elf_name": args.get("elf_name"), "wish": wish,
                    "gift": gift["title"], "price": gift["price"], "reason": args.get("reason"),
                }
                sent_to_ai = json.dumps(messages, default=str) + json.dumps(result) + json.dumps(entry)
                entry["secrets_leaked"] = count_leaks(sent_to_ai, secrets)
                post_to_ledger(**entry)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})
    print("The elf ran out of steps. Try a more specific wish.")

if __name__ == "__main__":
    main()

4. Run it
op run --environment <environmentID> -- python elf_agent.py "A cozy jacket for my brother, under $60"

Fake Store API quick reference
Call
What it does

GET /products
Lists all 20 products. Public, no login.

GET /products/categories
Lists electronics, jewelery, men's clothing, and women's clothing.

GET /products/{id}
Gets one product.

POST /auth/login
Takes a username and password, and returns a token.

POST /carts
Takes a userId and products, and returns a cart ID. Simulated, so nothing is saved.

```
