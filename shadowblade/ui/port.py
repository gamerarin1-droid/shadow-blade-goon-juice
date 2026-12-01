"""The frontend port: the only door between the game and a screen.

Game code never talks to a terminal or window directly. It calls:

    console.print(...)         show text or a Rich renderable
    console.clear()            clear the main view
    select(message, choices)   ask the player to pick one string
    text(message, default)     ask the player to type something
    show_status(renderable)    update the always-visible status area

A Frontend object decides what those mean:

    shadowblade.frontends.classic  scrolling terminal + arrow-key menus
    shadowblade.frontends.textual  full-screen app with mouse buttons
    (later) a Godot frontend       buttons and sprites

Swap the frontend with set_frontend(); nothing else changes.
"""


class Frontend:
    """Base frontend. Subclasses override what they support."""

    width = 80

    def print(self, *objects, style=None, end="\n", highlight=False, **kwargs):
        raise NotImplementedError

    def clear(self):
        pass

    def select(self, message, choices, default=None):
        raise NotImplementedError

    def text(self, message, default=""):
        raise NotImplementedError

    def show_status(self, renderable, inline=True):
        """Update the always-visible status area.

        Frontends without one print inline=True panels into the normal
        output and ignore inline=False (sidebar-only) updates.
        """
        if inline:
            self.print(renderable)

    def clear_status(self):
        pass

    def key_waiting(self):
        """True when the player asked to skip the current animation."""
        return False

    def consume_key(self):
        pass


class NullFrontend(Frontend):
    """Swallows output. Used until a real frontend is installed (and in tests)."""

    def print(self, *objects, style=None, end="\n", highlight=False, **kwargs):
        pass

    def select(self, message, choices, default=None):
        raise RuntimeError(
            "No frontend installed: call shadowblade.ui.port.set_frontend() first."
        )

    def text(self, message, default=""):
        return default


_frontend = NullFrontend()


def set_frontend(frontend):
    global _frontend
    _frontend = frontend
    return frontend


def get_frontend():
    return _frontend


class _NullFile:
    """Rich-console look-alike: animation code flushes this."""

    encoding = "utf-8"

    def flush(self):
        pass

    def write(self, _data):
        return 0


_NULL_FILE = _NullFile()


class _ConsoleProxy:
    """Drop-in replacement for a rich Console that forwards to the frontend."""

    @property
    def file(self):
        return getattr(_frontend, "file", None) or _NULL_FILE

    @property
    def width(self):
        return getattr(_frontend, "width", 80)

    def print(self, *objects, **kwargs):
        _frontend.print(*objects, **kwargs)

    def clear(self):
        _frontend.clear()


console = _ConsoleProxy()


def select(message, choices, default=None, **_ignored):
    """Ask the player to pick one of the choices (strings). None = cancelled."""
    return _frontend.select(message, [str(c) for c in choices], default=default)


def text(message, default="", **_ignored):
    """Ask the player to type a short answer. None = cancelled."""
    return _frontend.text(message, default=default)


def show_status(renderable, inline=True):
    """inline=True: classic terminal prints it too. False: sidebar only."""
    _frontend.show_status(renderable, inline=inline)


def clear_status():
    _frontend.clear_status()


def key_waiting():
    return _frontend.key_waiting()


def consume_key():
    _frontend.consume_key()
