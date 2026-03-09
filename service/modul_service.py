"""Service-Schicht für die tabellarische Modulansicht.

Die Klasse bereitet Belegungen für die UI auf und delegiert fachliche
Validierung von Notenänderungen an die Domänenobjekte.
"""

from __future__ import annotations

from dataclasses import dataclass

from domäne.modelle import Belegung, Student

from service.student_repo import StudentRepo


def _format_note(note: float) -> str:
    return f"{note:.1f}"


@dataclass(frozen=True)
class ModulZeileDaten:
    """Repräsentiert genau eine Tabellenzeile der Modulansicht."""

    row_key: str
    name: str
    kürzel: str
    ects: str
    noten: tuple[str, str, str]
    status: str


@dataclass(frozen=True)
class ModulTabellenDaten:
    """Bündelt alle Zeilen der Modulansicht in einem unveränderlichen DTO."""

    zeilen: tuple[ModulZeileDaten, ...]


class ModulService:
    """Liefert UI-Daten für Module und speichert Notenänderungen."""

    def __init__(self, repo: StudentRepo) -> None:
        self.repo = repo

    def lade_modul_tabellen_daten(self) -> ModulTabellenDaten:
        student = self.repo.laden()
        return self._berechne_modul_tabellen_daten(student)

    def _berechne_modul_tabellen_daten(
        self, student: Student
    ) -> ModulTabellenDaten:
        """Übersetzt die Domänenobjekte in flache Tabellenzeilen."""
        zeilen: list[ModulZeileDaten] = []
        for modul in student.studiengang.module:
            belegung = self._belegung_holen(student, modul.kürzel)
            noten = belegung.noten
            zeilen.append(
                ModulZeileDaten(
                    row_key=modul.kürzel,
                    name=modul.name,
                    kürzel=modul.kürzel,
                    ects=str(modul.ects),
                    noten=(
                        _format_note(noten[0]) if len(noten) > 0 else "",
                        _format_note(noten[1]) if len(noten) > 1 else "",
                        _format_note(noten[2]) if len(noten) > 2 else "",
                    ),
                    status=belegung.status.value,
                )
            )
        return ModulTabellenDaten(zeilen=tuple(zeilen))

    def note_setzen(
        self,
        kürzel: str,
        versuch: int,
        roher_wert: str,
    ) -> None:
        """Trägt eine Note ein oder löscht sie bei leerer Eingabe."""
        student = self.repo.laden()
        modul = student.studiengang.modul_by_kürzel(kürzel)
        if modul is None:
            raise ValueError(
                f"Modul mit Kürzel '{kürzel}' wurde nicht gefunden."
            )

        belegung = self._belegung_holen(student, kürzel)

        wert = roher_wert.strip().replace(",", ".")
        if not wert:
            belegung.note_löschen(versuch)
            self.speichern(student)
            return

        try:
            note = float(wert)
        except ValueError as exc:
            raise ValueError("Note muss eine Zahl sein.") from exc

        belegung.note_setzen(versuch, note)

        self.speichern(student)

    def note_löschen(self, kürzel: str, versuch: int) -> None:
        student = self.repo.laden()
        modul = student.studiengang.modul_by_kürzel(kürzel)
        if modul is None:
            raise ValueError(
                f"Modul mit Kürzel '{kürzel}' wurde nicht gefunden."
            )

        belegung = self._belegung_holen(student, kürzel)
        belegung.note_löschen(versuch)
        self.speichern(student)

    def _belegung_holen(self, student: Student, modul_kürzel: str) -> Belegung:
        """Liefert die fachlich erwartete Belegung zu einem Modulkürzel."""
        belegung = student.belegung_by_modul(modul_kürzel)
        if belegung is None:
            raise ValueError(
                f"Fehlende Belegung für Modul '{modul_kürzel}'. "
                f"Alle Belegungen müssen vorinitialisiert sein."
            )
        return belegung

    def speichern(self, student: Student) -> None:
        self.repo.speichern(student)
