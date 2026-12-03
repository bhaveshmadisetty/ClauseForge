Many command line tools have options that only make sense in certain combinations: `--json` and `--table` are mutually exclusive output formats, `--password` is meaningless without `--user`, and so on. Today every Click user has to write this validation by hand inside the command callback (and usually forgets that values coming from defaults should not count). Click should let a command declare these relationships directly on its options and enforce them while parsing, reporting a regular usage error.

## Requirements

R1. `click.Option` (and therefore `@click.option`) accepts two new keyword arguments, `conflicts_with` and `requires`, each of type `str | Sequence[str] | None`, both defaulting to `None`. Each value names other options of the same command by their parameter name (`Parameter.name`, e.g. `"as_json"` for `@click.option("--json", "as_json")`, `"dry_run"` for `--dry-run`). They are stored on the option as the attributes `conflicts_with` and `requires`, always as a `tuple` of strings: `None` becomes `()`, a single string `"x"` becomes `("x",)`, and any other sequence is converted to a tuple preserving its order.

R2. If option A is provided (see R4) and any option named in A's `conflicts_with` is also provided, parsing fails with a `click.UsageError` (exit code 2 when run through `main`/`CliRunner`) whose message is `{A} cannot be used together with {B}.`, where `{B}` is the first name in A's `conflicts_with` (in the order given) that is provided. Each option is rendered as in Click's other usage errors: its option strings, each in single quotes, joined by ` / `, without secondary (`--no-...`) names, e.g. `'-o' / '--output'` or `'--color'`. A conflict declared only on A is enforced whatever order the options appear in on the command line; the error is always reported from A's side.

R3. If option A is provided and one or more options named in A's `requires` are not provided, parsing fails with a `click.UsageError` whose message is `{A} requires {B}.`, where `{B}` is the first name in A's `requires` (in the order given) that is not provided, rendered as in R2. When all required options are provided, no error occurs. Constraints are never checked for an option that is not itself provided.

R4. An option counts as "provided" only if its value came from the command line, an environment variable, or an interactive prompt (`ParameterSource.COMMANDLINE`, `ENVIRONMENT` or `PROMPT`). Values coming from the option's default or from `Context.default_map` do not count, whatever the value is: they neither trigger a conflict nor satisfy a requirement. A boolean flag given in its secondary form (e.g. `--no-color`) counts as provided.

R5. Constraints are checked only after every parameter of the command has been processed, so any other usage error raised while processing parameters (missing required value, invalid value, ...) is reported instead of a constraint violation. When several violations exist, only the first is reported: options are checked in the order they appear in the command's `params` list (top-to-bottom for decorators), and for each option its `conflicts_with` check is performed before its `requires` check.

R6. If a name in an option's `conflicts_with` or `requires` does not match the name of any `Option` of the same command (including names of arguments, which are not options), parsing the command raises `TypeError` with the message `{A} references unknown option '{name}'.` (`{A}` rendered as in R2), whether or not any option was provided.

R7. When the context uses resilient parsing (`resilient_parsing=True`, as during shell completion), `conflicts_with` and `requires` violations are not reported and the context is created normally with all parsed values.

Existing behaviour of the library must not change.
