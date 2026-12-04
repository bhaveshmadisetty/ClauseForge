Task: group-subcommand-abbreviations, clauses R3 and R6 (exact-match precedence vs. normalized prefix
matching). The instruction is ambiguous here; this finding settles it.

Example: group with allow_abbreviations=True, context_settings={"token_normalize_func": str.lower}, and
commands registered as "Start" and "Starter". The shipped reference gives:
  "Start" -> runs Start
  "STA"   -> Ambiguous command 'STA'. Possible matches: Start, Starter.   (correct)
  "START" -> Ambiguous command 'START'. Possible matches: Start, Starter.
  "start" -> Ambiguous command 'start'. Possible matches: Start, Starter.

R6 already applies the normalize function to both the typed name and each command name for prefix matching,
so a solver can reasonably expect the same for exact matching. Intended outcome (decided by the team): when
abbreviations are enabled, a command whose NORMALIZED name equals the NORMALIZED typed name is an exact match
and takes precedence over prefix matching, so "START" and "start" both run Start (reported under its
registered name "Start"), while "STA" stays ambiguous. State this in R3 with this example, and test it.

Reported by: an external review of the submission (simulated judging), 2026-12-04.
