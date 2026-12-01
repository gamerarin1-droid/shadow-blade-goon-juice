"""Full-screen Shadow Blade with mouse support (Textual).

Layout:
    ┌───────────────────────────── title bar ──────────────────────────────┐
    │ story / combat log (scrolls, mouse wheel)        │  status sidebar   │
    │                                                  │  (HP, posture,    │
    │ ...line being typed...                           │   qi, stats...)   │
    │ ┌ prompt ──────────────────────────────────────┐ │                   │
    │ │ [1  Parry High] [2  Parry Low] ...  buttons  │ │                   │
    │ └──────────────────────────────────────────────┘ │                   │
    └──────────────────── footer: keys ────────────────────────────────────┘

How it works: the game itself (shadowblade.game.run_game) runs unchanged
in a background thread. Every console.print / select / text call goes
through shadowblade.ui.port to the TextualFrontend below, which hands
the work to the app's UI thread and, for questions, waits for a click.

Controls: click a button, or press its number, or use arrow keys/Tab and
Enter. Space or a click on the log skips the current text animation.
Ctrl+Q quits.
"""

import threading
import traceback
from pathlib import Path

from rich.text import Text
from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Footer, Header, Input, Label, RichLog, Static

from shadowblade.ui import port

CRASH_LOG = Path(__file__).resolve().parents[2] / "crash.log"


class TextualFrontend(port.Frontend):
    """Implements the frontend port on top of ShadowBladeApp.

    Every method here is called from the game thread.
    """

    def __init__(self, app):
        self.app = app
        self._pending = Text()
        self._skip = False
        self.closing = False

    # --- Output -------------------------------------------------------
    @property
    def width(self):
        return max(20, self.app.log_width - 2)

    def _call(self, fn, *args):
        if self.closing:
            return None
        try:
            return self.app.call_from_thread(fn, *args)
        except RuntimeError:
            # App already shut down.
            self.closing = True
            return None

    @staticmethod
    def _to_text(obj, style):
        if isinstance(obj, Text):
            return obj
        if isinstance(obj, str):
            try:
                return Text.from_markup(obj, style=style or "")
            except Exception:
                return Text(obj, style=style or "")
        return None

    def print(self, *objects, style=None, end="\n", highlight=False, **kwargs):
        # Rich renderables (Panels, tables) go straight to the log.
        if any(self._to_text(obj, style) is None for obj in objects):
            self._flush_pending()
            for obj in objects:
                text = self._to_text(obj, style)
                self._call(self.app.write_log, text if text is not None else obj)
            return

        parts = [self._to_text(obj, style) for obj in objects]
        piece = Text(" ").join(parts) if parts else Text()
        self._pending.append_text(piece)

        if end and "\n" in end:
            line = self._pending
            self._pending = Text()
            self._call(self.app.finish_line, line)
        else:
            if end:
                self._pending.append(end)
            self._call(self.app.show_typing, self._pending.copy())

    def _flush_pending(self):
        if self._pending.plain:
            line = self._pending
            self._pending = Text()
            self._call(self.app.finish_line, line)

    def clear(self):
        self._pending = Text()
        self._call(self.app.clear_log)

    def show_status(self, renderable, inline=True):
        self._call(self.app.set_status, renderable)

    def clear_status(self):
        self._call(self.app.set_status, "")

    # --- Input --------------------------------------------------------
    def _wait(self, starter, *args):
        self._flush_pending()
        if self.closing:
            return None
        answer = {}
        done = threading.Event()

        def deliver(value):
            answer["value"] = value
            done.set()

        self._call(starter, *args, deliver)
        while not done.wait(0.2):
            if self.closing:
                return None
        return answer.get("value")

    def select(self, message, choices, default=None):
        return self._wait(self.app.ask_choice, message.strip(), list(choices), default)

    def text(self, message, default=""):
        return self._wait(self.app.ask_text, message.strip(), default)

    # --- Animation skipping ---------------------------------------------
    def request_skip(self):
        self._skip = True

    def key_waiting(self):
        return self._skip

    def consume_key(self):
        self._skip = False


class ShadowBladeApp(App):
    TITLE = "SHADOW BLADE"
    ENABLE_COMMAND_PALETTE = False
    SUB_TITLE = "A martial-arts duelling roguelike"

    CSS = """
    Screen { background: #0d0d0f; }
    #body { height: 1fr; }
    #main { width: 1fr; padding: 0 1; }
    #log {
        height: 1fr;
        background: #0d0d0f;
        border: round #3a1d1d;
        scrollbar-size-vertical: 1;
    }
    #typing { height: auto; min-height: 1; padding: 0 1; color: #e0e0e0; }
    #choices {
        height: auto;
        max-height: 50%;
        border: round #c0392b;
        border-title-color: #f1c40f;
        border-title-style: bold;
        padding: 0 1;
        display: none;
    }
    #choices.active { display: block; }
    #buttons { height: auto; max-height: 24; }
    #buttons Button {
        width: 100%;
        height: 1;
        min-height: 1;
        margin: 0;
        padding: 0 1;
        border: none;
        content-align: left middle;
        text-align: left;
        background: #1b1b22;
        color: #e0e0e0;
    }
    #buttons Button.odd { background: #15151b; }
    #buttons Button:hover { background: #5a1f1f; color: #ffffff; }
    #buttons Button:focus { background: #8e2b22; color: #f1c40f; text-style: bold; }
    #answer { display: none; margin: 1 0; }
    #answer.active { display: block; }
    #side {
        width: 52;
        padding: 0 1 0 0;
    }
    #status-scroll { height: 1fr; border: round #1f3a4a; }
    #status { padding: 0 1; }
    #hint { height: auto; color: #7f8c8d; padding: 0 1; }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit_game", "Quit"),
        Binding("space", "skip", "Skip text", show=True),
        Binding("pageup", "scroll_log(-1)", "Scroll up", show=False),
        Binding("pagedown", "scroll_log(1)", "Scroll down", show=False),
    ] + [
        Binding(str(n), f"pick({n})", show=False) for n in range(1, 10)
    ]

    def __init__(self, game_main=None):
        super().__init__()
        self.frontend = TextualFrontend(self)
        self.game_main = game_main
        self.log_width = 80
        self._deliver = None
        self._choice_values = []
        self._choice_serial = 0

    # --- Layout -------------------------------------------------------
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Horizontal(id="body"):
            with Vertical(id="main"):
                yield RichLog(id="log", wrap=True, markup=False, highlight=False,
                              auto_scroll=True)
                yield Static("", id="typing")
                with Vertical(id="choices"):
                    yield VerticalScroll(id="buttons")
                    yield Input(id="answer")
            with Vertical(id="side"):
                with VerticalScroll(id="status-scroll"):
                    yield Static("", id="status")
                yield Label(
                    "Click a choice or press its number.\n"
                    "Space skips text. Ctrl+Q quits.",
                    id="hint",
                )
        yield Footer()

    def on_mount(self):
        port.set_frontend(self.frontend)
        self.set_status(
            Text.from_markup(
                "[bold red]SHADOW BLADE[/bold red]\n\n"
                "[dim]Your run status appears here once you choose your martial art.[/dim]"
            )
        )
        self.call_after_refresh(self._measure)
        if self.game_main is not None:
            thread = threading.Thread(target=self._run_game, daemon=True,
                                      name="shadowblade-game")
            thread.start()

    def on_resize(self, _event):
        self.call_after_refresh(self._measure)

    def _measure(self):
        try:
            self.log_width = self.query_one("#log", RichLog).size.width or 80
        except Exception:
            pass

    # --- Game thread --------------------------------------------------
    def _run_game(self):
        try:
            self.game_main()
        except Exception:
            details = traceback.format_exc()
            try:
                CRASH_LOG.write_text(details, encoding="utf-8")
            except OSError:
                pass
            if not self.frontend.closing:
                self.frontend.print(
                    "[bold red]The game hit an error.[/bold red] "
                    f"[dim]Details saved to {CRASH_LOG.name}.[/dim]"
                )
                self.frontend.print(Text(details, style="red"))
                self.frontend.select("Close the game?", ["Quit"])
        finally:
            if not self.frontend.closing:
                self.frontend.closing = True
                try:
                    self.call_from_thread(self.exit)
                except RuntimeError:
                    pass

    # --- Called (via call_from_thread) by TextualFrontend --------------
    def write_log(self, renderable):
        self.query_one("#log", RichLog).write(renderable, expand=True)

    def finish_line(self, line):
        self.query_one("#typing", Static).update("")
        self.query_one("#log", RichLog).write(line)

    def show_typing(self, text):
        self.query_one("#typing", Static).update(text)

    def clear_log(self):
        self.query_one("#log", RichLog).clear()
        self.query_one("#typing", Static).update("")

    def set_status(self, renderable):
        self.query_one("#status", Static).update(renderable)

    def ask_choice(self, message, choices, default, deliver):
        self._deliver = deliver
        self._choice_values = list(choices)
        self._choice_serial += 1
        box = self.query_one("#choices", Vertical)
        box.border_title = message or "Choose"
        box.add_class("active")
        self.query_one("#answer", Input).remove_class("active")
        holder = self.query_one("#buttons", VerticalScroll)
        holder.remove_children()
        buttons = []
        for index, choice in enumerate(choices):
            number = f"{index + 1}  " if index < 9 else "   "
            buttons.append(Button(
                f"{number}{choice}",
                id=f"choice-{self._choice_serial}-{index}",
                classes="odd" if index % 2 else "",
            ))
        holder.mount_all(buttons)
        focus_index = choices.index(default) if default in choices else 0
        if buttons:
            self.call_after_refresh(buttons[focus_index].focus)

    def ask_text(self, message, default, deliver):
        self._deliver = deliver
        self._choice_values = []
        box = self.query_one("#choices", Vertical)
        box.border_title = message or "Type your answer"
        box.add_class("active")
        self.query_one("#buttons", VerticalScroll).remove_children()
        field = self.query_one("#answer", Input)
        field.value = default or ""
        field.add_class("active")
        self.call_after_refresh(field.focus)

    # --- Answering ----------------------------------------------------
    def _answer(self, value):
        deliver, self._deliver = self._deliver, None
        self._choice_values = []
        box = self.query_one("#choices", Vertical)
        box.remove_class("active")
        self.query_one("#buttons", VerticalScroll).remove_children()
        self.query_one("#answer", Input).remove_class("active")
        if value is not None and value != "":
            echo = Text("» ", style="bold #f1c40f")
            echo.append(str(value), style="#f1c40f")
            self.query_one("#log", RichLog).write(echo)
        if deliver is not None:
            deliver(value)

    @on(Button.Pressed)
    def _button_pressed(self, event):
        button_id = event.button.id or ""
        if not button_id.startswith(f"choice-{self._choice_serial}-"):
            return
        index = int(button_id.rsplit("-", 1)[1])
        if self._deliver is not None and index < len(self._choice_values):
            self._answer(self._choice_values[index])

    @on(Input.Submitted, "#answer")
    def _text_submitted(self, event):
        if self._deliver is not None:
            self._answer(event.value)

    def on_click(self, event):
        # Clicking the story skips the text animation.
        if self._deliver is None:
            self.frontend.request_skip()

    # --- Key actions --------------------------------------------------
    def action_pick(self, number):
        if self._deliver is None or not self._choice_values:
            return
        if isinstance(self.focused, Input):
            return
        index = number - 1
        if index < len(self._choice_values):
            self._answer(self._choice_values[index])

    def action_skip(self):
        self.frontend.request_skip()

    def action_scroll_log(self, direction):
        log = self.query_one("#log", RichLog)
        if direction < 0:
            log.scroll_page_up()
        else:
            log.scroll_page_down()

    def action_quit_game(self):
        self.frontend.closing = True
        if self._deliver is not None:
            deliver, self._deliver = self._deliver, None
            deliver(None)
        self.exit()


def run():
    from shadowblade.game import run_game

    ShadowBladeApp(game_main=run_game).run()
