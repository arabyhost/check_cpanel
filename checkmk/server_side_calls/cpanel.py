# SPDX-License-Identifier: GPL-2.0-only
"""Turns the rule into a call of check_cpanel. The token stays in the password store; the command line only names it."""
from collections.abc import Iterator, Sequence

from pydantic import BaseModel

from cmk.server_side_calls.v1 import ActiveCheckCommand, ActiveCheckConfig, HostConfig, Secret, replace_macros

Levels = tuple[str, tuple[float, float] | None]


class Params(BaseModel):
    server: str
    user: str
    token: Secret
    service: str | None = None
    usage: Levels | None = None
    ssl: Levels | None = None
    only: Sequence[str] = ()
    ignore: Sequence[str] = ()


def _levels(levels: Levels | None, warning: str, critical: str) -> list[str]:
    if levels is None:
        return []
    values = ["%g" % value for value in levels[1]] if levels[1] else ["none", "none"]
    return [warning, values[0], critical, values[1]]


def commands(params: Params, host: HostConfig) -> Iterator[ActiveCheckCommand]:
    arguments: list[str | Secret] = [
        "--host", replace_macros(params.server, host.macros),
        "--user", params.user,
        "--token-reference", params.token,
        *_levels(params.usage, "--warning", "--critical"),
        *_levels(params.ssl, "--ssl-warning", "--ssl-critical"),
    ]
    if params.only:
        arguments += ["--only", ",".join(params.only)]
    for pattern in params.ignore:
        arguments += ["--ignore", pattern]
    name = replace_macros(params.service, host.macros) if params.service else f"cPanel {params.user}"
    yield ActiveCheckCommand(service_description=name, command_arguments=arguments)


active_check_cpanel = ActiveCheckConfig(name="cpanel", parameter_parser=Params.model_validate, commands_function=commands)
