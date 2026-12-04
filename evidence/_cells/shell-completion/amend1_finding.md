Task: completion-unique-values, clauses R2 and R5 ("every candidate whose value equals a value already
given for that option on the command line is omitted").

Counterexample: an option declared with
  @click.option("--tag", type=click.Choice(["red", "green"]), multiple=True, complete_unique=True, expose_value=False)
and args ["--tag", "red", "--tag"], incomplete "" must complete to ["green"]. The shipped reference returns
["red", "green"]. With expose_value=True (the default) it correctly returns ["green"].

expose_value only controls whether Click passes the value to the command callback; the instruction puts no
such condition on the completion rule. The reference looks up previously given values in ctx.params, which does
not contain parameters with expose_value=False, so they are never excluded. No feature test uses
expose_value=False, so every gate passed and Harbor gave reward 1.0.

Reported by: an external review of the submission (simulated judging), 2026-12-04.
