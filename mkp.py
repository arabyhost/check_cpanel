#!/usr/bin/env python3
"""Builds dist/cpanel_account-<version>.mkp, the package Checkmk installs.

An MKP is a gzipped tar: the manifest as "info" (Python) and "info.json", and one tar for each kind of file.
"""
import io
import json
import pathlib
import pprint
import re
import tarfile

here = pathlib.Path(__file__).resolve().parent
VERSION = re.search(r'^VERSION = "(.+)"', (here / "check_cpanel").read_text(encoding="utf-8"), re.M).group(1)
MTIME = 1798020000  # the same files always make the same package
FILES = {
    "cpanel/libexec/check_cpanel": here / "check_cpanel",
    "cpanel/graphing/cpanel.py": here / "checkmk/graphing/cpanel.py",
    "cpanel/rulesets/cpanel.py": here / "checkmk/rulesets/cpanel.py",
    "cpanel/server_side_calls/cpanel.py": here / "checkmk/server_side_calls/cpanel.py",
}

manifest = {
    "title": "cPanel hosting account",
    "name": "cpanel_account",
    "version": VERSION,
    "version.packaged": "2.4.0",
    "version.min_required": "2.3.0",
    "version.usable_until": None,
    "author": "ArabyHost",
    "download_url": "https://arabyhost.com/en/guides/monitor-cpanel-account/",
    "description": (here / "checkmk/description.md").read_text(encoding="utf-8"),
    "files": {"cmk_addons_plugins": sorted(FILES)},
}


def tar(files, compress=""):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w" + compress, format=tarfile.GNU_FORMAT) as archive:
        for name, content, mode in files:
            entry = tarfile.TarInfo(name)
            entry.size, entry.mode, entry.mtime = len(content), mode, MTIME
            archive.addfile(entry, io.BytesIO(content))
    return data.getvalue()


plugins = tar([(name, FILES[name].read_bytes(), 0o700 if "/libexec/" in name else 0o600) for name in sorted(FILES)])
package = here / "dist" / ("cpanel_account-%s.mkp" % VERSION)
package.parent.mkdir(exist_ok=True)
package.write_bytes(tar([
    ("info", (pprint.pformat(manifest) + "\n").encode(), 0o644),
    ("info.json", json.dumps(manifest).encode(), 0o644),
    ("cmk_addons_plugins.tar", plugins, 0o644),
], ":gz"))
print(package.relative_to(here))
