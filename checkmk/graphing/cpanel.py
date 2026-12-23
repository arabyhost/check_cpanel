# SPDX-License-Identifier: GPL-2.0-only
"""Names, units and colours of the figures check_cpanel reports."""
from cmk.graphing.v1 import Title
from cmk.graphing.v1.metrics import Color, DecimalNotation, IECNotation, MaximumOf, Metric, StrictPrecision, Unit
from cmk.graphing.v1.perfometers import Closed, FocusRange, Perfometer

BYTES = Unit(IECNotation("B"))
COUNT = Unit(DecimalNotation(""), StrictPrecision(0))

metric_cpanel_disk = Metric(name="cpanel_disk", title=Title("Disk space of the cPanel account"), unit=BYTES, color=Color.BLUE)
metric_cpanel_files = Metric(name="cpanel_files", title=Title("Files of the cPanel account"), unit=COUNT, color=Color.PURPLE)
metric_cpanel_bandwidth = Metric(name="cpanel_bandwidth", title=Title("Bandwidth of the cPanel account this month"), unit=BYTES, color=Color.GREEN)
metric_cpanel_fullest_mailbox = Metric(
    name="cpanel_fullest_mailbox", title=Title("Fullest mailbox"), unit=Unit(DecimalNotation("%")), color=Color.ORANGE
)
metric_cpanel_ssl_days = Metric(
    name="cpanel_ssl_days", title=Title("Days until the first SSL certificate ends"), unit=Unit(DecimalNotation("days"), StrictPrecision(0)), color=Color.CYAN
)

perfometer_cpanel_disk = Perfometer(
    name="cpanel_disk",
    focus_range=FocusRange(Closed(0), Closed(MaximumOf("cpanel_disk", Color.GRAY))),
    segments=["cpanel_disk"],
)
