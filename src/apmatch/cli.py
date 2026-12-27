"""Command line: apmatch new | validate | check | eval | serve | user | verify-audit"""

from __future__ import annotations

import argparse
import getpass
import ipaddress
import json
import shutil
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from .config import ConfigError, list_companies, load_profile
from .connectors import DataError, connect
from .evaluation import evaluate, format_report
from .llm import LLMError
from .models import Vendor
from .normalize import compact, role_name
from .pipeline import Pipeline
from .users import CLERK, VIEWER, UserError, Users


def _new(args: argparse.Namespace) -> int:
    template, target = args.companies / "_template", args.companies / args.id
    if not args.id.replace("-", "").replace("_", "").isalnum() or args.id[0] in "_-":
        raise ConfigError("use letters, digits, '-' and '_' for the company ID")
    if target.exists():
        raise ConfigError(f"{target} already exists")
    shutil.copytree(template, target)
    path = target / "company.yaml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("id: _template", f"id: {args.id}"), encoding="utf-8"
    )
    print(f"Created {target}. Edit company.yaml, then run: apmatch validate {args.id}")
    return 0


def _validate(args: argparse.Namespace) -> int:
    """Load everything once, so that mistakes show up here and not with the first invoice."""
    failed = False
    for company in args.id or list_companies(args.companies):
        try:
            profile = load_profile(args.companies / company)
            pipeline = Pipeline(profile)
            connector = connect(profile)
            vendors = connector.vendors()
            orders = sum(len(connector.open_orders(v.vendor_id)) for v in vendors)
            booked = sum(len(connector.posted_invoices(v.vendor_id)) for v in vendors)
            print(
                f"{company}: ok. {len(vendors)} vendors, {orders} open orders, {booked} earlier invoices, {len(pipeline.policies.sections)} policy sections"
            )
            uncited = [
                c for c, s in pipeline.catalogue.items() if s.policy_query and not pipeline.policies.search(s.policy_query, 1)
            ]
            if uncited:
                print(f"  note: no policy text found for {', '.join(uncited)}")
            without_bank = [v.vendor_id for v in vendors if not v.ibans]
            if without_bank:
                print(
                    f"  note: {len(without_bank)} vendor(s) have no bank account on file, so their accounts always need a check"
                )
            for note in _shared(vendors):
                print(f"  note: {note}")
        except (ConfigError, DataError) as exc:
            failed = True
            print(f"{company}: {exc}", file=sys.stderr)
    return int(failed)


def _shared(vendors: list[Vendor]) -> list[str]:
    """The same business entered twice is how one invoice gets paid twice. Sometimes it is right, so only a note."""
    by_tax, by_iban = defaultdict(set), defaultdict(set)
    for vendor in vendors:
        by_tax[compact(vendor.tax_id)].add(vendor.vendor_id)
        for iban in vendor.ibans:
            by_iban[compact(iban)].add(vendor.vendor_id)
    same_tax = {frozenset(ids) for key, ids in by_tax.items() if key and len(ids) > 1}
    same_bank = {frozenset(ids) for ids in by_iban.values() if len(ids) > 1} - same_tax
    return [f"vendors {', '.join(sorted(ids))} have the same tax ID. Are they one vendor?" for ids in same_tax] + [
        f"vendors {', '.join(sorted(ids))} have the same bank account, but not the same tax ID" for ids in same_bank
    ]


def _check(args: argparse.Namespace) -> int:
    pipeline = Pipeline.for_company(args.companies / args.id, not args.offline, args.today)
    for path in args.files:
        result = pipeline.process(path.read_bytes(), path.name)
        if args.json:
            print(result.model_dump_json(indent=2))
            continue
        print(f"\n{path.name}: {result.decision.outcome.label.upper()}, assigned to {role_name(result.decision.assigned_to)}")
        for finding in result.findings:
            print(f"  [{finding.severity.value}] {finding.message}")
            if finding.citation:
                print(f"      see {finding.citation.document} > {finding.citation.section}")
        for step in result.investigation.next_steps if result.investigation else []:
            print(f"  next: {step}")
    return 0


def _eval(args: argparse.Namespace) -> int:
    names = args.id or sorted(p.parent.name for p in args.gold.glob("*/gold.json"))
    reports = [evaluate(args.gold / name, args.companies, args.llm) for name in names]
    for report in reports:
        print(format_report(report))
    if args.output:
        args.output.write_text(json.dumps(reports, indent=1, ensure_ascii=False), encoding="utf-8")
    return int(any(r["summary"]["false_approvals"] for r in reports))


def _serve(args: argparse.Namespace) -> int:
    import uvicorn

    from .web.app import create_app

    # --allow-host means that a proxy on this computer lets others in.
    local = (args.host == "localhost" or _is_loopback(args.host)) and not args.allow_host
    if not local and not Users(args.data).exist():
        raise UserError("Other computers may only reach the server with a login. First run: apmatch user add NAME --role COMPANY=ROLE")
    app = create_app(args.companies, args.data, not args.offline, args.allow_host, login=not local)
    print(f"Open http://localhost:{args.port}", flush=True)
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


def _is_loopback(host: str) -> bool:
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _user_add(args: argparse.Namespace) -> int:
    roles = {}
    for entry in args.role:
        company, _, role = entry.partition("=")
        if company not in list_companies(args.companies):
            raise UserError(f"There is no company '{company}'. Write --role COMPANY=ROLE")
        known = [CLERK, VIEWER, *load_profile(args.companies / company).approval.roles]
        if role not in known:
            raise UserError(f"{company} has no role '{role}'. Choose from: {', '.join(known)}")
        roles[company] = role
    if args.no_password:
        password = None
    elif args.password_stdin:
        password = sys.stdin.readline().rstrip("\r\n")
    else:
        password = getpass.getpass("Password: ")
        if getpass.getpass("Again: ") != password:
            raise UserError("The two passwords are not the same.")
    Users(args.data).save(args.name, roles, password)
    print(f"{args.name} can work as {', '.join(f'{role} for {company}' for company, role in roles.items())}.")
    return 0


def _user_list(args: argparse.Namespace) -> int:
    for user in Users(args.data).list():
        print(f"{user.name}: {', '.join(f'{company}={role}' for company, role in user.roles.items())}")
    return 0


def _user_remove(args: argparse.Namespace) -> int:
    users = Users(args.data)
    users.remove(args.name)
    print(f"{args.name} was removed.")
    if not users.exist():
        print("That was the last user. A server on this computer now works without a login.")
    return 0


def _user_token(args: argparse.Namespace) -> int:
    print(Users(args.data).token(args.name))
    print("Send it as 'Authorization: Bearer ...'. It is valid for a year and is not shown again.", file=sys.stderr)
    return 0


def _verify(args: argparse.Namespace) -> int:
    from .store import Store

    broken = Store(args.data).verify_audit_trail()
    print(
        "The audit trail is intact." if broken is None else f"The audit trail was changed at event {broken}."
    )
    return int(broken is not None)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        prog="apmatch", description="Check supplier invoices against purchase orders."
    )
    parser.add_argument(
        "--companies", type=Path, default=Path("companies"), help="folder with one folder per company"
    )
    commands = parser.add_subparsers(required=True)

    p = commands.add_parser("new", help="create a company from the template")
    p.add_argument("id")
    p.set_defaults(run=_new)
    p = commands.add_parser("validate", help="check settings and ERP data")
    p.add_argument("id", nargs="*")
    p.set_defaults(run=_validate)
    p = commands.add_parser("check", help="process invoices without storing them")
    p.add_argument("id")
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--json", action="store_true")
    p.add_argument("--offline", action="store_true", help="do not use the LLM")
    p.add_argument("--today", type=date.fromisoformat, help="pretend it is this day (YYYY-MM-DD)")
    p.set_defaults(run=_check)
    p = commands.add_parser("eval", help="measure against known answers; fails if a problem was approved")
    p.add_argument("id", nargs="*")
    p.add_argument("--gold", type=Path, default=Path("evals"))
    p.add_argument("--llm", action="store_true", help="read and explain with the LLM (costs money)")
    p.add_argument("--output", type=Path, help="write the full report as JSON")
    p.set_defaults(run=_eval)
    p = commands.add_parser("serve", help="start the web screen")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--host", default="127.0.0.1", help="0.0.0.0 to let other computers in. Needs users")
    p.add_argument("--allow-host", action="append", default=[], metavar="NAME", help="name in the address bar, e.g. invoices.example.com")
    p.add_argument("--data", type=Path, default=Path("var"))
    p.add_argument("--offline", action="store_true", help="do not use the LLM")
    p.set_defaults(run=_serve)
    p = commands.add_parser("user", help="who may sign in, and in which role")
    actions = p.add_subparsers(required=True)
    p = actions.add_parser("add", help="add a user, or change their roles and password")
    p.add_argument("name")
    p.add_argument("--role", action="append", required=True, metavar="COMPANY=ROLE", help=f"an approval level, '{CLERK}' or '{VIEWER}'. Can be repeated")
    p.add_argument("--password-stdin", action="store_true", help="read the password from the input instead of asking")
    p.add_argument("--no-password", action="store_true", help="for a program that only uses a token")
    p.set_defaults(run=_user_add)
    lister = actions.add_parser("list", help="show all users")
    lister.set_defaults(run=_user_list)
    remove = actions.add_parser("remove", help="remove a user and sign them out")
    remove.add_argument("name")
    remove.set_defaults(run=_user_remove)
    token = actions.add_parser("token", help="create a token for the API")
    token.add_argument("name")
    token.set_defaults(run=_user_token)
    for action in (p, lister, remove, token):
        action.add_argument("--data", type=Path, default=Path("var"))
    p = commands.add_parser("verify-audit", help="check that the audit trail was not changed")
    p.add_argument("--data", type=Path, default=Path("var"))
    p.set_defaults(run=_verify)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (ConfigError, DataError, LLMError, UserError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
