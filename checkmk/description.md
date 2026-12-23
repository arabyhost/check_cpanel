Watches one cPanel hosting account through cPanel's own API. No root, no WHM, no SSH and nothing to install on the server, so it works with shared hosting from any company that runs cPanel.

## What it checks

- **Disk space**, **number of files** and **bandwidth this month**, as a share of the plan's limits.
- **Mailboxes** that are nearly full, by name.
- **SSL certificates** that end soon, have ended or are self-signed, by domain.

All of it is one service with graphs for each figure. The levels are yours to set, each part can be switched off, and domains or mailboxes can be left out by pattern.

## Requirements

- Checkmk 2.3, 2.4 or 2.5. Every change is tested on a running site of each.
- An API token of the cPanel account, made under *Security, Manage API Tokens*. It is kept in Checkmk's password store and never appears on a command line.
- The site must be able to open port 2083 of the server.

## Setup

1. Install and enable the package.
2. Add the rule **cPanel hosting account**, found under *Setup, Services, HTTP, TCP, Email, ..., Applications*, with the server's name, the cPanel username and the token.
3. Activate the changes.

The check only reads. The same plug-in runs in Icinga, Nagios and Naemon.

Guide: https://arabyhost.com/en/guides/monitor-cpanel-account/

Source and tests: https://github.com/arabyhost/check_cpanel

License: GPL v2
