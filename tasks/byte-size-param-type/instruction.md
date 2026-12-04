Many command line tools accept sizes such as cache limits, upload chunk sizes or
memory caps. Today every click application has to hand-roll parsing of strings
like `10MB` or `1.5 GiB`, usually with inconsistent unit handling and vague error
messages. Add a built-in parameter type, `click.ByteSize`, that parses
human-readable sizes into an exact number of bytes, with optional bounds and
precise error messages.

## Requirements

R1. A new parameter type `click.ByteSize(min=None, max=None)` is exported from the
top-level `click` package (and defined in `click.types`). Converting a value
returns an `int` number of bytes. A string consisting only of decimal digits is a
number of bytes (`"42"` -> `42`). Leading and trailing whitespace around the whole
value is ignored (`"  42  "` -> `42`), and optional whitespace is allowed between
the number and the unit (`"10 KB"` -> `10000`).

R2. The unit that follows the number is matched case-insensitively against this
table: no unit or `B` = 1; `K` and `KB` = 1000; `M` and `MB` = 1000**2; `G` and
`GB` = 1000**3; `T` and `TB` = 1000**4; `KiB` = 1024; `MiB` = 1024**2;
`GiB` = 1024**3; `TiB` = 1024**4. The result is the number multiplied by the
unit's multiplier (e.g. `"2MiB"` -> `2097152`, `"3gb"` -> `3000000000`).

R3. The number may have a fractional part written as digits, a `.`, and digits
(e.g. `"1.5KB"` -> `1500`, `"0.5KiB"` -> `512`, `"3.0B"` -> `3`). The computed
size must be exactly a whole number of bytes. The size is computed exactly,
with no floating point or limited-precision rounding, however many digits the
number has (so `"1.00000000000000000000000000001B"` is not whole, and
`"123456789012345678901234567890123"` converts to exactly that integer); otherwise conversion fails with the message
`"{value!r} is not a whole number of bytes."`, where `value` is the value as
originally given (e.g. `'1.5B' is not a whole number of bytes.`, and also for
`"1.0001KB"` or `"0.3KiB"`).

R4. Any string that does not match the grammar of R1–R3 fails with the message
`"{value!r} is not a valid byte size."`, where `value` is the value as originally
given. This includes the empty string, negative numbers (`"-5"`), a leading sign
(`"+5"`), exponents (`"1e3"`), a number without leading or trailing digits around
the dot (`".5KB"`, `"5.KB"`), a unit without a number (`"KB"`), and unknown units
(`"10XB"`, `"10 bytes"`).

R5. A Python `int` (not `bool`) value is accepted as a number of bytes and
returned unchanged when it is `0` or greater, so integer defaults such as
`default=0` work. A negative `int` fails with the message
`"{value!r} is not a valid byte size."` (e.g. `-1 is not a valid byte size.`).

R6. `min` and `max` are inclusive bounds given either as an `int` number of bytes
or as a size string parsed with the rules above (e.g. `max="1KiB"` means 1024).
Every converted value, including `int` inputs, outside the bounds fails with the
message `"{value} is not in the range {range}."`, where `value` is the converted
number of bytes and `range` is `x>={min}` when only `min` is set, `x<={max}` when
only `max` is set, and `{min}<=x<={max}` when both are set, with bounds shown as
integer byte counts (e.g. `2000 is not in the range x<=1024.`). Values equal to a
bound are accepted.

R7. In help output the type's metavar is `SIZE` (e.g. an option `--size` is
shown as `--size SIZE`). `ByteSize(...).to_info_dict()` returns
`{"param_type": "ByteSize", "name": "byte size", "min": <min>, "max": <max>}`
where the bounds are the resolved integer byte counts (or `None`).

Existing behaviour of the library must not change.
