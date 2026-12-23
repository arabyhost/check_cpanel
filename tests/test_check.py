"""check_cpanel as a monitoring server runs it, against a stand-in for cPanel over HTTPS."""
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest

from standin import GB, CPanel, certificate, quiet, serve

CHECK = pathlib.Path(__file__).resolve().parent.parent / "check_cpanel"


class Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.cert, key = (os.path.join(cls.folder.name, name) for name in ("cert.pem", "key.pem"))
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=localhost", "-addext",
                        "subjectAltName=DNS:localhost", "-keyout", key, "-out", cls.cert], check=True, stderr=subprocess.DEVNULL)
        cls.server = serve("127.0.0.1", 0, cls.cert, key)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.folder.cleanup()

    def setUp(self):
        CPanel.data, CPanel.asked[:] = quiet(), []

    def check(self, *options, state, token="TESTTOKEN", host=None, trust=True):
        host = host or "localhost:%d" % self.server.server_address[1]
        command = [sys.executable, str(CHECK), "-H", host, "-u", "demo", *(["--ca-file", self.cert] if trust else []), *options]
        done = subprocess.run(command, env={"PATH": os.environ["PATH"], "CPANEL_TOKEN": token, "PYTHONIOENCODING": "ascii"}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        said = done.stdout.decode()
        self.assertEqual(done.returncode, state, said)
        self.assertNotIn("TESTTOKEN", said)
        return said

    def test_all_is_well(self):
        text, numbers = self.check(state=0).strip().split(" | ")
        self.assertEqual(text, "CPANEL OK - disk 25% of 20 GB, files 3% of 400,000, bandwidth this month 10% of 200 GB, 2 mailboxes, SSL good for 45 days")
        self.assertEqual(numbers.split()[0], "cpanel_disk=%dB;%d;%d;0;%d" % (5 * GB, 16 * GB, 18 * GB, 20 * GB))
        self.assertIn("cpanel_files=12535;320000;360000;0;400000", numbers)
        self.assertIn("cpanel_fullest_mailbox=9.8%;80;90;0;100", numbers)
        self.assertIn("cpanel_ssl_days=45;10:;3:;0;", numbers)
        self.assertEqual(len(CPanel.asked), 4)   # one answer serves both disk and bandwidth

    def test_the_worst_comes_first(self):
        CPanel.data["ResourceUsage/get_usages"][0]["usage"] = 17 * GB
        CPanel.data["SSL/installed_hosts"] = [certificate("example.com", 60), certificate("old.example.com", -2), certificate("shop.example.com", 1), certificate("a.example.com", 7)]
        said = self.check(state=2)
        self.assertTrue(said.startswith("CPANEL CRITICAL - SSL certificate: old.example.com ended, shop.example.com ends in 1 day (!!), disk 85% of 20 GB (!), "
                                        "SSL certificate: a.example.com ends in 7 days (!), files"), said)

    def test_limits_of_your_own(self):
        self.check("-w", "20", "-c", "30", state=1)
        self.check("-w", "5", "-c", "20", state=2)
        self.check("--ssl-warning", "50", state=1)

    def test_no_levels(self):
        CPanel.data["ResourceUsage/get_usages"][0]["usage"] = 25 * GB
        CPanel.data["SSL/installed_hosts"].append(certificate("old.example.com", -2))
        said = self.check("-w", "none", "-c", "none", "--ssl-warning", "none", "--ssl-critical", "none", state=0)
        self.assertIn("disk 125% of 20 GB", said)
        self.assertIn("cpanel_disk=%dB;;;0;%d" % (25 * GB, 20 * GB), said)
        self.assertIn("cpanel_ssl_days=-2;;;0;", said)

    def test_mailboxes(self):
        CPanel.data["Email/list_pops_with_disk"] += [{"email": "m%d@example.com" % n, "_diskused": 80 + n, "_diskquota": 100} for n in range(8)]
        said = self.check(state=1)
        self.assertIn("nearly full mailbox: m7@example.com 87%, m6@example.com 86%, m5@example.com 85%, m4@example.com 84%, m3@example.com 83% and 3 more (!)", said)
        self.assertIn("10 mailboxes", self.check("--ignore", "nobody", "-w", "95", "-c", "99", state=0))
        self.assertIn("2 mailboxes", self.check("--ignore", r"^m\d", state=0))

    def test_a_self_signed_certificate(self):
        CPanel.data["SSL/installed_hosts"].append(certificate("dev.example.com", 300, own=1))
        self.assertIn("self-signed certificate on dev.example.com (!)", self.check(state=1))
        self.check("--ignore", "^dev[.]", state=0)

    def test_no_limits_and_nothing_there(self):
        CPanel.data["ResourceUsage/get_usages"][0]["maximum"] = None
        CPanel.data["Quota/get_quota_info"]["inode_limit"] = 0
        CPanel.data["Email/list_pops_with_disk"] = CPanel.data["SSL/installed_hosts"] = []
        self.assertIn("disk 5 GB, no limit, files 12,535, no limit, bandwidth this month 10% of 200 GB, 0 mailboxes, no SSL certificates", self.check(state=0))

    def test_a_part_the_plan_does_not_have(self):
        CPanel.data["SSL/installed_hosts"] = "You do not have the feature “sslinstall”."
        self.assertIn("ssl: cPanel says \"You do not have the feature “sslinstall”.\" (?), disk", self.check(state=3))
        CPanel.asked[:] = []
        self.check("--only", "disk, files", state=0)
        self.assertEqual(CPanel.asked, ["ResourceUsage/get_usages", "Quota/get_quota_info"])

    def test_the_token(self):
        self.assertIn("turned the username or the API token away (HTTP 403)", self.check(state=3, token="WRONG"))
        self.assertEqual(len(CPanel.asked), 1)   # one refusal is enough: more would look like an attack
        self.assertIn("no API token", self.check(state=3, token=""))
        path = os.path.join(self.folder.name, "token")
        with open(path, "w") as file:
            file.write("TESTTOKEN\n")
        self.check("--token-file", path, state=0, token="")
        self.assertIn("No such file", self.check("--token-file", path + "x", state=3))

    def test_no_server_and_the_wrong_server(self):
        self.assertIn("no answer from localhost", self.check(state=3, host="localhost:1"))
        self.assertIn("certificate was not accepted", self.check(state=3, trust=False))

    def test_wrong_options(self):
        self.assertIn("does not know dsk", self.check("--only", "dsk", state=3))
        self.assertIn("--ignore", self.check("--ignore", "(", state=3))
        self.assertIn("check_cpanel 1", self.check("--version", state=0))


if __name__ == "__main__":
    unittest.main()
