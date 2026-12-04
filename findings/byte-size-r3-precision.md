Task: byte-size-param-type, clause R3 ("the computed size must be exactly a whole number of bytes,
computed without floating point rounding").

Counterexample: "1.00000000000000000000000000001B" must fail with
"'1.00000000000000000000000000001B' is not a whole number of bytes." (and likewise any amount whose
exact value is fractional, whatever its number of digits).

The shipped reference computes Decimal(number) * multiplier under the default decimal context
(28 significant digits). The product is rounded to exactly 1 before the whole-number check, so the
reference returns 1 and accepts the input. None of the 22 feature tests use a number with more
than 28 significant digits, so every gate passed.

Reported by: an external review of the submission (simulated judging), 2026-12-04.
