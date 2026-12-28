# For any agent (Antigravity, Manus, Codex, Cursor, Gemini, Claude, or a plain LLM)

Read `SKILL.md` in this folder and follow it. The method works with no tools at all. With a terminal and Python 3.9+ you also get timing and checks (standard library only, nothing to install).

1. Write the script in the format shown in `SKILL.md`
2. `python scripts/nafas.py check s.md`, fix every ✗, think about every ◦
3. `python scripts/nafas.py blind s.md --to 3`, read only that, and decide as a viewer
4. Deliver the script, three alternative openings, and what the user still has to confirm

Read a reference only when its step comes up. Reply in the user's language and write the script in the dialect they asked for.
Installing: keep the folder whole and named `nafas-script`, in the place your agent loads skills from. If your agent has no skills feature, put the folder in the project and tell it: "Read nafas-script/SKILL.md and use it".
