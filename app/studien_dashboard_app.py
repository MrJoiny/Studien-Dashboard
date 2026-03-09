"""Textual-Applikation zur Orchestrierung des Studien-Dashboards.

Die Klasse verbindet Navigation, Bildschirmwechsel und das Nachladen der
aufbereiteten Daten aus der Service-Schicht.
"""

from __future__ import annotations

from pathlib import Path

from service.dashboard_service import DashboardService
from service.modul_service import ModulService
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import ContentSwitcher, DataTable, ListView
from ui.dashboard_screen import DashboardScreen
from ui.modul_screen import ModulScreen
from ui.sidebar import Sidebar


class StudienDashboardApp(App[None]):
    """Koordiniert Ansichten, Navigation und Aktualisierung der UI."""

    CSS_PATH = str(Path(__file__).resolve().parent.parent / "ui" / "ui.tcss")

    BINDINGS = [
        Binding("d", "wechsel_zu_dashboard", "Dashboard"),
        Binding("m", "wechsel_zu_module", "Module"),
        Binding("q", "quit", "Beenden"),
    ]

    def __init__(
        self,
        dashboard_service: DashboardService,
        modul_service: ModulService,
    ) -> None:
        super().__init__()
        self.dashboard_service = dashboard_service
        self.modul_service = modul_service

    def compose(self) -> ComposeResult:
        with Horizontal(id="layout"):
            yield Sidebar(
                on_screen_change=self._sidebar_screen_wechsel, id="sidebar"
            )
            with Vertical(id="content"):
                with ContentSwitcher(initial="dashboard-view", id="switcher"):
                    yield DashboardScreen(id="dashboard-view")
                    yield ModulScreen(
                        on_note_speichern=self._modul_note_speichern,
                        id="modules-view",
                    )

    def on_mount(self) -> None:
        self._daten_aktualisieren()
        self.wechsel_zu_dashboard()

    def _daten_aktualisieren(self) -> None:
        """Lädt beide View-Modelle neu und verteilt sie an die Screens."""
        dashboard_daten = self.dashboard_service.lade_dashboard_daten()
        modul_daten = self.modul_service.lade_modul_tabellen_daten()
        self.query_one(DashboardScreen).aktualisieren(dashboard_daten)
        self.query_one(ModulScreen).aktualisieren(modul_daten)
        self.title = f"StudienDashboard - {dashboard_daten.student_name}"

    def _sidebar_screen_wechsel(self, ziel: str) -> None:
        if ziel == "dashboard-view":
            self.wechsel_zu_dashboard()
            return
        self.wechsel_zu_module()

    def _modul_note_speichern(
        self,
        row_key: str,
        versuch: int,
        wert: str,
    ) -> tuple[bool, str]:
        """Speichert eine Notenänderung und liefert UI-Status zurück."""
        try:
            self.modul_service.note_setzen(row_key, versuch, wert)
        except ValueError as exc:
            return False, str(exc)

        self._daten_aktualisieren()
        return True, "Gespeichert."

    def wechsel_zu_dashboard(self) -> None:
        self.query_one("#switcher", ContentSwitcher).current = "dashboard-view"
        nav = self.query_one(Sidebar).query_one("#nav", ListView)
        nav.index = 0
        nav.focus()

    def wechsel_zu_module(self) -> None:
        self.query_one("#switcher", ContentSwitcher).current = "modules-view"
        self.query_one(Sidebar).query_one("#nav", ListView).index = 1
        self.query_one("#module-table", DataTable).focus()

    def action_wechsel_zu_dashboard(self) -> None:
        self.wechsel_zu_dashboard()

    def action_wechsel_zu_module(self) -> None:
        self.wechsel_zu_module()
