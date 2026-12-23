# SPDX-License-Identifier: GPL-2.0-only
"""The rule under Setup > Services > "cPanel hosting account"."""
from cmk.rulesets.v1 import Help, Label, Title
from cmk.rulesets.v1.form_specs import (
    DefaultValue,
    DictElement,
    Dictionary,
    InputHint,
    Integer,
    LevelDirection,
    List,
    MatchingScope,
    MultipleChoice,
    MultipleChoiceElement,
    Password,
    Percentage,
    RegularExpression,
    SimpleLevels,
    String,
)
from cmk.rulesets.v1.form_specs.validators import LengthInRange
from cmk.rulesets.v1.rule_specs import ActiveCheck, Topic

PARTS = (
    ("disk", Title("Disk space")),
    ("files", Title("Number of files")),
    ("bandwidth", Title("Bandwidth this month")),
    ("mailboxes", Title("Mailboxes that are nearly full")),
    ("ssl", Title("SSL certificates")),
)


def _form() -> Dictionary:
    return Dictionary(
        elements={
            "server": DictElement(
                required=True,
                parameter_form=String(
                    title=Title("Server name"),
                    help_text=Help("The name in the address of the cPanel, such as server.example.com. The port is 2083, or write name:port."),
                    prefill=DefaultValue("$HOSTNAME$"),
                    macro_support=True,
                    custom_validate=(LengthInRange(min_value=1),),
                ),
            ),
            "user": DictElement(
                required=True,
                parameter_form=String(title=Title("cPanel username"), custom_validate=(LengthInRange(min_value=1),)),
            ),
            "token": DictElement(
                required=True,
                parameter_form=Password(
                    title=Title("API token"),
                    help_text=Help("Made in cPanel under Security, Manage API Tokens."),
                ),
            ),
            "service": DictElement(
                parameter_form=String(
                    title=Title("Name of the service"),
                    help_text=Help('Without a name the service is called "cPanel" and the username.'),
                    macro_support=True,
                    custom_validate=(LengthInRange(min_value=1),),
                ),
            ),
            "usage": DictElement(
                parameter_form=SimpleLevels(
                    title=Title("Levels for used shares of a limit"),
                    help_text=Help("For disk space, files, bandwidth and each mailbox. Without this the levels are 80% and 90%."),
                    form_spec_template=Percentage(),
                    level_direction=LevelDirection.UPPER,
                    prefill_fixed_levels=DefaultValue((80.0, 90.0)),
                ),
            ),
            "ssl": DictElement(
                parameter_form=SimpleLevels(
                    title=Title("Levels for the days an SSL certificate has left"),
                    help_text=Help("Without this the levels are 10 and 3 days. cPanel renews its own certificates earlier than that."),
                    form_spec_template=Integer(unit_symbol="days"),
                    level_direction=LevelDirection.LOWER,
                    prefill_fixed_levels=DefaultValue((10, 3)),
                ),
            ),
            "only": DictElement(
                parameter_form=MultipleChoice(
                    title=Title("Check only these"),
                    elements=[MultipleChoiceElement(name=name, title=title) for name, title in PARTS],
                    prefill=DefaultValue([name for name, _ in PARTS]),
                ),
            ),
            "ignore": DictElement(
                parameter_form=List(
                    title=Title("Domains and mailboxes to leave out"),
                    element_template=RegularExpression(
                        label=Label("Pattern"),
                        predefined_help_text=MatchingScope.INFIX,
                        prefill=InputHint("^dev[.]"),
                    ),
                ),
            ),
        }
    )


rule_spec_cpanel = ActiveCheck(
    name="cpanel",
    title=Title("cPanel hosting account"),
    help_text=Help(
        "Watches one cPanel account through cPanel's own API: disk space, number of files, bandwidth, mailboxes and SSL "
        "certificates. It works with shared hosting: no root, no WHM and nothing to install on the server."
    ),
    topic=Topic.APPLICATIONS,
    parameter_form=_form,
)
