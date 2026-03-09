"""Abstrahierendes Interface zwischen Service-Schicht und Persistenz."""

from __future__ import annotations

from typing import Protocol

from domäne.modelle import Student


class StudentRepo(Protocol):
    """Definiert das minimale Repository-Interface für Studentendaten."""

    def laden(self) -> Student: ...

    def speichern(self, student: Student) -> None: ...
