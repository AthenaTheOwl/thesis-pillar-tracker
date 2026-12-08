from __future__ import annotations

import argparse
import sys
from pathlib import Path

from thesis_pillar_tracker.model import (
    ArtifactError,
    create_pillar,
    create_quarterly_snapshot,
    latest_review_proposal,
    load_pillars,
)
from thesis_pillar_tracker.scoring import (
    append_evidence,
    create_monthly_review,
    rank_pillars,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tpt",
        description="Create and validate thesis pillar review artifacts.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    new_pillar = subparsers.add_parser("new-pillar", help="create a pillar file")
    add_root(new_pillar)
    new_pillar.add_argument("--id", required=True)
    new_pillar.add_argument("--title", required=True)
    new_pillar.add_argument("--claim", required=True)
    new_pillar.add_argument("--falsification", required=True)
    new_pillar.add_argument("--created")
    new_pillar.set_defaults(func=cmd_new_pillar)

    log_evidence = subparsers.add_parser("log-evidence", help="append evidence")
    add_root(log_evidence)
    log_evidence.add_argument("--pillar", required=True)
    log_evidence.add_argument("--source", required=True)
    log_evidence.add_argument("--verdict", required=True)
    log_evidence.add_argument("--note", required=True)
    log_evidence.add_argument("--date")
    log_evidence.set_defaults(func=cmd_log_evidence)

    monthly = subparsers.add_parser("monthly-review", help="create a monthly review")
    add_root(monthly)
    monthly.add_argument("--month", required=True)
    monthly.add_argument("--force", action="store_true")
    monthly.set_defaults(func=cmd_monthly_review)

    quarterly = subparsers.add_parser(
        "quarterly-snapshot",
        help="create a quarterly binding-constraint snapshot",
    )
    add_root(quarterly)
    quarterly.add_argument("--quarter", required=True)
    quarterly.add_argument("--binding-constraint", required=True)
    quarterly.add_argument("--delta", required=True)
    quarterly.add_argument("--confidence", default="low")
    quarterly.add_argument("--force", action="store_true")
    quarterly.set_defaults(func=cmd_quarterly_snapshot)

    validate = subparsers.add_parser("validate", help="run pillar schema validation")
    add_root(validate)
    validate.set_defaults(func=cmd_validate)

    show = subparsers.add_parser(
        "show",
        help="print a ranked, readable standing of the thesis pillars",
    )
    add_root(show)
    show.set_defaults(func=cmd_show)

    return parser


def add_root(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--root",
        default=".",
        help="repo root to read and write; defaults to the current directory",
    )


def cmd_new_pillar(args: argparse.Namespace) -> int:
    path = create_pillar(
        pillar_id=args.id,
        title=args.title,
        claim=args.claim,
        falsification=args.falsification,
        root=Path(args.root),
        created=args.created,
    )
    print(path)
    return 0


def cmd_log_evidence(args: argparse.Namespace) -> int:
    path = append_evidence(
        pillar_id=args.pillar,
        verdict=args.verdict,
        source=args.source,
        note=args.note,
        root=Path(args.root),
        event_date=args.date,
    )
    print(path)
    return 0


def cmd_monthly_review(args: argparse.Namespace) -> int:
    path = create_monthly_review(
        root=Path(args.root),
        month=args.month,
        force=args.force,
    )
    print(path)
    return 0


def cmd_quarterly_snapshot(args: argparse.Namespace) -> int:
    path = create_quarterly_snapshot(
        root=Path(args.root),
        quarter=args.quarter,
        binding_constraint=args.binding_constraint,
        delta=args.delta,
        confidence=args.confidence,
        force=args.force,
    )
    print(path)
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    """Read the committed pillars and print a ranked standing (no args needed)."""
    pillars = load_pillars(Path(args.root))
    if not pillars:
        print("no pillars found under thesis/ — run `tpt new-pillar` first.")
        return 0
    standings = rank_pillars(pillars)

    print("thesis pillar standing - ranked by how strongly accepted evidence")
    print("still backs each constraint (CONFIRMS +1, WEAKENS -1, INVALIDATES -2)\n")

    header = (
        f"{'#':>2}  {'pillar':<22} {'standing':<15} "
        f"{'score':>5} {'evid':>4} {'latest':<11} title"
    )
    print(header)
    print("-" * len(header))
    for index, standing in enumerate(standings, start=1):
        print(
            f"{index:>2}  "
            f"{standing.id[:22]:<22} "
            f"{standing.standing:<15} "
            f"{standing.score:>+5} "
            f"{len(standing.real_evidence):>4} "
            f"{standing.latest_verdict:<11} "
            f"{standing.title[:48]}"
        )

    strongest = standings[0]
    weakest = standings[-1]
    print(
        f"\nstrongest constraint: {strongest.id} "
        f"({strongest.standing}, score {strongest.score:+d} from "
        f"{len(strongest.real_evidence)} evidence rows)."
    )
    if weakest.score < 0:
        print(
            f"watch: {weakest.id} is {weakest.standing} "
            f"(score {weakest.score:+d}); latest evidence {weakest.latest_verdict}. "
            "review before next monthly close."
        )
    proposal = latest_review_proposal(Path(args.root))
    if proposal:
        print(f"\nReview proposal dated {proposal.path.stem}\n{proposal.summary}")
        print(f"Read the observations and sources in {proposal.path.relative_to(args.root).as_posix()}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    from thesis_pillar_tracker.validation import validate_repo

    validate_repo(Path(args.root))
    print("OK: pillar schema validated.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    arguments = sys.argv[1:] if argv is None else argv
    args = parser.parse_args(arguments or ["show"])
    try:
        return args.func(args)
    except ArtifactError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
