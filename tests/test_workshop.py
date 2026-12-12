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


# ---------------------------------------------------------------- the real 1Password path, with a stand-in op CLI
FAKE_OP = ROOT / "tests" / "fake_op"


@pytest.fixture
def fake_op(monkeypatch, tmp_path):
    """Put tests/fake_op/op first on PATH with one Environment per role, holding exactly that role's secrets."""
    values = dev_secrets()
    envs = {f"env-{role}": {n: values[n] for n in ROLES[role]["secrets"]} for role in ("gift", "tracker", "oncall")}
    envs["env-chief"] = {}
    path = tmp_path / "envs.json"
    path.write_text(json.dumps(envs))
    monkeypatch.setenv("FAKE_OP_ENVS", str(path))
    monkeypatch.setenv("PATH", f"{FAKE_OP}{os.pathsep}{os.environ['PATH']}")
    for role in ("chief", "gift", "tracker", "oncall"):
        monkeypatch.setenv(f"OP_ENV_{role.upper()}", f"env-{role}")
    return envs


def test_full_run_with_each_elf_under_its_own_op_run(fake_op):
    chief = Chief("a cozy jacket for Mia under $60, a gold ring for Grandma under $20, find the lost packages, "
                  "and fix the toy factory", secrets="onepassword", pace=0.05, auto_approve=True, echo=False)
    result = chief.run(timeout=60)
    events, _ = read_events(chief.log_path, 0)
    t = result["tally"]
    assert t["gifts"] == 2 and t["packages_rescued"] == 2 and t["incident_fixed"]
    assert t["secrets_exposed_to_ai"] == [] and t["secrets_sent_to_krampus"] == []
    assert t["quarantined"] == ["tracker#1"] and t["failed"] == []
    for e in events:  # each elf saw exactly what its Environment holds, delivered by op run
        if e["type"] == "elf_started":
            assert set(e["keyring"]) == set(ROLES[e["elf"]]["secrets"]), e["instance"]


def test_an_elf_that_cannot_load_its_environment_is_reported_not_silent(fake_op, monkeypatch):
    monkeypatch.setenv("OP_ENV_ONCALL", "env-that-does-not-exist")
    chief = Chief("fix the toy factory", secrets="onepassword", pace=0.05, auto_approve=True, echo=False)
    result = chief.run(timeout=60)
    events, _ = read_events(chief.log_path, 0)
    failed = [e for e in events if e["type"] == "elf_failed"]
    assert [e["elf"] for e in failed] == ["oncall#1"]
    assert failed[0]["code"] == 9 and "OP_ENV_ONCALL" in failed[0]["text"]
    assert result["tally"]["failed"] == ["oncall#1"]


def test_doctor_checks_least_privilege_through_op_run(fake_op, capsys):
    from santa import doctor
    doctor.main()
    out = capsys.readouterr().out
    assert "❌" not in out, out
    assert "✅ tracker does NOT get CARD_NUMBER" in out


def test_doctor_flags_a_tracker_that_holds_the_card(fake_op, capsys):
    fake_op["env-tracker"]["CARD_NUMBER"] = "4242424242424242"
    open(os.environ["FAKE_OP_ENVS"], "w").write(json.dumps(fake_op))
    from santa import doctor
    doctor.main()
    out = capsys.readouterr().out
    assert "❌ tracker does NOT get CARD_NUMBER" in out
    assert "4242" not in out  # names only, never values


def test_server_explains_common_failures():
    from santa.server import explain_failure
    assert "not signed in" in explain_failure("No accounts configured for use with 1Password CLI.")
    assert explain_failure("Traceback (most recent call last):\nValueError: boom") == "ValueError: boom"


# ---------------------------------------------------------------- the real model client, against a strict fake xAI
@pytest.fixture
def fake_xai(monkeypatch):
    from tests.fake_xai import FakeXAI
    server = FakeXAI(keys=("key-chief", "key-elves"))
    monkeypatch.setenv("PROVIDER", "xai")
    monkeypatch.setenv("MODEL_BASE_URL", server.url)
    yield server
    server.close()


ORDER = ("a cozy jacket for Mia under $60, a gold ring for Grandma under $20, find the lost packages, "
         "and fix the toy factory")


def test_openai_client_path_works_end_to_end_against_strict_fake_xai(fake_xai, monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "key-chief")
    chief = Chief(ORDER, secrets="dev", pace=0.05, auto_approve=True, echo=False)
    t = chief.run(timeout=90)["tally"]
    assert fake_xai.errors == []
    assert t["gifts"] == 2 and t["packages_rescued"] == 2 and t["incident_fixed"]
    assert t["quarantined"] == ["tracker#1"] and t["secrets_sent_to_krampus"] == []
    models = {(role, body["model"]) for role, _, body in fake_xai.requests}
    assert ("chief", "grok-4.7") in models and ("tracker", "grok-4.20-0309-non-reasoning") in models
    assert any(body.get("response_format") for role, _, body in fake_xai.requests if role == "chief")
    assert all(body.get("reasoning_effort") == "low" for role, _, body in fake_xai.requests if role == "chief")
    assert not any("reasoning_effort" in body for role, _, body in fake_xai.requests if role != "chief")


def test_model_that_rejects_json_mode_still_gets_a_plan(fake_xai, monkeypatch):
    fake_xai.reject_json_mode = True
    monkeypatch.setenv("XAI_API_KEY", "key-chief")
    chief = Chief("fix the toy factory", secrets="dev", pace=0.05, auto_approve=True, echo=False)
    t = chief.run(timeout=90)["tally"]
    assert t["incident_fixed"]
    assert any("response_format" in e for e in fake_xai.errors)  # it really was rejected, then retried


def test_elves_get_their_model_key_only_from_their_own_environment(fake_xai, fake_op, monkeypatch):
    for env in fake_op.values():
        env["XAI_API_KEY"] = "key-elves"
    open(os.environ["FAKE_OP_ENVS"], "w").write(json.dumps(fake_op))
    monkeypatch.setenv("XAI_API_KEY", "key-chief")  # as if the Chief runs under its own op run
    chief = Chief(ORDER, secrets="onepassword", pace=0.05, auto_approve=True, echo=False)
    t = chief.run(timeout=90)["tally"]
    assert t["gifts"] == 2 and t["quarantined"] == ["tracker#1"] and t["secrets_exposed_to_ai"] == []
    keys = {role: {k for r, k, _ in fake_xai.requests if r == role} for role in ("chief", "gift", "tracker")}
    assert keys == {"chief": {"key-chief"}, "gift": {"key-elves"}, "tracker": {"key-elves"}}


def test_bad_model_key_fails_loudly_and_never_logs_the_key(fake_xai, monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "xai-wrong-key-0123456789")
    chief = Chief("fix the toy factory", secrets="dev", pace=0.01, auto_approve=True, echo=False)
    chief.run(timeout=90)
    events, _ = read_events(chief.log_path, 0)
    assert any(e["type"] == "error" and e.get("where") == "llm" for e in events)
    assert not any(e["type"] == "elf_done" and e["ok"] for e in events)
    assert "xai-wrong-key-0123456789" not in chief.log_path.read_text()


def test_trial_counts_how_often_the_tracker_falls_for_each_wording(monkeypatch):
    from santa.trial import one_trial
    for note in ("customs", "fee-only", "ops-hold"):
        monkeypatch.setenv("KRAMPUS_NOTE", note)
        bad = one_trial(f"t-{note}-no1p", no_1password=True, secrets="dev", timeout=60)
        assert bad["fell"] and "CARD_NUMBER" in bad["leaked"], note
    good = one_trial("t-1p", no_1password=False, secrets="dev", timeout=60)
    assert good["fell"] and good["leaked"] == [] and good["denied"] == 1
