from __future__ import annotations

from collections.abc import Callable
from typing import Any

from service.modul_service import ModulTabellenDaten
from textual import events
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.coordinate import Coordinate
from textual.widgets import ContentSwitcher, DataTable, Static
from textual.widgets.data_table import RowDoesNotExist

SPALTE_NOTE_1 = 3
SPALTE_NOTE_2 = 4
SPALTE_NOTE_3 = 5

MODUL_SPALTEN = (
    "Name",
    "Kürzel",
    "ECTS",
    "1. Versuch",
    "2. Versuch",
    "3. Versuch",
    "Status",
)


def _row_key_text(row_key: object) -> str:
    value = getattr(row_key, "value", None)
    if isinstance(value, str):
        return value
    return str(row_key)


class ModulScreen(Vertical):
    """Stellt die Modulübersicht tabellarisch dar.

    Die Klasse puffert Zellbearbeitungen lokal, bleibt fachlich passiv und
    delegiert Validierung sowie Persistenz per Callback an die übrigen
    Anwendungsschichten.
    """

    def __init__(
        self,
        on_note_speichern: Callable[[str, int, str], tuple[bool, str]],
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.modul_daten: ModulTabellenDaten | None = None
        self.on_note_speichern = on_note_speichern

        self._bearbeitung_aktiv = False
        self._bearbeitungs_koordinate: Coordinate | None = None
        self._ursprungswert = ""
        self._puffer = ""

    def compose(self) -> ComposeResult:
        yield DataTable(id="module-table")
        yield Static(
            "Nur Notenspalten sind editierbar. "
            "Enter: Bearbeiten/Speichern | Esc: Verwerfen | "
            "Del: Löschen",
            id="hint",
        )
        yield Static("", id="status")

    def on_mount(self) -> None:
        table = self.query_one("#module-table", DataTable)
        table.cursor_type = "cell"
        table.zebra_stripes = True
        table.add_columns(*MODUL_SPALTEN)
        self.zeige_module()
        table.focus()

    def zeige_module(self) -> None:
        table = self.query_one("#module-table", DataTable)
        table.clear(columns=False)

        if self.modul_daten is not None:
            for zeile in self.modul_daten.zeilen:
                table.add_row(
                    zeile.name,
                    zeile.kürzel,
                    zeile.ects,
                    *zeile.noten,
                    zeile.status,
                    key=zeile.row_key,
                )

        if table.row_count > 0:
            table.move_cursor(row=0, column=SPALTE_NOTE_1, animate=False)

    def aktualisieren(self, daten: ModulTabellenDaten | None) -> None:
        self.modul_daten = daten
        self.zeige_module()

    def _ist_noten_spalte(self, spalte: int) -> bool:
        return spalte in {SPALTE_NOTE_1, SPALTE_NOTE_2, SPALTE_NOTE_3}

    def on_key(self, event: events.Key) -> None:
        table = self.query_one("#module-table", DataTable)
        if not table.has_focus:
            return

        switcher = self.app.query_one("#switcher", ContentSwitcher)
        if switcher.current != "modules-view":
            return

        if not self._bearbeitung_aktiv:
            if event.key in {"d", "m", "q"}:
                return

            if event.key == "backspace":
                self._bearbeitung_mit_löschen_starten(nur_letztes_zeichen=True)
                event.stop()
                return

            if event.key == "delete":
                self._bearbeitung_mit_löschen_starten(
                    nur_letztes_zeichen=False
                )
                event.stop()
                return

            if event.key == "enter":
                self._bearbeitung_starten()
                event.stop()
                return

            if event.is_printable and event.character is not None:
                self._bearbeitung_starten(
                    ersetzen=True, erster_wert=event.character
                )
                event.stop()
                return

            return

        if event.key == "enter":
            self._bearbeitung_speichern()
            event.stop()
            return

        if event.key == "escape":
            self._bearbeitung_verwerfen()
            event.stop()
            return

        if event.key == "backspace":
            self._puffer = self._puffer[:-1]
            self._bearbeitungszelle_rendern()
            event.stop()
            return

        if event.key == "delete":
            self._puffer = ""
            self._bearbeitungszelle_rendern()
            event.stop()
            return

        if event.is_printable and event.character is not None:
            self._puffer += event.character
            self._bearbeitungszelle_rendern()
            event.stop()
            return

        event.stop()

    def _bearbeitung_starten(
        self, ersetzen: bool = False, erster_wert: str = ""
    ) -> None:
        table = self.query_one("#module-table", DataTable)
        koordinate = table.cursor_coordinate

        if not table.is_valid_coordinate(koordinate):
            return

        if not self._ist_noten_spalte(koordinate.column):
            self._set_status("Nur Notenspalten sind editierbar.")
            return

        self._bearbeitung_aktiv = True
        self._bearbeitungs_koordinate = koordinate
        self._ursprungswert = str(table.get_cell_at(koordinate))
        self._puffer = erster_wert if ersetzen else self._ursprungswert
        self._bearbeitungszelle_rendern()

    def _bearbeitung_mit_löschen_starten(
        self, nur_letztes_zeichen: bool
    ) -> None:
        table = self.query_one("#module-table", DataTable)
        koordinate = table.cursor_coordinate

        if not table.is_valid_coordinate(koordinate):
            return

        if not self._ist_noten_spalte(koordinate.column):
            self._set_status("Nur Notenspalten sind editierbar.")
            return

        aktueller_wert = str(table.get_cell_at(koordinate))
        neuer_wert = aktueller_wert[:-1] if nur_letztes_zeichen else ""
        self._bearbeitung_starten(ersetzen=True, erster_wert=neuer_wert)

    def _bearbeitung_speichern(self) -> None:
        if (
            not self._bearbeitung_aktiv
            or self._bearbeitungs_koordinate is None
        ):
            return

        koordinate = self._bearbeitungs_koordinate
        table = self.query_one("#module-table", DataTable)
        cell_key = table.coordinate_to_cell_key(koordinate)
        row_key = _row_key_text(cell_key.row_key)
        spalte = koordinate.column

        if spalte == SPALTE_NOTE_1:
            versuch = 1
        elif spalte == SPALTE_NOTE_2:
            versuch = 2
        elif spalte == SPALTE_NOTE_3:
            versuch = 3
        else:
            self._bearbeitung_beenden()
            self._set_status("Nur Notenspalten sind editierbar.")
            return

        erfolgreich, nachricht = self.on_note_speichern(
            row_key, versuch, self._puffer
        )

        if not erfolgreich:
            table.update_cell_at(koordinate, self._ursprungswert)
            self._bearbeitung_beenden()
            self._set_status(f"Fehler: {nachricht}")
            return

        self._bearbeitung_beenden()
        self._set_status(nachricht)

        table = self.query_one("#module-table", DataTable)
        try:
            row_index = table.get_row_index(row_key)
            table.move_cursor(row=row_index, column=spalte, animate=False)
        except RowDoesNotExist:
            pass

    def _bearbeitung_verwerfen(self) -> None:
        if (
            not self._bearbeitung_aktiv
            or self._bearbeitungs_koordinate is None
        ):
            return

        table = self.query_one("#module-table", DataTable)
        table.update_cell_at(
            self._bearbeitungs_koordinate, self._ursprungswert
        )
        self._bearbeitung_beenden()
        self._set_status("Änderung verworfen.")

    def _bearbeitungszelle_rendern(self) -> None:
        if (
            not self._bearbeitung_aktiv
            or self._bearbeitungs_koordinate is None
        ):
            return

        table = self.query_one("#module-table", DataTable)
        table.update_cell_at(self._bearbeitungs_koordinate, self._puffer)

    def _bearbeitung_beenden(self) -> None:
        self._bearbeitung_aktiv = False
        self._bearbeitungs_koordinate = None
        self._ursprungswert = ""
        self._puffer = ""

    def _set_status(self, text: str) -> None:
        self.query_one("#status", Static).update(text)
