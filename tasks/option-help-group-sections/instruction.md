Commands with many options produce one long, flat "Options" list in their help
page, which makes it hard for users to find related settings. Click should let
authors group options under named headings (for example "Network" or
"Output formatting") so the help page is split into several sections, without
needing a custom `Command` subclass or a third-party plugin.

## Requirements

R1. `click.Option` accepts a new keyword argument `help_group: str | None = None`,
which is stored on the instance as the `help_group` attribute (`None` when not
given). It can also be passed through the `@click.option(...)` decorator. An
option with a `help_group` is **not** listed in the default `Options:` section
of the help page; options with `help_group=None` (including the automatic
`--help` option) are listed there exactly as before.

R2. For every distinct `help_group` value, the help page contains a separate
section whose heading is the group name used verbatim (no translation, case
change or trimming) followed by a colon, e.g. `Network:`. Each such section is
formatted like the `Options:` section (a blank line before the heading, entries
indented by two spaces) and is rendered after the `Options:` section. The
option-name column of each section is aligned independently of the other
sections. For example, with `--name TEXT` (ungrouped) and `--host TEXT` /
`--port INTEGER` (group `Network`), `--help` of command `cli` prints exactly:

```
Usage: cli [OPTIONS]

Options:
  --name TEXT  Your name.
  --help       Show this message and exit.

Network:
  --host TEXT     Server host.
  --port INTEGER  Server port.
```

R3. Group sections appear in the order in which each group's first visible
option appears among the command's parameters (declaration order), not
alphabetically. Inside a section, options are listed in declaration order,
even when options of different groups are declared interleaved.

R4. Hidden options (`hidden=True`) are ignored for grouping: a group whose
options are all hidden produces no section (and no heading), and a hidden
option does not influence the order of the group sections. If a command has no
visible ungrouped option (e.g. `add_help_option=False` and every visible option
has a `help_group`), the `Options:` section is omitted entirely while the group
sections are still rendered.

R5. For a `click.Group`, all option sections (`Options:` and every group
section) are rendered before the `Commands:` section.

R6. Passing an empty or whitespace-only string as `help_group` raises
`ValueError` with the message `'help_group' must be a non-empty string.` when
the option is created (this also applies when using `@click.option`).

Existing behaviour of the library must not change.
