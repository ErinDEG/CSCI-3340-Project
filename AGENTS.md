# Campus Hub — Codex project guidance

## Project and goal
- University CSCI-3340 Software Engineering final project, three-person team.
- Repository: https://github.com/ErinDEG/CSCI-3340-Project
- Stack: Python, Django, HTML/CSS; inspect current repository before assuming exact dependencies or database configuration.
- Goal: a functioning campus community web application, with four planned modules: Lost & Found, Study Groups, Campus Events, and BorrowBuddy (student-to-student item lending).
- User is new to Django and collaborative GitHub, and prefers plain-language explanations of the purpose of changes and how to test them.
- Deadline is urgent: user reports about three days remaining as of December 3, 2026. Confirm exact rubric and deadline if available in repo or from user; do not invent requirements.

## Known history (verify in code)
- Original scaffold included `app/manage.py`, `app/config`, `app/core`, and feature app directories. The team has since made additional changes.
- Authentication work included registration with Django UserCreationForm, login/logout, templates and homepage authentication links.
- `feature/registration` was merged into `feature/events` (Git merge commit `815e9a7`), but the events feature was unfinished at last check. Registration previously had an open pull request targeting main.
- There were branches named `feature/events`, `feature/registration`, `feature/borrowBuddy`, `feature/lost-found`, `feature/study-groups`, and a local `AI-Class-Assignment` branch. Fetch and inspect the current state; names and merge state may have changed.
- The HTML-only dark-themed designs on the `AI-Class-Assignment` branch were for a separate assignment and must **not** be merged into the real final project unless the user explicitly changes this decision. The registration branch's 'Decorated HTML with CSS' commit was NOT part of that separate assignment.
- An earlier local run failed in `app/config/settings.py` at `from app import study_groups`; verify whether this was fixed before making changes.
- In a prior check, four tests passed, but the events migrations were pending locally. These observations are historical, not proof of current status.

## Working rules
1. Start with a read-only audit: current branch, `git status`, branch structure, apps, models, urls, templates, tests, migrations, README, and assignment rubric (if present).
2. Produce a concise gap analysis distinguishing working features, incomplete features, broken functionality, and unknowns. Do not assume code exists or works solely from this document.
3. Prioritize a tested minimum viable submission over optional polish: functional auth, CRUD/social interactions relevant to the rubric, working navigation, templates, migrations, and clear setup instructions.
4. Make changes in a dedicated feature branch. Never force-push, hard-reset, delete branches, merge unfinished branches, or modify another contributor's work without explicit authorization.
5. Preserve Django authentication and security practices, including CSRF tokens, password hashing, authorization checks, and correct ownership checks on update/delete actions.
6. Run appropriate project checks and tests, report failures and fixes, and explain commands to the student briefly.
7. Do not commit secrets, `.venv`, local `db.sqlite3`, or other private environment state. Commit necessary migration files.
8. Ask before major architectural rewrites; prefer small, coherent changes and a practical submission checklist.
9. The source repository and official assignment requirements take precedence over this historical summary when they differ.
