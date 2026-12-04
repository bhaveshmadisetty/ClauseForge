A reviewer outside the factory examined a task you generated earlier in this session and reported
the defect below. Your earlier reference implementation, tests and mutants were accepted by every
automated gate, so the tests did not catch this. Treat the finding as a claim to verify, not as fact.

## Reported finding
{finding}

## What to do
1. Read the reference implementation (under {source_dirs}) and `_task/instruction.md`, and decide
   whether the finding is correct. If the instruction is ambiguous on this point, make it precise
   (keep the clause numbering R1..Rn; do not paste code into it).
2. Fix the reference implementation so it satisfies the instruction exactly for this kind of input,
   not only for the one example given.
3. Add at least one test to `_task/{test_file}`, named `test_r<k>_...` after the clause it checks,
   that FAILS with your previous reference and PASSES with the fixed one. The validator will run
   your previous reference against the new tests and reject the task if it still passes them.
4. Keep `_task/mutants.json` valid for the fixed code: every mutant's `find` text must still occur
   exactly once in its file, and every mutant must still violate its clause.
5. Update `_task/meta.json` if clauses changed.

You still cannot execute code. Reply with just the slug when done.
