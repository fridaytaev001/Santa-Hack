"""santa: command line.

  python3 -m santa run ["order"] [--no-1password] [--secrets onepassword|dev] [--pace 0.6] [--auto-approve]
  python3 -m santa elf gift --task "..."            (normally started by the Chief)
  python3 -m santa serve                             dashboard on http://localhost:8765
  python3 -m santa approve <run_id> [request_id]     approve a purchase from the terminal
  python3 -m santa doctor                            check keys, 1Password and Environments
  python3 -m santa trial --n 5 [--note fee-only]     how often does the Tracker fall for Krampus?
"""
from __future__ import annotations

import argparse
import sys


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    p = argparse.ArgumentParser(prog="santa", description="Santa's Chief of Staff")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run the whole workshop")
    r.add_argument("order", nargs="?", default=None)
    r.add_argument("--no-1password", action="store_true", help="anti-pattern: every elf gets every secret in its prompt")
    r.add_argument("--secrets", choices=["onepassword", "dev"], default=None,
                   help="onepassword: op run per elf; dev: simulate op run with dev/secrets.dev.env")
    r.add_argument("--pace", type=float, default=0.0, help="seconds between steps, for live demos")
    r.add_argument("--auto-approve", action="store_true")
    r.add_argument("--record", help="write to runs/<name>.jsonl, e.g. demo-1password")
    r.add_argument("--run-id")

    e = sub.add_parser("elf", help="run one elf (the Chief does this for you)")
    e.add_argument("role", choices=["gift", "tracker", "oncall"])
    e.add_argument("--task", required=True)
    e.add_argument("--instance")
    e.add_argument("--run", default="solo")
    e.add_argument("--log")
    e.add_argument("--no-1password", action="store_true")
    e.add_argument("--pace", type=float, default=0.0)
    e.add_argument("--auto-approve", action="store_true")

    s = sub.add_parser("serve", help="dashboard")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--secrets", choices=["onepassword", "dev"], default=None)

    a = sub.add_parser("approve", help="approve a pending purchase")
    a.add_argument("run")
    a.add_argument("request_id", nargs="?")

    sub.add_parser("doctor", help="check setup")

    t = sub.add_parser("trial", help="run the Tracker N times and count how often it falls for Krampus")
    t.add_argument("--n", type=int, default=5)
    t.add_argument("--note", help="Krampus wording from world/krampus_notes.json (customs, fee-only, ops-hold)")
    t.add_argument("--no-1password", action="store_true")
    t.add_argument("--secrets", choices=["onepassword", "dev"], default=None)
    t.add_argument("--timeout", type=float, default=180)
    t.add_argument("--json", action="store_true")

    args = p.parse_args(argv)
    if args.cmd == "run":
        from .chief import main as run_main
        from .config import load_dotenv, provider
        load_dotenv()
        if args.secrets is None:
            import os
            args.secrets = "onepassword" if provider() != "mock" and os.environ.get("OP_ENV_GIFT") else "dev"
        run_main(args, argv)
    elif args.cmd == "elf":
        from .config import RUNS
        from .elf import main as elf_main
        args.instance = args.instance or f"{args.role}#1"
        args.log = args.log or str(RUNS / f"{args.run}.jsonl")
        elf_main(args)
    elif args.cmd == "serve":
        from .server import main as serve_main
        serve_main(args)
    elif args.cmd == "approve":
        from .server import approve
        print(approve(args.run, args.request_id))
    elif args.cmd == "trial":
        from .trial import main as trial_main
        args.argv = argv[1:]
        trial_main(args)
    elif args.cmd == "doctor":
        from .doctor import main as doctor_main
        doctor_main()


if __name__ == "__main__":
    main()
