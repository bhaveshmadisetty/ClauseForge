Shell completion for options that accept several values (`multiple=True`) and for
variadic arguments (`nargs=-1`) keeps offering values the user has already typed.
For example, with `mytool --tag red --tag <TAB>`, `red` is suggested again even though
repeating it is pointless. Add an opt-in way for a parameter to ask shell completion
to skip values that were already supplied for it on the command line.

## Requirements

R1. `click.Option` and `click.Argument` (and therefore `@click.option` / `@click.argument`)
accept a new keyword argument `complete_unique: bool = False`. The value is available as
the attribute `param.complete_unique`. When it is `False` (the default), completion
behaves exactly as before: values already given are still offered.

R2. For an option with `multiple=True` and `complete_unique=True`, when completing a
value of that option (through `click.shell_completion.ShellComplete.get_completions(args,
incomplete)` or the shell completion entry point), every candidate whose value equals a
value already given for that option on the command line (in `args`) is omitted. The
remaining candidates keep their original order, and the usual filtering by the
`incomplete` prefix still applies. This holds regardless of `expose_value`: a parameter
declared with `expose_value=False` excludes its already-given values exactly like one
with `expose_value=True`. Example: with choices `a`, `ab`, `b` and
args `["--tag", "a", "--tag"]`, completing `""` yields `ab`, `b` and completing `"a"`
yields `ab`.

R3. The same applies to an argument with `nargs=-1` and `complete_unique=True`: values
already given for that argument on the command line are not offered again, also when the
argument has `expose_value=False` (e.g. choices
`x`, `y`, `z`, args `["x"]`, incomplete `""` → `y`, `z`).

R4. The exclusion also applies when the parameter has a custom `shell_complete`
function, whether it returns a list of strings or a list of `CompletionItem`. Items that
are kept are returned unchanged (same value, `help` and other attributes) and in the
order the function returned them.

R5. Only values that came from the command line are excluded. Values coming from the
parameter's `default` or from its environment variable (`envvar`) are never excluded.
When the parameter is given on the command line, only the command-line values are
excluded (a default value that was not typed is still offered).

R6. A candidate is excluded when its value is equal to `str(v)` for some value `v` of the
parameter's processed value (after type conversion and the parameter's `callback`, if any;
this is the value Click would pass to the command callback). For example, for an `int` option given
`--n 01`, the candidate `"1"` is excluded but `"01"` is not; for a
`click.Choice(["red", "green", "blue"], case_sensitive=False)` option given `--color RED`,
the candidate `"red"` is excluded.

R7. Passing `complete_unique=True` to a parameter that is neither `multiple=True` nor
`nargs=-1` raises `TypeError` with exactly the message
`'complete_unique' requires 'multiple=True' or 'nargs=-1'.` when the parameter is
created (this includes arguments with `nargs=1` or `nargs=2`, and options without
`multiple=True`).

Existing behaviour of the library must not change.
