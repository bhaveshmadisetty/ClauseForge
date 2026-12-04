CLIs often take a selection of integers, such as CPU cores (`--cpus 0-3,8`), pages to print, or test shard indices. Today every application has to parse these lists itself. This task adds a built-in parameter type, `click.IntSet`, that parses these lists, normalises them and gives precise errors when the input is invalid.

## Requirements

R1. `click.IntSet(min=None, max=None)` is a new parameter type exported from the `click` package. A string value is a comma-separated list of items. Each item is either a non-negative integer `N` written with ASCII digits only, or an inclusive range `A-B`, which means every integer from `A` to `B`. Leading zeros are allowed (`007` is 7). Whitespace is allowed before and after each item and on either side of the `-` in a range (`" 1 - 3 , 5 "` is valid). Signs and any other characters are not allowed.

R2. The converted value is always a `tuple` of `int`, sorted in ascending order with duplicates removed. Overlapping ranges and repeated numbers therefore merge: `"9,1-3,2,1"` becomes `(1, 2, 3, 9)`.

R3. A malformed string fails with `BadParameter` and the message `"{value!r} is not a valid integer set."`, where `value` is the original string. Malformed input includes the empty string, an empty item (for example `"1,,2"`, a leading comma or a trailing comma), a range with more than one `-`, a missing range endpoint (`"-3"`, `"3-"`), and an item containing two numbers separated by whitespace. The whole string is checked for malformed items before any of the checks in R4 and R5, so this error takes precedence over them.

R4. A range whose start is greater than its end fails with the message `"{start}-{end} is a descending range."`, using the parsed integer values (so `"09-008"` gives `"9-8 is a descending range."`). If there are several descending ranges, the first one from the left is reported. A range whose start equals its end, such as `"3-3"`, is valid and yields that single number.

R5. `min` and `max` are inclusive bounds; `None` means that side is unbounded. If any resulting number is outside the bounds, conversion fails with `"{n} is not in the range {range}."`, where `n` is the smallest resulting number that is out of range. `range` is `x>={min}` when only `min` is set, `x<={max}` when only `max` is set, and `{min}<=x<={max}` when both are set.

R6. Non-string values are also accepted. An `int` converts to a one-element tuple. Any other iterable of `int` values is normalised as in R2 and bounds-checked as in R5. An iterable that contains a non-`int` element fails with the R3 message, using the `repr` of the given value (for example `"[1, 'a'] is not a valid integer set."`).

R7. In help output, the default metavar for an option of this type is `INTSET`. `to_info_dict()` returns `param_type` `"IntSet"`, `name` `"integer set"`, and the `min` and `max` values passed to the constructor.

Existing behaviour of the library must not change.
