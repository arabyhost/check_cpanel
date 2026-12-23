"""A real Checkmk site installs the package, gets the rule and runs the check against a stand-in for cPanel.

    python3 tests/checkmk.py checkmk/check-mk-raw:2.4.0-latest dist/cpanel_account-1.0.0.mkp
"""
import subprocess
import sys
import threading
import time

from standin import GB, CPanel, certificate, serve

IMAGE, PACKAGE = sys.argv[1:3]
NAME = "host.docker.internal"

SITE = r'''
all_hosts += ["hosting|cmk-agent|no-ip|site:cmk|lan|prod"]
host_attributes.update({"hosting": {"tag_agent": "no-agent", "tag_address_family": "no-ip"}})
active_checks.setdefault("cpanel", [])
active_checks["cpanel"] = [
    {"id": "11111111-1111-4111-8111-111111111111", "condition": {}, "options": {}, "value": {
        "server": "host.docker.internal:2083", "user": "demo",
        "token": ("cmk_postprocessed", "explicit_password", ("22222222-2222-4222-8222-222222222222", "TESTTOKEN"))}},
    {"id": "33333333-3333-4333-8333-333333333333", "condition": {}, "options": {}, "value": {
        "server": "host.docker.internal:2083", "user": "demo", "service": "Shop on $HOSTNAME$",
        "token": ("cmk_postprocessed", "explicit_password", ("44444444-4444-4444-8444-444444444444", "TESTTOKEN")),
        "usage": ("fixed", (20.0, 95.0)), "ssl": ("no_levels", None), "only": ["disk", "ssl"], "ignore": ["^dev[.]"]}},
] + active_checks["cpanel"]
extra_service_conf["check_interval"] = [{"id": "55555555-5555-4555-8555-555555555555", "condition": {}, "value": 60.0}] + extra_service_conf.get("check_interval", [])
'''


def docker(*words, stdin=None, check=True):
    done = subprocess.run(["docker", *words], input=stdin, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if check and done.returncode:
        sys.exit("docker %s\n%s" % (" ".join(words), done.stdout))
    return done.stdout


def site(command, stdin=None, check=True):
    return docker("exec", "-i", "-u", "cmk", "cmk", "bash", "-lc", "cd && " + command, stdin=stdin, check=check)


def until(what, ready, seconds=150):
    end = time.time() + seconds
    while time.time() < end:
        if ready():
            return
        time.sleep(3)
    print(site("lq 'GET services\nColumns: host_name description state plugin_output check_command\n'; tail -n 40 var/log/web.log", check=False))
    sys.exit("Gave up waiting for " + what)


def service(name):
    """Asks for a new check, and returns the state and the text once there is one."""
    site("lq", "COMMAND [%d] SCHEDULE_FORCED_SVC_CHECK;hosting;%s;%d\n" % (time.time(), name, time.time()))
    found = site("lq", "GET services\nColumns: has_been_checked state plugin_output perf_data\nFilter: description = %s\n" % name, check=False).strip()
    return found.split(";", 2)[1:] if found.startswith("1;") else ["", found]


subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=" + NAME, "-addext", "subjectAltName=DNS:" + NAME,
                "-keyout", "/tmp/key.pem", "-out", "/tmp/cert.pem"], check=True, stderr=subprocess.DEVNULL)
threading.Thread(target=serve("0.0.0.0", 2083, "/tmp/cert.pem", "/tmp/key.pem").serve_forever, daemon=True).start()
CPanel.data["SSL/installed_hosts"].append(certificate("dev.example.com", 300, own=1))

docker("run", "-d", "--name", "cmk", "-e", "CMK_PASSWORD=stand-in", "--add-host", NAME + ":host-gateway", IMAGE)
until("the site", lambda: docker("inspect", "-f", "{{.State.Health.Status}}", "cmk").strip() == "healthy", 240)
print(site("omd version"))
site("cat >> var/ssl/ca-certificates.crt", open("/tmp/cert.pem").read())

docker("cp", PACKAGE, "cmk:/tmp/package.mkp")
name, version = PACKAGE.split("/")[-1][: -len(".mkp")].rsplit("-", 1)
print(site("mkp add /tmp/package.mkp && mkp enable %s %s && mkp list && find local/lib/python3/cmk_addons/plugins/cpanel -type f -ls" % (name, version)))
print(site("cat > /tmp/form.py; python3 /tmp/form.py", """
from cmk_addons.plugins.cpanel.rulesets.cpanel import rule_spec_cpanel
from cmk_addons.plugins.cpanel.graphing import cpanel
form = rule_spec_cpanel.parameter_form()
print("The rule has", ", ".join(form.elements), "and there are", sum(name.startswith("metric_") for name in vars(cpanel)), "metrics")
"""))
site("cat > etc/check_mk/conf.d/zz_test.mk", SITE)
print(site("cmk -R"))
until("the services", lambda: "Shop on hosting" in site("lq", "GET services\nColumns: description\n", check=False))

until("the first service", lambda: service("cPanel demo")[0] == "1")
first = service("cPanel demo")[1]
print(first)
assert first.startswith("CPANEL WARNING - self-signed certificate on dev.example.com (!), disk 25% of 20 GB, files 3% of 400,000, bandwidth"), first
assert "cpanel_disk=%dB" % (5 * GB) in first, first

until("the second service", lambda: service("Shop on hosting")[0] == "1")
second = service("Shop on hosting")[1]
print(second)
assert second.startswith("CPANEL WARNING - disk 25% of 20 GB (!), SSL good for 45 days"), second
assert "files" not in second and "dev.example.com" not in second, second

command = site("grep -rhoE 'check_cpanel.{0,300}' var/check_mk/core/ etc/nagios/conf.d/ 2>/dev/null | head -5; true")
print(command)
assert "check_cpanel" in command and "TESTTOKEN" not in command, "the token must stay in the password store"

CPanel.data["ResourceUsage/get_usages"][0]["usage"] = 19 * GB
until("the full disk", lambda: service("cPanel demo")[0] == "2")
print(service("cPanel demo")[1])
print("All good.")
