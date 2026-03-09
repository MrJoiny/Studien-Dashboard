"""Startpunkt des Python-Prototyps für das Studien-Dashboard.

Die Datei verbindet Persistenz, Service-Schicht und Textual-Applikation
und erlaubt optional die Angabe einer alternativen JSON-Datei.
"""

from __future__ import annotations

import argparse
import sys

import app.studien_dashboard_app as studien_dashboard_app
from persistenz.json_repo import JsonStudentRepo, StudentJsonMapper
from service.dashboard_service import DashboardService
from service.modul_service import ModulService


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Liest optional den Pfad zur JSON-Datei mit den Studentendaten."""
    parser = argparse.ArgumentParser(description="Studien-Dashboard (Textual)")
    parser.add_argument(
        "datei",
        nargs="?",
        default="daten/student.json",
        help="Pfad zur Student-JSON (Default: daten/student.json)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Initialisiert Repository, Services und Textual-Applikation."""
    args = parse_args(argv)

    repo = JsonStudentRepo(args.datei, StudentJsonMapper())
    dashboard_service = DashboardService(repo)
    modul_service = ModulService(repo)

    try:
        dashboard_service.lade_dashboard_daten()
    except ValueError as exc:
        print(f"Fehler beim Laden von '{args.datei}': {exc}", file=sys.stderr)
        return 1

    app = studien_dashboard_app.StudienDashboardApp(
        dashboard_service=dashboard_service,
        modul_service=modul_service,
    )
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
