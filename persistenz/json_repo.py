"""JSON-Persistenz für den Python-Prototyp.

Der Mapper steuert die Serialisierung und Deserialisierung zwischen
Dateistruktur und Domänenobjekten. Das Repository übernimmt Laden und
Speichern der JSON-Datei.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from domäne.modelle import (
    Belegung,
    Belegungsstatus,
    Modul,
    Student,
    Studiengang,
)


class StudentJsonMapper:
    """Mappt die Objektstruktur gezielt in JSON und zurück.

    Fachliche Validierung bleibt in den Konstruktoren der Domäne gebündelt.
    Der Mapper konvertiert vor allem Datentypen, Feldnamen und Enum-Werte.
    """

    def to_dict(self, student: Student) -> dict[str, Any]:
        """Serialisiert das Student-Objekt in JSON-kompatible Typen."""
        return {
            "name": student.name,
            "matrikelnummer": student.matrikelnummer,
            "studiengang": {
                "name": student.studiengang.name,
                "ziel_ects": student.studiengang.ziel_ects,
                "ziel_schnitt": student.studiengang.ziel_schnitt,
                "module": [
                    {
                        "name": modul.name,
                        "kürzel": modul.kürzel,
                        "ects": modul.ects,
                    }
                    for modul in student.studiengang.module
                ],
            },
            "belegungen": [
                {
                    "student_matrikelnummer": belegung.student_matrikelnummer,
                    "modul_kürzel": belegung.modul_kürzel,
                    "noten": list(belegung.noten),
                    "status": belegung.status.name,
                }
                for belegung in student.belegungen
            ],
        }

    def from_dict(self, data: dict[str, Any]) -> Student:
        """Deserialisiert JSON-Daten und nutzt dabei die Domänenvalidierung."""
        try:
            name = str(data["name"])
            matrikelnummer = int(data["matrikelnummer"])

            studiengang_data = data["studiengang"]
            studiengang_name = str(studiengang_data["name"])
            ziel_ects = int(studiengang_data["ziel_ects"])
            ziel_schnitt = float(studiengang_data["ziel_schnitt"])

            module_roh = studiengang_data["module"]
            if not isinstance(module_roh, list):
                raise ValueError("'module' muss eine Liste sein.")

            module: list[Modul] = []
            for modul_data in module_roh:
                if not isinstance(modul_data, dict):
                    raise ValueError("Jedes Modul muss ein Objekt sein.")

                module.append(
                    Modul(
                        name=str(modul_data["name"]),
                        kürzel=str(modul_data["kürzel"]),
                        ects=int(modul_data["ects"]),
                    )
                )

            belegungen_roh = data["belegungen"]
            if not isinstance(belegungen_roh, list):
                raise ValueError("'belegungen' muss eine Liste sein.")

            belegungen: list[Belegung] = []
            for belegung_data in belegungen_roh:
                if not isinstance(belegung_data, dict):
                    raise ValueError("Jede Belegung muss ein Objekt sein.")

                noten_roh = belegung_data["noten"]
                if not isinstance(noten_roh, list):
                    raise ValueError(
                        "'noten' in Belegung muss eine Liste sein."
                    )

                status_roh = str(belegung_data["status"])
                try:
                    status = Belegungsstatus[status_roh]
                except KeyError as exc:
                    raise ValueError(
                        f"Unbekannter Belegungsstatus: {status_roh}"
                    ) from exc

                belegungen.append(
                    Belegung(
                        student_matrikelnummer=int(
                            belegung_data["student_matrikelnummer"]
                        ),
                        modul_kürzel=str(belegung_data["modul_kürzel"]),
                        noten=[float(note) for note in noten_roh],
                        status=status,
                    )
                )

            studiengang = Studiengang(
                module=module,
                name=studiengang_name,
                ziel_ects=ziel_ects,
                ziel_schnitt=ziel_schnitt,
            )
            return Student(
                name=name,
                matrikelnummer=matrikelnummer,
                studiengang=studiengang,
                belegungen=belegungen,
            )
        except KeyError as exc:
            raise ValueError(f"Pflichtfeld fehlt: {exc}") from exc
        except ValueError as exc:
            raise ValueError(f"Ungültiger Wert in JSON: {exc}") from exc


class JsonStudentRepo:
    """Konkretes Repository für die dateibasierte JSON-Persistenz."""

    def __init__(self, dateipfad: str, mapper: StudentJsonMapper) -> None:
        self.dateipfad = dateipfad
        self.mapper = mapper

    def laden(self) -> Student:
        """Lädt die JSON-Datei und rekonstruiert daraus die Objektstruktur."""
        path = Path(self.dateipfad)
        if not path.exists():
            raise ValueError(f"Datei nicht gefunden: {self.dateipfad}")

        try:
            with path.open("r", encoding="utf-8") as datei:
                data = json.load(datei)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Ungültiges JSON in {self.dateipfad}: {exc}"
            ) from exc
        except OSError as exc:
            raise ValueError(
                f"Datei konnte nicht gelesen werden: {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise ValueError("Root-JSON muss ein Objekt sein.")

        return self.mapper.from_dict(data)

    def speichern(self, student: Student) -> None:
        """Schreibt erst in eine temporäre Datei.

        Danach wird das Original in einem Schritt ersetzt.
        """
        path = Path(self.dateipfad)
        payload = self.mapper.to_dict(student)

        # Erst vollständig in eine temporäre Datei schreiben, damit bei
        # Fehlern keine teilweise überschriebene JSON-Datei zurückbleibt.
        temp_path = path.with_suffix(path.suffix + ".tmp")
        try:
            with temp_path.open("w", encoding="utf-8") as datei:
                json.dump(payload, datei, ensure_ascii=False, indent=2)
                datei.write("\n")
            # `os.replace` ersetzt das Ziel auf derselben Partition atomar.
            # Der neue Stand wird dadurch erst nach dem Schreiben sichtbar.
            os.replace(temp_path, path)
        except OSError as exc:
            raise ValueError(
                f"Datei konnte nicht gespeichert werden: {exc}"
            ) from exc
        finally:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass
