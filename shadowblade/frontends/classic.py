"""Classic frontend: scrolling terminal output and arrow-key menus.

This is how Shadow Blade has always looked. Start it with:
    py main.py --classic
"""

import sys

import questionary
from rich.console import Console

from shadowblade.ui import port

MENU_STYLE = questionary.Style([
    ("qmark", "fg:#c0392b bold"),
    ("question", "bold"),
    ("pointer", "fg:#e74c3c bold"),
    ("highlighted", "fg:#f1c40f bold"),
    ("selected", "fg:#2ecc71"),
    ("answer", "fg:#f1c40f"),
    ("instruction", "fg:#7f8c8d"),
])


class ClassicFrontend(port.Frontend):
    def __init__(self, console=None):
        self.console = console or Console()

    @property
    def width(self):
        return self.console.width

    @property
    def file(self):
        return self.console.file

    def print(self, *objects, **kwargs):
        self.console.print(*objects, **kwargs)

    def clear(self):
        self.console.clear()

    def select(self, message, choices, default=None):
        return questionary.select(
            message,
            choices=choices,
            default=default if default in choices else None,
            pointer=">",
            style=MENU_STYLE,
        ).ask()

    def text(self, message, default=""):
        return questionary.text(message, default=default).ask()

    def key_waiting(self):
        try:
            import msvcrt
            return msvcrt.kbhit()
        except ImportError:
            import select
            try:
                return bool(select.select([sys.stdin], [], [], 0)[0])
            except (OSError, ValueError):
                return False

    def consume_key(self):
        try:
            import msvcrt
            msvcrt.getwch()
        except ImportError:
            try:
                sys.stdin.read(1)
            except (OSError, ValueError):
                pass


def run():
    from shadowblade.game import run_game

    frontend = port.set_frontend(ClassicFrontend())
    try:
        run_game()
    except KeyboardInterrupt:
        frontend.print("\n[dim]The duel is abandoned.[/dim]")
