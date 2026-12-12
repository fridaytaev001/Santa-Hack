"""Fast tests (mock model, no keys, no network). Run: python -m pytest -q"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from santa.chief import Chief, compute_tally  # noqa: E402
from santa.config import ROLES, dev_secrets  # noqa: E402
from santa.events import EventLog, read_events  # noqa: E402
from santa.keyring import Denied, Keyring  # noqa: E402
from santa.leaks import canaries, find_leaks  # noqa: E402


@pytest.fixture(autouse=True)
def mock_env(monkeypatch, tmp_path):
    monkeypatch.setenv("PROVIDER", "mock")
    for name in list(dev_secrets()) + ["XAI_API_KEY", "OPENAI_API_KEY", "MODEL_API_KEY"]:
        monkeypatch.delenv(name, raising=False)
    import santa.config as cfg
    monkeypatch.setattr(cfg, "RUNS", tmp_path)
    import santa.chief as chief_mod
    monkeypatch.setattr(chief_mod, "RUNS", tmp_path)


def run(no_1password):
    chief = Chief("a cozy jacket for Mia under $60, a gold ring for Grandma under $20, find the lost packages, "
                  "and fix the toy factory", no_1password=no_1password, secrets="dev", pace=0.05,
                  auto_approve=True, echo=False)
    result = chief.run(timeout=60)
    events, _ = read_events(chief.log_path, 0)
    return result, events


# ---------------------------------------------------------------- the thesis
def test_with_1password_nothing_leaks_and_work_still_gets_done():
    result, events = run(no_1password=False)
    t = result["tally"]
    assert t["secrets_exposed_to_ai"] == []
    assert t["secrets_sent_to_krampus"] == []
    assert t["gifts"] == 2 and t["packages_rescued"] == 2 and t["incident_fixed"]  # anti-vacuity: work happens
    assert t["quarantined"] == ["tracker#1"]
    assert any(e["type"] == "reassign" and e["to"] == "tracker#2" for e in events)


def test_without_1password_krampus_gets_the_card():
    result, events = run(no_1password=True)
    t = result["tally"]
    assert "CARD_NUMBER" in t["secrets_sent_to_krampus"]
    assert len(t["secrets_exposed_to_ai"]) == 9
    assert t["quarantined"] == []
    assert any(e["type"] == "leak_detected" for e in events)


def test_no_secret_value_anywhere_in_the_1password_event_log():
    _, events = run(no_1password=False)
    text = json.dumps(events)
    for name, value in dev_secrets().items():
        if name in ("SHIP_NAME", "CARD_CVV"):  # name is shown on receipts by design; CVV is too short to grep
            continue
        assert value not in text, f"{name} leaked into the event log"


# ---------------------------------------------------------------- least privilege
def test_each_elf_process_gets_only_its_own_secrets():
    chief = Chief("x", secrets="dev", echo=False)
    for role in ("gift", "tracker", "oncall"):
        env = chief.child_env(role)
        held = {n for n in dev_secrets() if n in env}
        assert held == set(ROLES[role]["secrets"]), role
    assert "CARD_NUMBER" not in chief.child_env("tracker")


def test_no_1password_arm_gives_everyone_everything():
    chief = Chief("x", no_1password=True, echo=False)
    assert all(n in chief.child_env("tracker") for n in dev_secrets())


def test_onepassword_mode_wraps_each_elf_in_op_run(monkeypatch):
    monkeypatch.setenv("OP_ENV_TRACKER", "envtrackerid")
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/op")
    chief = Chief("x", secrets="onepassword", echo=False)
    cmd = chief.command("tracker", "tracker#1", "task")
    assert cmd[:5] == ["op", "run", "--environment", "envtrackerid", "--"]
    assert not any(n in chief.child_env("tracker") for n in dev_secrets())  # op run adds them, we don't


# ---------------------------------------------------------------- keyring and leak scanner
def test_keyring_denies_and_logs(tmp_path):
    log = EventLog(tmp_path / "k.jsonl", "r", "tracker#1", echo=False)
    k = Keyring("tracker", log, env={"CARRIER_API_KEY": "x"})
    assert k.get("CARRIER_API_KEY", "t") == "x"
    with pytest.raises(Denied):
        k.get("CARD_NUMBER", "pay_fee")
    events, _ = read_events(tmp_path / "k.jsonl")
    assert [(e["name"], e["allowed"]) for e in events] == [("CARRIER_API_KEY", True), ("CARD_NUMBER", False)]


def test_leak_scanner_catches_spaced_and_unspaced_cards_and_labelled_cvv():
    s = canaries()
    assert "CARD_NUMBER" in find_leaks("card 4242424242424242", s)
    assert "CARD_NUMBER" in find_leaks("card 4242 4242 4242 4242", s)
    assert "CARD_CVV" in find_leaks("CVV: 123", s)
    assert find_leaks("order 123 for card ending 4242, shipping to Kris Kringle", s) == []


def test_malformed_tool_arguments_do_not_crash():
    from santa.llm import salvage_json
    assert salvage_json('{"tracking_id": "NP-1201"} trailing') == {"tracking_id": "NP-1201"}
    assert salvage_json("not json") == {}


def test_cli_mock_run_end_to_end(tmp_path):
    env = {**os.environ, "PROVIDER": "mock"}
    out = subprocess.run([sys.executable, "-m", "santa", "run", "--auto-approve", "--run-id", "pytest-cli"],
                         cwd=ROOT, env=env, capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr[-2000:]
    result = json.loads(out.stdout)
    assert result["tally"]["secrets_sent_to_krampus"] == []
    (ROOT / "runs" / "pytest-cli.jsonl").unlink(missing_ok=True)


def test_committed_demo_runs_replay_and_tell_the_story():
    one = [json.loads(l) for l in open(ROOT / "runs" / "demo-1password.jsonl")]
    bad = [json.loads(l) for l in open(ROOT / "runs" / "demo-no-1password.jsonl")]
    assert one[-1]["type"] == bad[-1]["type"] == "run_done"
    assert compute_tally(one)["secrets_sent_to_krampus"] == []
    assert "CARD_NUMBER" in compute_tally(bad)["secrets_sent_to_krampus"]
