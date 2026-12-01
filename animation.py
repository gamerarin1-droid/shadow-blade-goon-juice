"""Reusable terminal animation helpers for Shadow Blade.

Presentation only: nothing here changes combat, health or progression.
The animator supports typewriter text, timed beats, animated separators,
combat beats, skippable introductions and reduced-motion mode.

All delays are short by design. With animations disabled, reduced motion
or the "instant" speed every helper prints immediately and never sleeps.
"""

import re
import sys
import time

import questionary

from settings import DEFAULT_SETTINGS, VALID_SPEEDS


def _ensure_utf8_stdout():
    """Keep Unicode panels safe on Windows terminals and piped output."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError, ValueError):
            pass


_ensure_utf8_stdout()

ASCII_FALLBACK = {
    "═": "=",
    "━": "-",
    "─": "-",
    "🟢": "(o)",
    "🔴": "(x)",
    "→": "->",
    "…": "...",
    "ō": "o",
    "Ō": "O",
    "ū": "u",
    "Ū": "U",
    "ā": "a",
    "ē": "e",
    "ī": "i",
}


def terminal_safe(text, console=None):
    """Replace characters the output stream cannot encode."""
    encoding = "utf-8"
    stream = getattr(console, "file", None) if console is not None else None
    encoding = getattr(stream, "encoding", None) or getattr(
        sys.stdout, "encoding", None
    ) or "utf-8"
    safe = []
    for char in text:
        try:
            char.encode(encoding)
            safe.append(char)
        except (UnicodeEncodeError, LookupError):
            safe.append(ASCII_FALLBACK.get(char, "?"))
    return "".join(safe)

# (seconds per word, seconds per beat, seconds per separator chunk)
SPEED_PRESETS = {
    "cinematic": (0.055, 0.55, 0.020),
    "normal": (0.020, 0.25, 0.008),
    "fast": (0.006, 0.08, 0.002),
    "instant": (0.0, 0.0, 0.0),
}

MENU_STYLE = questionary.Style([
    ("qmark", "fg:#c0392b bold"),
    ("question", "bold"),
    ("pointer", "fg:#e74c3c bold"),
    ("highlighted", "fg:#f1c40f bold"),
    ("selected", "fg:#2ecc71"),
    ("answer", "fg:#f1c40f"),
    ("instruction", "fg:#7f8c8d"),
])


def _default_key_reader():
    """Return True when a key is waiting, without blocking."""
    try:
        import msvcrt
        return msvcrt.kbhit()
    except ImportError:
        import select
        try:
            return bool(select.select([sys.stdin], [], [], 0)[0])
        except (OSError, ValueError):
            return False


def _default_key_consumer():
    try:
        import msvcrt
        msvcrt.getwch()
    except ImportError:
        try:
            sys.stdin.read(1)
        except (OSError, ValueError):
            pass


class Animator:
    """One reusable presentation controller."""

    def __init__(self, settings=None, sleep_fn=time.sleep,
                 key_reader=None, key_consumer=None):
        self._sleep = sleep_fn
        self._key_reader = key_reader or _default_key_reader
        self._key_consumer = key_consumer or _default_key_consumer
        self.enabled = True
        self.reduced_motion = False
        self.speed = "normal"
        self.configure(settings or DEFAULT_SETTINGS)

    def configure(self, settings):
        """Apply a presentation settings dictionary."""
        speed = settings.get("animation_speed", "normal")
        if speed not in VALID_SPEEDS:
            speed = "normal"
        self.speed = speed
        self.enabled = bool(settings.get("animations_enabled", True))
        self.reduced_motion = bool(settings.get("reduced_motion", False))

    def current_settings(self):
        return {
            "animation_speed": self.speed,
            "animations_enabled": self.enabled,
            "reduced_motion": self.reduced_motion,
        }

    # --- Timing -------------------------------------------------------
    def delays(self):
        """Word, beat and separator delays for the current mode."""
        if not self.enabled or self.reduced_motion or self.speed == "instant":
            return (0.0, 0.0, 0.0)
        return SPEED_PRESETS.get(self.speed, SPEED_PRESETS["normal"])

    def is_animating(self):
        return self.delays()[0] > 0

    def beat(self, seconds=0.25, gate=None):
        if gate and gate.get("skip"):
            return
        _, beat_delay, _ = self.delays()
        if beat_delay <= 0:
            return
        self._sleep(min(seconds, beat_delay * (seconds / 0.25 if seconds else 1)))

    def loading(self, console, label="Steel is drawn", dots=3):
        """A very short loading reveal for starting combat."""
        _, _, chunk_delay = self.delays()
        console.print(label, style="dim", end="", highlight=False)
        try:
            console.file.flush()
        except Exception:
            pass
        for _ in range(dots):
            if chunk_delay <= 0:
                console.print(".", style="dim", end="", highlight=False)
            else:
                console.print(".", style="dim", end="", highlight=False)
                try:
                    console.file.flush()
                except Exception:
                    pass
                self._sleep(chunk_delay * 4)
        console.print()

    def pause(self, seconds):
        """A fixed pause that respects instant/reduced-motion mode."""
        if self.delays()[1] <= 0:
            return
        self._sleep(seconds)

    def key_waiting(self):
        if not self.is_animating():
            return False
        try:
            return bool(self._key_reader())
        except Exception:
            return False

    def _consume_key(self):
        try:
            self._key_consumer()
        except Exception:
            pass

    def intro_gate(self):
        """State shared by every line of one skippable introduction."""
        return {"skip": False}

    # --- Text ---------------------------------------------------------
    def type_line(self, console, text, style=None, gate=None, slow=False,
                  end="\n", rate=1.0):
        """Reveal text word by word. Any key skips the rest instantly."""
        if not text:
            if end:
                console.print()
            return
        text = terminal_safe(text, console)
        word_delay, _, _ = self.delays()
        if slow:
            word_delay *= 1.7
        word_delay *= rate

        if not self.is_animating() or (gate and gate.get("skip")):
            console.print(text, style=style, highlight=False, end=end)
            return

        words = re.findall(r"\S+\s*", text)
        skipped = False
        for index, word in enumerate(words):
            console.print(word, style=style, highlight=False, end="")
            try:
                console.file.flush()
            except Exception:
                pass
            if word_delay:
                self._sleep(word_delay)
            if index % 2 == 0 and self.key_waiting():
                self._consume_key()
                skipped = True
                if gate is not None:
                    gate["skip"] = True
                rest = "".join(words[index + 1:])
                if rest:
                    console.print(rest, style=style, highlight=False, end="")
                break
        console.print(end=end)
        return skipped

    def type_lines(self, console, lines, style=None, gate=None, slow=False):
        for text in lines:
            if isinstance(text, tuple):
                line_text, line_style = text
            else:
                line_text, line_style = text, style
            self.type_line(console, line_text, line_style, gate=gate, slow=slow)
            self.beat(gate=gate)

    # --- Structure ----------------------------------------------------
    def separator(self, console, char="━", style="red", width=None, gate=None):
        """Draw a horizontal line progressively."""
        char = terminal_safe(char, console)
        available = getattr(console, "width", 60) or 60
        line_width = min(width or available, available)
        line_width = max(8, line_width)
        _, _, chunk_delay = self.delays()

        if chunk_delay <= 0 or (gate and gate.get("skip")):
            console.print(char * line_width, style=style, highlight=False)
            return

        chunk = char * 2
        for _ in range(line_width // 2):
            console.print(chunk, style=style, highlight=False, end="")
            try:
                console.file.flush()
            except Exception:
                pass
            self._sleep(chunk_delay)
        if line_width % 2:
            console.print(char, style=style, highlight=False, end="")
        console.print()

    def section(self, console, title, subtitle=None, style="red", gate=None):
        """A titled cinematic section: separator, title, subtitle, separator."""
        self.separator(console, "━", style, gate=gate)
        self.type_line(console, title.upper(), f"bold {style}", gate=gate)
        if subtitle:
            self.type_line(console, subtitle, "dim", gate=gate)
        self.separator(console, "━", style, gate=gate)

    def screen_clear(self, console):
        console.clear()

    # --- Combat feedback ----------------------------------------------
    def combat_beat(self, console, action, result, gate=None, intent=None):
        """A short, readable flourish after one exchange.

        It never changes the result dictionary; it only prints.
        """
        if result.get("parry_success"):
            label, style, mark = "PARRY", "bold green", "── PARRY ──"
        elif result.get("feint_failed") or result.get("baited"):
            label, style, mark = "READ", "bold red", "── READ ──"
        elif intent == "heavy" and result.get("player_damage", 0) > 0:
            label, style, mark = "HEAVY", "bold red", "── HEAVY CHARGE ──"
        elif action == "Dash Slash" and result.get("enemy_damage", 0) > 0:
            label, style, mark = "DASH", "bold cyan", "──» DASH »──"
        elif result.get("technique_used"):
            technique = result["technique_used"].replace("_", " ").upper()
            label, style, mark = technique, "bold magenta", f"── {technique} ──"
        elif result.get("counter_success"):
            label, style, mark = "COUNTER", "bold green", "── COUNTER ──"
        elif action == "Iaido Strike":
            label, style, mark = "IAIDO", "bold yellow", "── IAIDO ──"
        elif result.get("player_damage", 0) > 0:
            label, style, mark = "HIT", "bold red", "── HIT ──"
        elif result.get("opening_granted"):
            label, style, mark = "OPENING", "bold yellow", "── OPENING ──"
        else:
            return

        if self.is_animating():
            self.beat(0.08, gate=gate)
        console.print(f"  {mark}", style=style, highlight=False)
        if self.is_animating():
            self.beat(0.12, gate=gate)

    def victory_flourish(self, console, enemy_name, gate=None):
        self.separator(console, "═", "bold green", gate=gate)
        self.type_line(
            console, f"{enemy_name} falls.", "bold green", gate=gate, slow=True
        )
        self.type_line(
            console, "You clean your blade and look to the road ahead.",
            "dim", gate=gate,
        )
        self.separator(console, "═", "bold green", gate=gate)

    def defeat_flourish(self, console, gate=None):
        self.separator(console, "═", "bold red", gate=gate)
        self.type_line(
            console, "Your blade falls to the dust.", "bold red",
            gate=gate, slow=True,
        )
        self.separator(console, "═", "bold red", gate=gate)


# One global controller; main.py may reconfigure it from saved settings.
animator = Animator()


def menu_style():
    """Shared arrow-key menu style."""
    return MENU_STYLE
