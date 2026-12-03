The repository at `/app` is the `click` Python library.

Add a public helper `pluralize(count: int, word: str, plural: str | None = None) -> str` to `click/utils.py` (module `click.utils`).

- It returns `"<count> <word>"` when `count == 1` (and `-1`), otherwise `"<count> <plural>"`.
- When `plural` is omitted, the plural form is `word + "s"`.
- `count` must be an `int`; any other type raises `TypeError`.

Do not change existing behaviour of the library.
