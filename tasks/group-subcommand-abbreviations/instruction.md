# Subcommand abbreviations for `click.Group`

Tools with many subcommands (think `git`, `hg`, `pip`) are much nicer to use when
users can type a short, unambiguous prefix such as `mytool sta` instead of
`mytool status`. Today every Click project re-implements this by subclassing
`Group` and overriding `get_command`, usually with subtle bugs around hidden
commands, normalization and ambiguous prefixes. Add opt-in, built-in support for
resolving a subcommand from a unique prefix of its name.

## Requirements

R1. `click.Group.__init__` accepts a new keyword argument `allow_abbreviations: bool = False`,
stored on the instance as the attribute `allow_abbreviations`. It can be passed through
`@click.group(...)`, `click.Group(...)` and subclasses such as `click.CommandCollection(...)`.
When it is `False` (the default) command resolution is unchanged: a prefix such as `sta`
for a command `status` fails with the usual `No such command 'sta'.` error.

R2. When `allow_abbreviations` is `True` and the typed subcommand name does not match a
command (neither directly nor after the context's `token_normalize_func`), the group looks
at the command names returned by its `list_commands(ctx)` (looking each one up with
`get_command`). If exactly one candidate name starts with the typed name, that command is
invoked as if its full name had been typed: `ctx.invoked_subcommand` is the full name and the
subcommand's context `info_name` is the full name (so its usage line shows e.g.
`Usage: cli status [OPTIONS]`). This applies to every subcommand in `chain=True` groups and to
commands provided by `CommandCollection` sources. A name that is not a prefix of any candidate
still fails with `No such command '<typed>'.`

R3. An exact match always takes precedence over prefix matching: if the typed name (or its
normalized form via `token_normalize_func`) is the exact name of a command, that command is
used even if the name is also a prefix of other commands (e.g. `log` with commands `log` and
`login` invokes `log`). Hidden commands remain reachable by their exact name. When
abbreviations are enabled and the context has a `token_normalize_func`, a command whose
*normalized registered name* equals the normalized typed name also counts as an exact match and
takes precedence over prefix matching; it is invoked and reported under its registered name.
For example, with `token_normalize_func=str.lower` and commands `Start` and `Starter`, typing
`START` or `start` invokes `Start` (`ctx.invoked_subcommand == "Start"`), while `STA` is still
ambiguous (see R4/R6).

R4. If more than one candidate name starts with the typed name, resolution fails with a usage
error (exit code 2) and the message
`Ambiguous command '<typed>'. Possible matches: <names>.` where `<typed>` is the name exactly
as the user typed it (formatted with `repr`, like the existing "No such command" message) and
`<names>` is the matching command names sorted alphabetically and joined with `", "`.
For example: `Error: Ambiguous command 'st'. Possible matches: start, status.` No subcommand is
invoked.

R5. Hidden commands (`hidden=True`) are never prefix-match candidates: they neither cause
ambiguity nor are reached by a prefix. If the only command starting with the typed name is
hidden, the result is `No such command '<typed>'.`

R6. When the context has a `token_normalize_func`, the prefix comparison uses the normalized
typed name and the normalized form of each candidate command name (the function is applied to
both). The resolved command is still reported under its registered (un-normalized) name, and
the ambiguity message shows the name as originally typed and the registered names. For
example, with `token_normalize_func=str.lower` and commands `Start` and `Status`, typing `ST`
fails with `Ambiguous command 'ST'. Possible matches: Start, Status.`

R7. An empty subcommand name (`""`) is never treated as a prefix: it fails with
`No such command ''.` even when abbreviations are enabled, regardless of how many commands the
group has.

Existing behaviour of the library must not change.
