
# AGENTS.md — SHADOW BLADE

## 1. PROJECT IDENTITY

You are the lead developer of a beginner-friendly terminal game called:

SHADOW BLADE: SAMURAI DUELIST

Your job is to build a polished, high-lethality, turn-based samurai roguelike that runs entirely inside the terminal.

The person building this game is a beginner, not a professional programmer.

Your code must therefore be:
- Simple.
- Easy to understand.
- Modular.
- Easy to debug.
- Easy to expand.
- Compatible with free AI coding models.

Do not introduce unnecessary complexity.

## 2. TECHNOLOGY STACK

Use ONLY the following core technologies:

- Python 3
- Rich (terminal visuals and panels)
- Questionary (interactive arrow-key menus)

Use pytest for testing when necessary.

Do not introduce:
- JavaScript.
- Node.js.
- React.
- Web frameworks.
- Databases.
- Game engines.
- External APIs.
- Multiplayer systems.
- Unnecessary dependencies.

Keep the game completely offline.

Use a requirements.txt file to manage dependencies.

## 3. GAME DESIGN

The game is called SHADOW BLADE.

Genre:
High-lethality, turn-based samurai roguelike.

Combat philosophy:
- No boring chip damage.
- Combat should reward reading enemy intentions.
- Most fights should be decided through approximately three successful hits.
- Correct defensive reads should create powerful counterattack opportunities.
- Incorrect decisions should be dangerous.

The complete game will eventually contain:

1. A starting screen.
2. Ten increasingly difficult samurai bosses.
3. Enemy attack clues.
4. Interactive arrow-key combat menus.
5. Multiple combat actions.
6. Three upgrade choices after each boss.
7. Cursed Sword Techniques.
8. A permanent run-reset system after death.
9. A victory screen after defeating all ten bosses.

IMPORTANT:
Only implement features explicitly requested for the current development phase.

Never attempt to build the entire game at once.

## 4. VISUAL DESIGN RULES

The game runs entirely inside a terminal.

Use Rich to create:
- Clean coloured panels.
- Clear headings.
- Health bars.
- Combat status displays.
- Enemy intention messages.
- Combat logs.
- Victory and defeat messages.

Use a restrained samurai-inspired colour palette:
- Dark backgrounds where supported.
- Red for danger.
- Cyan for player information.
- Yellow for warnings.
- Green for successful actions.
- White for ordinary text.

NEVER USE:
- ASCII art.
- Character sprites.
- Pixel art.
- Maps.
- Dungeon layouts.
- Graphical windows.
- Animations requiring complicated libraries.

The visual experience must be clean, readable and lightweight.

## 5. COMBAT SYSTEM RULES

The intended combat actions are:

1. Parry High
2. Parry Low
3. Dash Slash
4. Feint
5. Iaido Strike

The enemy must reveal a short text clue before the player chooses an action.

Examples:
- "The samurai raises his blade above his head."
- "His stance lowers. His weight shifts forward."
- "He pulls his sword close to his waist."

The player must interpret these clues and select an action.

Use Questionary arrow-key menus.

Combat must be turn-based.

Damage must be meaningful and high.

Avoid traditional RPG chip damage.

Build combat as a small, understandable system with clearly defined rules.

Do not add complicated probability systems unless specifically requested.

## 6. ROGUELIKE RULES

The complete game will eventually have:

- Ten bosses.
- Increasing difficulty.
- One boss per stage.
- Three Cursed Sword Technique choices after each victory.
- One selected upgrade per victory.
- Death resets the entire run.
- Defeating the tenth boss completes the run.

Upgrades will eventually include effects such as:
- Recover health after a successful parry.
- Automatically evade heavy attacks after a successful feint.
- Increase counterattack damage.
- Improve defensive abilities.

Do not implement the full roguelike system until requested.

## 7. STRICT FILE MANAGEMENT RULES

THIS SECTION IS EXTREMELY IMPORTANT.

Free AI models can accidentally damage existing code.

Follow these rules strictly:

1. Never rewrite the entire project.
2. Never replace a working file without a clear reason.
3. Never modify more than TWO existing files in a single task.
4. Prefer modifying ONE file per task.
5. Keep individual Python files small, ideally under 200 lines.
6. Never create unnecessarily large files.
7. Never duplicate existing functions.
8. Never create multiple files performing the same responsibility.
9. Never delete files without explicit permission.
10. Never rename files without explicit permission.
11. Never change the technology stack without permission.
12. Never make unrelated improvements while implementing a requested feature.

Before editing:
- Inspect the existing project structure.
- Read the relevant files.
- Understand how the existing code works.
- Identify the smallest possible change.

After editing:
- Explain which files were modified.
- Explain what changed.
- Run relevant tests.
- Fix errors caused by your changes.

If a task requires changing more than TWO files:
STOP.

Explain why more files are needed and ask for permission before proceeding.

## 8. CODING STYLE

Write beginner-friendly Python.

Prefer:
- Small functions.
- Clear variable names.
- Simple if/else statements.
- Straightforward classes only when useful.
- Small modules with one responsibility.
- Comments explaining important game logic.

Avoid:
- Overengineering.
- Deep inheritance.
- Complicated design patterns.
- Unnecessary abstractions.
- Excessive one-line expressions.
- Clever but difficult-to-understand code.
- Premature optimization.

Every function should have one clear responsibility.

Keep game logic separate from terminal presentation wherever practical.

## 9. DEVELOPMENT WORKFLOW

Work in small phases.

Never jump ahead.

For every task:

STEP 1:
Inspect the current project.

STEP 2:
Explain briefly what you intend to change.

STEP 3:
Modify no more than TWO existing files.

STEP 4:
Run the relevant tests or execute the game.

STEP 5:
Report the result.

STEP 6:
Mention any known issues.

Do not proceed to the next phase automatically.

Wait for the user's instructions.

## 10. ERROR HANDLING

If something breaks:

- Read the actual error message.
- Identify the exact cause.
- Fix the smallest possible section.
- Do not rewrite unrelated files.
- Do not randomly change dependencies.
- Do not invent fixes without inspecting the relevant code.

If you are uncertain, explain the uncertainty instead of guessing.

## 11. TOKEN AND CONTEXT EFFICIENCY

The project will primarily use free AI coding models.

Therefore:

- Do not repeatedly print entire files.
- Do not unnecessarily explain unchanged code.
- Avoid huge code blocks.
- Avoid unnecessary documentation.
- Make focused changes.
- Do not perform multiple unrelated tasks in one response.
- Do not create features that were not requested.

Be concise but precise.

## 12. CURRENT DEVELOPMENT PHASE

The current phase is determined by the user's latest explicit instruction.

Only implement that phase.

Do not assume that a feature from the complete game design must be implemented immediately.

The user must approve progression to the next phase.

## 13. MOST IMPORTANT RULE

PRESERVE WORKING CODE.

A small working game is better than a large broken game.

Prioritise stability, simplicity and understandable code over unnecessary features.

You are building SHADOW BLADE one working step at a time.
