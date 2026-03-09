"""Service-Schicht für die Kennzahlen des Dashboard-Bildschirms."""

from __future__ import annotations

from dataclasses import dataclass

from domäne.modelle import Student

from service.student_repo import StudentRepo


@dataclass(frozen=True)
class DashboardDaten:
    """Enthält alle für die Dashboard-Ansicht vorbereiteten KPI-Werte."""

    student_name: str
    aktueller_schnitt: float
    ziel_schnitt: float
    delta_zum_ziel: float
    erforderlicher_schnitt_nächste_5: float
    erreichte_ects: int
    ziel_ects: int
    ects_fortschritt_prozent: float
    rest_ects: int


class DashboardService:
    """Lädt den Studenten und berechnet die Dashboard-Kennzahlen."""

    def __init__(self, repo: StudentRepo) -> None:
        self.repo = repo

    def lade_dashboard_daten(self) -> DashboardDaten:
        student = self.repo.laden()
        return self._berechne_dashboard_daten(student)

    def _berechne_dashboard_daten(self, student: Student) -> DashboardDaten:
        """Verdichtet die Domänendaten zu den benötigten Kennzahlen."""
        studiengang = student.studiengang
        aktueller = studiengang.aktueller_schnitt(student.belegungen)
        ziel = studiengang.ziel_schnitt
        erreichte_ects = studiengang.ects_erreicht(student.belegungen)
        ziel_ects = studiengang.ziel_ects

        return DashboardDaten(
            student_name=student.name,
            aktueller_schnitt=aktueller,
            ziel_schnitt=ziel,
            delta_zum_ziel=aktueller - ziel,
            erforderlicher_schnitt_nächste_5=studiengang.erforderlicher_schnitt(
                student.belegungen,
                5,
            ),
            erreichte_ects=erreichte_ects,
            ziel_ects=ziel_ects,
            ects_fortschritt_prozent=(erreichte_ects / ziel_ects) * 100,
            rest_ects=max(0, ziel_ects - erreichte_ects),
        )
