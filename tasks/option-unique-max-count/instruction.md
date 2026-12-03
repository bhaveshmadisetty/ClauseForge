# Unique and bounded values for `multiple` options

Options declared with `multiple=True` collect every occurrence, so users who repeat a
value (`--tag a --tag a`) produce duplicates, and nothing limits how many values a user
may pass. Every CLI that needs "a set of tags" or "up to three targets" has to write the
same callback. Add two keyword arguments to `click.Option` (and therefore to
`@click.option`) that make an option drop duplicate values and cap the number of values
it accepts, with a clear usage error.

## Requirements

R1. `click.Option` (and `@click.option`) accepts two new keyword arguments:
`unique: bool = False` and `max_count: int | None = None`. Their values are stored on the
option as the attributes `unique` and `max_count` (so an option created without them has
`opt.unique is False` and `opt.max_count is None`). With the defaults, values are
collected exactly as before (duplicates kept, no limit).

R2. When `unique=True`, duplicate values are removed from the collected tuple, keeping the
first occurrence of each value and preserving the order of first occurrences. Values are
compared after type conversion, so with `type=int` the inputs `1` and `01` are
duplicates. Example: `--tag a --tag b --tag a` yields `("a", "b")`.

R3. When `unique=True` is combined with `nargs > 1`, each occurrence is a tuple, and an
occurrence is a duplicate only if the whole tuple equals an earlier one. Example with
`nargs=2, type=int`: `--pt 1 2 --pt 1 3 --pt 1 2` yields `((1, 2), (1, 3))`.

R4. When `max_count` is set and more than `max_count` values are collected, the command
fails with a usage error (exit code 2) whose message is
`Invalid value for '--tag': At most 2 values are allowed, but 3 were given.`
(for an option named `--tag`, `max_count=2`, 3 values). When `max_count` is `1` the
message reads `At most 1 value is allowed, but 2 were given.` Exactly `max_count`
values, or no values at all, are accepted.

R5. When both `unique=True` and `max_count` are set, duplicates are removed first and the
limit is checked against the number of remaining values (the count in the error message
is also the de-duplicated count).

R6. The `unique` and `max_count` rules apply to the option's value regardless of where it
comes from: the command line, an environment variable (`envvar`, split on whitespace as
usual for `multiple` options) or the option's `default`.

R7. Invalid configuration fails when the option is created:
`unique=True` without `multiple=True` raises `TypeError("'unique' is only valid with 'multiple'.")`;
`max_count` (not `None`) without `multiple=True` raises
`TypeError("'max_count' is only valid with 'multiple'.")`;
`max_count` less than `1` raises `ValueError("'max_count' must be at least 1.")`.

Existing behaviour of the library must not change.
