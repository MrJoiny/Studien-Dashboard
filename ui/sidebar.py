"""Seitenleiste für die Navigation zwischen Dashboard und Modulansicht."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Label, ListItem, ListView, Static


class Sidebar(Vertical):
    """Stellt die Navigation bereit und meldet Wechsel per Callback."""

    def __init__(
        self, on_screen_change: Callable[[str], None], **kwargs: Any
    ) -> None:
        super().__init__(**kwargs)
        self.on_screen_change = on_screen_change

    def compose(self) -> ComposeResult:
        yield Static("Studien Dashboard", id="brand")
        with ListView(id="nav"):
            yield ListItem(Label("Dashboard"))
            yield ListItem(Label("Module"))

    def on_mount(self) -> None:
        self.query_one("#nav", ListView).index = 0

    def wechsel_screen(self, index: int) -> None:
        nav = self.query_one("#nav", ListView)
        nav.index = index
        ziel = "dashboard-view" if index == 0 else "modules-view"
        self.on_screen_change(ziel)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if event.list_view.id != "nav":
            return
        index = event.list_view.index
        if index is None:
            return
        self.wechsel_screen(index)
