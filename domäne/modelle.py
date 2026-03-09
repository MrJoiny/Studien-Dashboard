"""Domänenmodell für Student, Studiengang, Modul und Belegung."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


def _validiere_note(note: float) -> None:
    """Prüft die fachlich zulässige Notenskala von 1.0 bis 5.0."""
    if note < 1.0 or note > 5.0:
        raise ValueError("Eine Note muss zwischen 1.0 und 5.0 liegen.")


class Belegungsstatus(Enum):
    """Fachlich zulässige Bearbeitungszustände einer Belegung."""

    OFFEN = "Offen"
    IN_BEARBEITUNG = "In Bearbeitung"
    BESTANDEN = "Bestanden"
    NICHT_BESTANDEN = "Nicht bestanden"


@dataclass
class Modul:
    """Beschreibt die Stammdaten eines Moduls."""

    name: str
    kürzel: str
    ects: int

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        self.kürzel = self.kürzel.strip()
        if not self.name:
            raise ValueError("Der Modulname darf nicht leer sein.")
        if not self.kürzel:
            raise ValueError("Das Kürzel darf nicht leer sein.")
        if self.ects <= 0:
            raise ValueError("ECTS muss eine positive Ganzzahl sein.")


@dataclass
class Belegung:
    """Repräsentiert die konkrete Belegung eines Moduls durch einen Studenten.

    Sie verwaltet bis zu drei Notenversuche. Der Bearbeitungsstatus ist
    kein frei pflegbares Feld, sondern wird aus dem aktuellen Notenstand
    abgeleitet.
    """

    student_matrikelnummer: int
    modul_kürzel: str
    noten: list[float] = field(default_factory=list)
    status: Belegungsstatus = Belegungsstatus.OFFEN

    def __post_init__(self) -> None:
        self.modul_kürzel = self.modul_kürzel.strip()

        if self.student_matrikelnummer <= 0:
            raise ValueError("Matrikelnummer muss positiv sein.")

        if not self.modul_kürzel:
            raise ValueError("Modul-Kürzel darf nicht leer sein.")

        # Pro Belegung sind fachlich höchstens drei Versuche zulässig.
        if len(self.noten) > 3:
            raise ValueError("Es sind maximal drei Versuche erlaubt.")

        for note in self.noten:
            _validiere_note(note)

        # Ein persistierter Bearbeitungsstatus muss zum Notenstand passen.
        erwarteter_status = self._status_aus_noten()

        if self.status != erwarteter_status:
            raise ValueError("Status passt nicht zum aktuellen Notenstand.")

    def _status_aus_noten(self) -> Belegungsstatus:
        """Leitet den Bearbeitungsstatus aus den Notenversuchen ab."""
        if any(note <= 4.0 for note in self.noten):
            return Belegungsstatus.BESTANDEN
        if not self.noten:
            return Belegungsstatus.OFFEN
        if len(self.noten) < 3:
            return Belegungsstatus.IN_BEARBEITUNG
        return Belegungsstatus.NICHT_BESTANDEN

    def note_setzen(self, versuch: int, note: float) -> None:
        """Trägt einen Notenversuch sequenziell ein oder aktualisiert ihn."""
        if versuch < 1 or versuch > 3:
            raise ValueError("Versuch muss zwischen 1 und 3 liegen.")

        _validiere_note(note)

        index = versuch - 1
        if index < len(self.noten):
            self.noten[index] = note
        elif index == len(self.noten):
            self.noten.append(note)

        # Spätere Versuche sind nur zulässig, wenn die vorherigen bereits
        # vorhanden sind.
        elif index > len(self.noten):
            raise ValueError("Vorherige Versuche fehlen.")

        self.status = self._status_aus_noten()

    def note_löschen(self, versuch: int) -> None:
        """Entfernt nur den zuletzt eingetragenen Versuch.

        So bleiben die Versuche lückenlos gespeichert.
        """
        if versuch < 1 or versuch > 3:
            raise ValueError("Versuch muss zwischen 1 und 3 liegen.")

        index = versuch - 1
        if index >= len(self.noten):
            return

        if index != len(self.noten) - 1:
            raise ValueError(
                "Nur der letzte eingetragene Versuch kann gelöscht werden."
            )

        self.noten.pop()
        self.status = self._status_aus_noten()

    def status_setzen(self, status: Belegungsstatus) -> None:
        """Erlaubt Statusänderungen nur bei fachlich passender Notenlage."""
        if not isinstance(status, Belegungsstatus):
            raise ValueError("Ungültiger Statuswert.")

        erwarteter_status = self._status_aus_noten()
        if status != erwarteter_status:
            raise ValueError(
                "Status muss mit dem aktuellen Notenstand übereinstimmen."
            )
        self.status = status

    def ist_bestanden(self) -> bool:
        return self.status == Belegungsstatus.BESTANDEN

    def relevante_note(self) -> float | None:
        """Liefert die für Kennzahlen relevante erste bestandene Note."""
        for note in self.noten:
            if note <= 4.0:
                return note
        return None


@dataclass
class Studiengang:
    """Bündelt Modulkatalog und Zielwerte des Dashboards."""

    module: list[Modul]
    name: str
    ziel_ects: int
    ziel_schnitt: float

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Studiengangname darf nicht leer sein.")
        if self.ziel_ects <= 0:
            raise ValueError("Ziel-ECTS muss positiv sein.")
        if self.ziel_schnitt < 1.0 or self.ziel_schnitt > 4.0:
            raise ValueError("Ziel-Schnitt muss zwischen 1.0 und 4.0 liegen.")

        gesehene_kürzel: set[str] = set()
        for modul in self.module:
            if modul.kürzel in gesehene_kürzel:
                raise ValueError(f"Doppeltes Kürzel gefunden: {modul.kürzel}")
            gesehene_kürzel.add(modul.kürzel)

    def modul_by_kürzel(self, kürzel: str) -> Modul | None:
        for modul in self.module:
            if modul.kürzel == kürzel:
                return modul
        return None

    def aktueller_schnitt(self, belegungen: list[Belegung]) -> float:
        """Berechnet den aktuellen Schnitt aus den bestandenen Modulen."""
        relevante_noten: list[float] = []
        for belegung in belegungen:
            note = belegung.relevante_note()
            if note is not None:
                relevante_noten.append(note)

        if not relevante_noten:
            return 0.0

        return sum(relevante_noten) / len(relevante_noten)

    def ects_erreicht(self, belegungen: list[Belegung]) -> int:
        ects_by_kürzel = {modul.kürzel: modul.ects for modul in self.module}
        return sum(
            ects_by_kürzel.get(belegung.modul_kürzel, 0)
            for belegung in belegungen
            if belegung.ist_bestanden()
        )

    def bestandene_module_anzahl(self, belegungen: list[Belegung]) -> int:
        return sum(1 for belegung in belegungen if belegung.ist_bestanden())

    def erforderlicher_schnitt(
        self, belegungen: list[Belegung], n: int
    ) -> float:
        if n <= 0:
            return max(1.0, min(4.0, self.ziel_schnitt))

        bestandene = self.bestandene_module_anzahl(belegungen)
        aktueller = self.aktueller_schnitt(belegungen)

        benötigt = (
            self.ziel_schnitt * (bestandene + n) - aktueller * bestandene
        ) / n
        return max(1.0, min(4.0, benötigt))


@dataclass
class Student:
    """Verknüpft Studentenstammdaten mit Studiengang und Belegungen."""

    name: str
    matrikelnummer: int
    studiengang: Studiengang
    belegungen: list[Belegung] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Studentenname darf nicht leer sein.")
        if self.matrikelnummer <= 0:
            raise ValueError("Matrikelnummer muss positiv sein.")

        module_kürzel = {modul.kürzel for modul in self.studiengang.module}
        gesehene_belegungen: set[str] = set()

        for belegung in self.belegungen:
            if belegung.student_matrikelnummer != self.matrikelnummer:
                raise ValueError(
                    "Matrikelnummer der Belegung passt nicht zum Studenten."
                )
            if belegung.modul_kürzel not in module_kürzel:
                raise ValueError(
                    f"Belegung verweist auf unbekanntes Modul: "
                    f"{belegung.modul_kürzel}"
                )
            if belegung.modul_kürzel in gesehene_belegungen:
                raise ValueError(
                    f"Doppelte Belegung für Modul: {belegung.modul_kürzel}"
                )
            gesehene_belegungen.add(belegung.modul_kürzel)

        fehlende_belegungen = module_kürzel - gesehene_belegungen
        if fehlende_belegungen:
            # Für jedes Modul des Studiengangs muss genau eine
            # vorinitialisierte Belegung existieren, damit die Modulübersicht
            # vollständig und direkt bearbeitbar bleibt.
            fehlende = ", ".join(sorted(fehlende_belegungen))
            raise ValueError(
                "Für folgende Module fehlt eine vorinitialisierte Belegung: "
                f"{fehlende}"
            )

    def belegung_by_modul(self, kürzel: str) -> Belegung | None:
        for belegung in self.belegungen:
            if belegung.modul_kürzel == kürzel:
                return belegung
        return None
