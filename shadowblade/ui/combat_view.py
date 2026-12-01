"""Duel panels and prompts (Rich renderables sent through the frontend port).

Everything a player sees during a duel is built here. The rules it shows
come from shadowblade.core.combat; the duel loop (shadowblade.core.duel)
talks to the DuelView class at the bottom of this file.
"""

from rich.panel import Panel

from shadowblade.core import combat
from shadowblade.core import tactics as tx
from shadowblade.core.combat import (
    ACTIONS, ATTACK_LABELS, ENEMY_MAX_HEALTH, ENEMY_NAME, PLAYER_NAME, STANCES,
    apply_consumable, techniques_needing_charge, usable_consumables,
)
from shadowblade.core.content import ITEMS, TECHNIQUES
from shadowblade.ui import port
from shadowblade.ui.animation import animator
from shadowblade.ui.port import console


def health_bar(current, maximum, color, width=18):
    """Return a coloured Rich health bar string."""
    filled = round(width * current / maximum)
    full = "█" * filled
    empty = "░" * (width - filled)
    return f"[{color}]{full}[/{color}][grey37]{empty}[/grey37]"


def format_history(history):
    """Show the last three enemy attacks. Never shows future turns."""
    if not history:
        return "No exchanges yet."
    recent = history[-3:]
    return "   ".join(
        f"Turn {turn}: {ATTACK_LABELS[attack]}" for turn, attack in recent
    )


def ask_consumable(items, health, max_health, techniques):
    """Prompt for one consumable. Returns a result dict, or None if cancelled."""
    usable = usable_consumables(items, health, max_health, techniques)
    if not usable:
        return None

    labels = [
        f"{ITEMS[key]['name']} x{items[key]} — {ITEMS[key]['description']}"
        for key in usable
    ]
    choice = port.select(
        "Use which consumable?",
        choices=labels + ["Back"],
    )
    if choice is None or choice == "Back":
        return None

    key = usable[labels.index(choice)]
    technique_key = None
    if key == "spirit_elixir":
        needs_charge = techniques_needing_charge(techniques)
        if len(needs_charge) > 1:
            technique_labels = [TECHNIQUES[tech]["name"] for tech in needs_charge]
            pick = port.select(
                "Restore which technique?",
                choices=technique_labels + ["Back"],
            )
            if pick is None or pick == "Back":
                return None
            technique_key = needs_charge[technique_labels.index(pick)]

    return apply_consumable(
        key, items, health, max_health, techniques, technique_key
    )


def show_enemy_turn(turn, enemy, enemy_health, enemy_turn, history,
                    feint_streak=0, enemy_advantage=False, extra=""):
    """Display enemy health, its clue, anticipation, and past behaviour."""
    feint_note = ""
    if feint_streak == 1:
        feint_note = "\n[dim]His eyes linger on your shoulders.[/dim]"
    elif feint_streak >= 2:
        feint_note = "\n[yellow]He is waiting for the feint.[/yellow]"

    # A parried enemy Feint gives him the tempo for one committed cut.
    advantage_note = ""
    if enemy_advantage:
        advantage_note = (
            "\n[red]He still holds the tempo from your parried feint.[/red]"
        )

    max_health = enemy.get("hp", ENEMY_MAX_HEALTH)
    console.print()
    console.print(Panel(
        f"[bold red]{enemy.get('name', ENEMY_NAME)}[/bold red]\n"
        f"{health_bar(enemy_health, max_health, 'red')}  "
        f"{enemy_health}/{max_health}\n\n"
        f"[italic yellow]{enemy_turn['clue']}[/italic yellow]{feint_note}"
        f"{advantage_note}\n\n"
        + (f"{extra}\n\n" if extra else "")
        + f"[dim]Recent: {format_history(history)}[/dim]",
        title=f"Turn {turn} — {enemy.get('name', ENEMY_NAME)}",
        border_style="red",
        padding=(1, 2),
    ))


def show_player_status(player_health, max_health, stance, opening, techniques=None,
                       sharpened_edge=0, consumable_status="", extra=""):
    """Display the player's health, stance, techniques and consumable state."""
    stance_label = STANCES[stance]["label"]
    opening_text = ""
    if opening:
        opening_text = "\n[yellow]Opening: your next Iaido is safe and empowered.[/yellow]"

    sharpened_text = ""
    if sharpened_edge > 0:
        sharpened_text = (
            f"\n[cyan]Sharpened Edge: {sharpened_edge} bank(s) — "
            "next successful attack +2 each.[/cyan]"
        )

    technique_text = ""
    if techniques:
        parts = []
        for key, charges in techniques.items():
            maximum = TECHNIQUES[key]["max_charges"]
            parts.append(f"{TECHNIQUES[key]['name']} {charges}/{maximum}")
        if parts:
            technique_text = "\n[dim]Techniques: " + "   ".join(parts) + "[/dim]"

    consumable_text = ""
    if consumable_status:
        consumable_text = f"\n[dim]{consumable_status}[/dim]"

    port.show_status(Panel(
        f"[bold cyan]{PLAYER_NAME}[/bold cyan] — [bold white]{stance_label}[/bold white]\n"
        f"{health_bar(player_health, max_health, 'cyan')}  "
        f"{player_health}/{max_health}{opening_text}{technique_text}"
        f"{sharpened_text}{consumable_text}"
        + (f"\n{extra}" if extra else ""),
        border_style="cyan",
        padding=(1, 2),
    ))


def ask_player_action(actions=None):
    """Show the arrow-key combat menu and return the chosen action."""
    return port.select(
        "Choose your action:",
        choices=actions or ACTIONS,
    )


def show_phase_transition(enemy, phase, opening=False):
    """Announce a boss phase change without revealing future attacks."""
    title = "THE DUEL OPENS" if opening else "PHASE SHIFT"
    lines = [
        f"[bold white]{phase.get('name', 'New phase')}[/bold white]",
        f"[dim]{enemy.get('name', ENEMY_NAME)} changes his stance.[/dim]",
    ]
    special = phase.get("special")
    if special:
        lines.append(
            f"[red]{special['name']}[/red] — a telegraphed special joins his lines."
        )
    console.print()
    animator.beat(0.18)
    animator.separator(console, "━", "red")
    console.print(Panel(
        "\n".join(lines),
        title=f"[bold red]{title}[/bold red]",
        border_style="red",
        padding=(1, 2),
    ))
    animator.beat(0.2)


class DuelView:
    """The on-screen duel adapter used by shadowblade.core.duel.Duel."""

    def choose(self, prompt, choices):
        return port.select(prompt, choices)

    def choose_clash(self):
        labels = [f"{c} — {tx.CLASH_HELP[c]}" for c in tx.CLASH_CHOICES]
        pick = self.choose("CLASH! Blades bound — how do you break it?", labels)
        if pick is None:
            return "Push"
        return pick.split(" — ")[0]

    def ask_consumable(self, items, health, max_health, techniques):
        return ask_consumable(items, health, max_health, techniques)

    def note(self, text, color="white"):
        console.print(f"[{color}]{text}[/{color}]")

    def phase(self, enemy, phase, opening):
        show_phase_transition(enemy, phase, opening=opening)

    def enemy_panel(self, turn, enemy, enemy_health, seen, history,
                    feint_streak, enemy_advantage, extra):
        show_enemy_turn(
            turn, enemy, enemy_health, seen, history,
            feint_streak, enemy_advantage, extra=extra,
        )

    def offence_panel(self, turn, enemy, enemy_health, lines):
        max_health = enemy.get("hp", combat.ENEMY_MAX_HEALTH)
        console.print()
        console.print(Panel(
            f"[bold red]{enemy.get('name', combat.ENEMY_NAME)}[/bold red]\n"
            f"{health_bar(enemy_health, max_health, 'red')}  "
            f"{enemy_health}/{max_health}\n\n"
            "[bold green]YOU HOLD THE INITIATIVE.[/bold green] "
            "[white]Choose your attack — he must read you.[/white]\n"
            + "\n".join(lines),
            title=f"Turn {turn} — your tempo",
            border_style="green",
            padding=(1, 2),
        ))

    def string_panel(self, beat, total, seen):
        insight = f"\n[cyan]{seen['insight']}[/cyan]" if seen.get("insight") else ""
        console.print(Panel(
            f"[italic yellow]{seen['clue']}[/italic yellow]{insight}",
            title=f"[bold red]STRING — strike {beat} of {total}[/bold red]",
            border_style="red",
        ))

    def player_panel(self, health, max_health, stance, opening, techniques,
                     sharpened_edge, consumable_status, extra):
        show_player_status(
            health, max_health, stance, opening, techniques,
            sharpened_edge, consumable_status, extra=extra,
        )

    def exchange(self, turn, action, result, intent):
        animator.combat_beat(console, action, result, intent=intent)
        console.print(f"[bold white]Turn {turn} — {action}[/bold white]")
        for text, color in result["messages"]:
            console.print("  ", end="")
            animator.type_line(console, text, color, rate=0.6)
