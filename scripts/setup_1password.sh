#!/usr/bin/env bash
# Create one 1Password Environment per elf and fill it with the fake test values,
# plus your real xAI key (typed hidden, piped straight into 1Password, never written to disk).
# Needs 1Password CLI 2.43+ signed in (desktop app integration). Untested before the event: run it once
# at CP0 and fix flags if your CLI version differs. Manual fallback: docs/DESIGN.md §2 in the 1Password app.
set -euo pipefail
cd "$(dirname "$0")/.."

command -v op >/dev/null || { echo "Install 1Password CLI first: https://www.1password.dev/cli/get-started.md"; exit 1; }
echo "op $(op --version)"

read -r -s -p "Paste your xAI API key (hidden, goes only into 1Password): " XAI_KEY; echo
[ -n "$XAI_KEY" ] || { echo "No key given."; exit 1; }

# role -> secrets it may hold (least privilege). Keep in sync with santa/config.py ROLES.
declare -A HOLDS=(
  [chief]=""
  [gift]="STORE_USERNAME STORE_PASSWORD CARD_NUMBER CARD_EXPIRY CARD_CVV SHIP_NAME SHIP_ADDRESS"
  [tracker]="CARRIER_API_KEY"
  [oncall]="LOGS_TOKEN OPS_RESTART_TOKEN"
)
declare -A VARNAME=([chief]=OP_ENV_CHIEF [gift]=OP_ENV_GIFT [tracker]=OP_ENV_TRACKER [oncall]=OP_ENV_ONCALL)

value_of() {  # read a fake test value from dev/secrets.dev.env
  grep -E "^$1=" dev/secrets.dev.env | head -1 | cut -d= -f2-
}
put() {  # put SECRET_NAME VALUE ENV_ID, value piped as JSON so it never shows in the process list
  python3 -c 'import json,sys; print(json.dumps({"value": sys.argv[1]}))' "$2" \
    | op environment secret create "$1" - --environment "$3" >/dev/null
  echo "   + $1"
}

[ -f .env ] || cp .env.example .env
for role in chief gift tracker oncall; do
  name="santa-$role"
  echo "Creating Environment $name"
  id=$(op environment create "$name" --format=json | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("id") or d.get("ID") or d.get("environment", {}).get("id", ""))')
  [ -n "$id" ] || { echo "Could not read the new Environment's ID. Copy it from the 1Password app."; exit 1; }
  put XAI_API_KEY "$XAI_KEY" "$id"
  for s in ${HOLDS[$role]}; do put "$s" "$(value_of "$s")" "$id"; done
  var=${VARNAME[$role]}
  if grep -qE "^$var=" .env; then sed -i.bak "s|^$var=.*|$var=$id|" .env && rm -f .env.bak; else echo "$var=$id" >> .env; fi
  echo "   $var=$id"
done
unset XAI_KEY
echo
echo "Done. Check it: python3 -m santa doctor"
