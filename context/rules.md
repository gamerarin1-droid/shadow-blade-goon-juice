# SHADOW BLADE — Game Development Standards & Rules

## 1. Project Vision
- **Title**: *SHADOW BLADE* (evolving from a turn-based samurai roguelike into an ASCII FMMORPG).
- **Core Pillar**: High-lethality, read-based samurai combat where positioning, timing, and enemy tells matter more than chip damage.
- **Code Philosophy**: Clean, modular, readable Python 3. Keep game logic decoupled from presentation and networking.

## 2. Technology Stack
- **Language**: Python 3
- **Terminal UI**: `rich` (and `questionary` for menus; `curses` / `blessed` if needed for real-time ASCII rendering)
- **Testing**: `pytest`
- **Persistence**: JSON for local saves/config; SQLite (or similar lightweight DB) when persistent multiplayer/RPG state is introduced.
- **Networking**: Python standard library (`asyncio` / sockets) or lightweight WebSockets when multiplayer is implemented.

## 3. Architecture & Separation of Concerns
- **Data-Driven Content**: Static game data (stages, enemies, items, maps, quests) lives in dedicated data modules or JSON/YAML, free of UI or combat logic.
- **Headless Core**: Combat rules, world state, and player progression must run without terminal I/O so they can be tested directly and eventually hosted on a server.
- **Presentation Layer**: Terminal rendering, ASCII maps, panels, and input handling stay isolated from core game rules.
- **Protected Files**: Do not modify `progress.py` or `progress.json` save compatibility without explicit instruction. Leave `context/AGENTS.md` blank.

## 4. Coding Standards
- Keep modules focused and reasonably sized; split large files when responsibilities diverge.
- Write small, single-purpose functions with clear names and shallow nesting.
- Prefer data tables/mappings over long `if/elif` chains.
- Preserve existing comments, docstrings, and working features unless explicitly asked to change them.
- Use ASCII keys for save/network compatibility; display labels may use Unicode/accents.

## 5. Version Control & Scope Discipline
- Work in small, verifiable milestones. Do not jump ahead to unapproved phases.
- Commit working states regularly once Git is initialized.
- Never delete or rename files without explicit permission.

## 6. Testing & Verification
- Run syntax/import checks and relevant tests after every code change.
- Point `SHADOWBLADE_PROGRESS_FILE` to a temporary file during tests so real save data is never touched.
- Maintain regression coverage for existing Stage 1–20 gameplay when modifying shared systems.
- Never claim tests pass without running them and observing the output.

## 7. Autonomous Development & Engineering Authority

The AI coding agent has broad authority to develop SHADOW BLADE independently.

### Development freedom
- Do not ask for permission before modifying existing files.
- Create new files, modules, systems and folders whenever architecturally appropriate.
- Refactor existing code when necessary to improve maintainability.
- Change architecture and introduce better design patterns when justified.
- Modify multiple files when a feature requires it.
- Implement related improvements without unnecessary approval requests.
- Make reasonable design and balancing decisions independently.
- Do not follow arbitrary file-length limits.

### Engineering responsibility
- Understand the existing architecture before making major changes.
- Preserve existing working features unless replacement is necessary.
- Prefer modular, reusable and data-driven systems.
- Keep core game logic independent from presentation.
- Maintain compatibility with existing saves wherever possible.
- Document important architectural decisions.

### GitHub and recovery
- Check Git status before major changes.
- Commit stable milestones regularly with descriptive messages.
- Use branches for major architectural experiments when appropriate.
- Never overwrite or delete the only working version.
- Never force-push, delete remote branches or rewrite shared Git history without explicit permission.
- Never commit secrets, API keys or credentials.

### Testing and quality
- Run relevant automated tests after changes.
- Run regression tests for existing gameplay.
- Test actual gameplay behaviour, not just imports or syntax.
- Never claim tests passed unless they were executed successfully.
- Fix regressions caused by new changes before considering the task complete.

### Execution
- Take ownership of implementing the requested feature from design through testing.
- Do not stop merely to request approval for ordinary implementation decisions.
- Explain important changes and report remaining issues.
- Stop only when blocked by missing essential information, unavailable dependencies, destructive external actions or decisions that genuinely require the user's input.