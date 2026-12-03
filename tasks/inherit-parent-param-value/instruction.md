Large CLIs built from nested groups often declare the same option at several levels (for example `--profile` or `--log-level` on the root group and again on a subcommand). Today a subcommand cannot pick up a value the user already gave to a parent group, so users must repeat it. Add an opt-in way for a parameter to inherit an explicitly provided value from a parent context, with a well-defined precedence and a dedicated parameter source so the application can tell where the value came from.

## Requirements

R1. `click.ParameterSource` gains a new member `INHERITED`. Members are ordered (by value and by iteration order) as `PROMPT`, `COMMANDLINE`, `ENVIRONMENT`, `INHERITED`, `DEFAULT_MAP`, `DEFAULT`, so that `ParameterSource.ENVIRONMENT < ParameterSource.INHERITED < ParameterSource.DEFAULT_MAP`.

R2. `click.Parameter` (and therefore `click.Option`, `click.Argument`, `@click.option` and `@click.argument`) accepts a keyword argument `inherit: bool | str = False`, stored on the instance as the attribute `inherit`. When `inherit=True` and the parameter receives no value from the command line or from an environment variable, its value is taken from a parent context's parameter of the same name (see R4/R5), and `ctx.get_parameter_source(name)` returns `ParameterSource.INHERITED`. The inherited value is the parent's final value from `ctx.params`; it is then processed by the inheriting parameter like any other value (converted with its own `type`, passed to its own `callback`), and it satisfies `required=True`. With `inherit=False` nothing changes.

R3. Precedence: a value given on the subcommand's own command line, or through its environment variable (explicit `envvar` or `auto_envvar_prefix`), wins over an inherited value. An inherited value wins over the subcommand's `default_map` entry and over the parameter's `default`.

R4. Only explicitly provided parent values are inherited: the parent's parameter source for that name must be `COMMANDLINE`, `ENVIRONMENT`, `PROMPT` or `INHERITED`. A parent value whose source is `DEFAULT` or `DEFAULT_MAP` is not inherited; if nothing can be inherited, normal resolution continues with the subcommand's own `default_map` and then its `default`.

R5. Ancestors are searched from the nearest parent context up to the root. A context that does not have the parameter name in its `params`, or whose value for it is not explicitly provided (per R4), is skipped and the search continues with its parent. The first match wins, so a value given to the nearest group overrides one given to the root group.

R6. If `inherit` is a string, it names the parent parameter to inherit from (looked up in the ancestors' `params` by that name) instead of the parameter's own name. A parent parameter that has the inheriting parameter's own name is then not considered.

R7. For an `Option` with `prompt` enabled, an inherited value counts as provided: no prompt is shown. If nothing is inherited, prompting behaves as before (it happens when the value would otherwise come from the default map or default).

Existing behaviour of the library must not change.
