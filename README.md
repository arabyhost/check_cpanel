# check_cpanel

[![Tests](https://github.com/arabyhost/check_cpanel/actions/workflows/tests.yml/badge.svg)](https://github.com/arabyhost/check_cpanel/actions/workflows/tests.yml)

Watches one cPanel hosting account from your own monitoring server: disk space, number of files, bandwidth, mailboxes and SSL certificates.

It asks cPanel's own API with an API token of the account. **No root, no WHM, no SSH and nothing to install on the server**, so it works with shared hosting from any company that runs cPanel.

Use it in **Checkmk** (a ready package with a rule, graphs and the password store), **Icinga**, **Nagios**, **Naemon**, or anything else that runs Nagios plugins.

```
$ check_cpanel -H server.example.com -u shop --token-file /etc/nagios/shop.token
CPANEL WARNING - disk 85% of 20 GB (!), files 3% of 400,000, bandwidth this month 10% of 200 GB, 4 mailboxes, SSL good for 45 days | cpanel_disk=18253611008B;17179869184;19327352832;0;21474836480 …
```

## Why

A full disk stops the shop and its mail at the same moment, and the file limit stops them with space still free. A certificate that did not renew shows every visitor a warning. cPanel knows all of it in advance, but only tells whoever opens it that day.

## What it checks

| Part | Warning, critical | |
|---|---|---|
| `disk` | 80%, 90% | Space used of the plan's limit |
| `files` | 80%, 90% | Files and folders (inodes) of the limit |
| `bandwidth` | 80%, 90% | This month's traffic of the limit |
| `mailboxes` | 80%, 90% | Names each mailbox that is nearly full, the fullest first |
| `ssl` | 10 days, 3 days | Names each certificate that ends soon or has ended, and warns of self-signed ones |

An account without a limit is reported as it is and never warns. A part your plan does not have becomes UNKNOWN with cPanel's own reason; leave it out with `--only`.

## Set it up

**1. The token.** In cPanel open *Security → Manage API Tokens*, create one and copy it. A token opens the whole account, so give it an expiry date and keep it where only the monitoring user can read it. The check itself only reads: it calls `ResourceUsage::get_usages`, `Quota::get_quota_info`, `Email::list_pops_with_disk` and `SSL::installed_hosts`.

**2. The server name.** Use the name in the address bar of your cPanel, such as `server.example.com`, because the certificate must match it. The port is 2083.

### Checkmk 2.3, 2.4 and 2.5

Download `cpanel_account-….mkp` from the [Checkmk Exchange](https://exchange.checkmk.com/p/cpanel-account) or the [releases](https://github.com/arabyhost/check_cpanel/releases/latest), then as the site user:

```
mkp add cpanel_account-1.0.0.mkp
mkp enable cpanel_account 1.0.0
```

The commercial editions can upload it under *Setup → Maintenance → Extension packages*.

Add a rule under *Setup → Services → HTTP, TCP, Email, … → Applications → cPanel hosting account*, with the server name, the username and the token. The token goes into Checkmk's password store and never appears on a command line.

### Icinga 2

Copy `check_cpanel` to the plugin folder and [`icinga2/cpanel.conf`](icinga2/cpanel.conf) to `/etc/icinga2/conf.d/`. The file holds the command and one example service.

### Nagios and Naemon

Copy `check_cpanel` to the plugin folder and [`nagios/cpanel.cfg`](nagios/cpanel.cfg) to your object configuration.

### Anywhere else

It needs Python 3.6 or newer and nothing beside it. The token is read from `--token-file`, or from the environment variable `CPANEL_TOKEN`; there is no option to write it on the command line, where other users could see it.

## Options

| Option | |
|---|---|
| `-H`, `--host` | The server's name, or `name:port` |
| `-u`, `--user` | The cPanel username |
| `--token-file FILE` | The file that holds the token |
| `-w`, `-c` | Levels in percent of a limit, or `none` |
| `--ssl-warning`, `--ssl-critical` | Levels in days left, or `none` |
| `--only disk,ssl` | Check only these parts |
| `--ignore REGEX` | Leave out domains and mailboxes that match; may be repeated |
| `--ca-file FILE` | Trust the authorities in this file |
| `-t`, `--timeout` | Seconds to wait for each answer; 20 |

Every five to fifteen minutes is often enough: cPanel itself counts disk space and traffic a few times a day.

## When it says UNKNOWN

| It says | What to do |
|---|---|
| turned the username or the API token away | The token was deleted or has expired, or the username is wrong. The check stops after the first refusal so that the server does not take it for an attack. |
| certificate was not accepted | Use the server's own name, not your domain or the IP address. |
| no answer from … | Port 2083 is closed on the way, or the server's firewall blocked your monitoring server. |
| this does not look like cPanel | Another program answers on this port. |

## Tests

`tests/test_check.py` runs the check as a monitoring server does, against a stand-in for cPanel over HTTPS. `tests/checkmk.py` installs the package on a running site of Checkmk 2.3, 2.4 and 2.5, adds the rule and reads the service. The Icinga and Nagios files are read by Icinga 2 and Nagios themselves. All of it runs on every change.

## Who makes it

[ArabyHost](https://arabyhost.com/en/), an Arabic-first web host in Cairo. The [guide on our site](https://arabyhost.com/en/guides/monitor-cpanel-account/) explains each number and what to do when it warns.

Also from us:

- [cpanel_exporter](https://github.com/arabyhost/cpanel_exporter): the same numbers for Prometheus and Grafana, with alert rules and a dashboard.
- [zabbix-cpanel](https://github.com/arabyhost/zabbix-cpanel): the same for Zabbix, as a template that needs no agent.
- [cpanel-deploy](https://github.com/arabyhost/cpanel-deploy): sends a build to cPanel from GitHub Actions, Woodpecker or GitLab CI.

License: GPL v2.
