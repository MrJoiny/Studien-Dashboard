"""Passive Dashboard-Ansicht für Begrüßung, KPIs und ECTS-Fortschritt."""

from __future__ import annotations

from typing import Any

from service.dashboard_service import DashboardDaten
from textual.app import ComposeResult
from textual.containers import Center, Horizontal, Vertical
from textual.widgets import ProgressBar, Static


class DashboardScreen(Vertical):
    """Rendert die vom DashboardService vorbereiteten Kennzahlen."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.dashboard_daten: DashboardDaten | None = None

    def compose(self) -> ComposeResult:
        with Center(id="hello-row"):
            yield Static("Hallo", id="hello-tile")

        with Horizontal(id="kpi-row"):
            yield Static(id="notendurchschnitt-kpi", classes="kpi")
            yield Static(id="naechste-module-kpi", classes="kpi")

        with Center(id="progress-row"):
            with Vertical(id="progress-box"):
                yield Static("ECTS-Fortschritt", id="progress-title")
                with Center(id="ects-bar-wrap"):
                    yield ProgressBar(
                        total=100,
                        id="ects-bar",
                        show_eta=False,
                    )
                with Center(id="ects-text-wrap"):
                    yield Static(id="ects-text")

    def on_mount(self) -> None:
        self.zeige_kpis()

    @staticmethod
    def _status_aus_delta(delta: float) -> tuple[str, str, str]:
        """Leitet aus der Zielabweichung Text, CSS-Klasse und Farbe ab."""
        if delta <= 0:
            return "Im Plan", "ok", "#78b59a"
        if delta <= 0.5:
            return "Achtung", "warn", "#e2b35b"
        return "Kritisch", "kritisch", "#d97878"

    def _setze_kpi_status_klasse(
        self, widget: Static, status_klasse: str
    ) -> None:
        """Aktualisiert die farbliche Markierung einer KPI-Kachel."""
        widget.set_class(status_klasse == "ok", "kpi--ok")
        widget.set_class(status_klasse == "warn", "kpi--warn")
        widget.set_class(status_klasse == "kritisch", "kpi--kritisch")

    def zeige_kpis(self) -> None:
        """Rendert entweder Platzhalter oder die aktuellen KPI-Werte."""
        notendurchschnitt_kpi = self.query_one(
            "#notendurchschnitt-kpi", Static
        )
        nächste_module_kpi = self.query_one("#naechste-module-kpi", Static)

        if self.dashboard_daten is None:
            self._setze_kpi_status_klasse(notendurchschnitt_kpi, "warn")

            notendurchschnitt_kpi.update(
                "\n".join(
                    [
                        "[b]Notendurchschnitt[/b]",
                        "[bold]-[/bold]",
                        "Ziel <= -",
                        "Status: [#e2b35b][b]Keine Daten[/b][/]",
                    ]
                )
            )

            nächste_module_kpi.update(
                "\n".join(
                    [
                        "[b]Nächste 5 Module[/b]",
                        "[bold]-[/bold]",
                        "Ø nötig: -",
                    ]
                )
            )

            bar = self.query_one("#ects-bar", ProgressBar)
            bar.total = 100
            bar.update(progress=0)

            self.query_one("#ects-text", Static).update("-")

            return

        daten = self.dashboard_daten
        status_1, status_klasse_1, status_farbe_1 = self._status_aus_delta(
            daten.delta_zum_ziel
        )

        self._setze_kpi_status_klasse(notendurchschnitt_kpi, status_klasse_1)

        notendurchschnitt_kpi.update(
            "\n".join(
                [
                    "[b]Notendurchschnitt[/b]",
                    (
                        f"[bold]{daten.aktueller_schnitt:.2f}[/bold] "
                        f"(Ziel <= {daten.ziel_schnitt:.2f})"
                    ),
                    f"Status: [{status_farbe_1}][b]{status_1}[/b][/]",
                ]
            )
        )

        nächste_module_kpi.update(
            "\n".join(
                [
                    "[b]Nächste 5 Module[/b]",
                    (
                        "[bold]Ø "
                        f"{daten.erforderlicher_schnitt_nächste_5:.2f} "
                        "nötig[/bold]"
                    ),
                    f"Für Ziel <= {daten.ziel_schnitt:.2f}",
                ]
            )
        )

        bar = self.query_one("#ects-bar", ProgressBar)
        bar.total = daten.ziel_ects
        bar.update(progress=min(daten.erreichte_ects, daten.ziel_ects))

        self.query_one("#ects-text", Static).update(
            f"{daten.erreichte_ects}/{daten.ziel_ects} ECTS "
            f"({daten.ects_fortschritt_prozent:.1f}%), {daten.rest_ects} offen"
        )

    def aktualisieren(self, daten: DashboardDaten | None) -> None:
        self.dashboard_daten = daten

        hello = self.query_one("#hello-tile", Static)

        if self.dashboard_daten is None:
            hello.update("Hallo")
        else:
            hello.update(f"Hallo {self.dashboard_daten.student_name}")

        self.zeige_kpis()
