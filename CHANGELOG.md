**1.0.0, 23 December 2026**

- Disk space, number of files, bandwidth, mailboxes and SSL certificates of a cPanel account, through cPanel's own API.
- For Icinga, Nagios and Naemon: `check_cpanel`, one Python file.
- For Checkmk 2.3, 2.4 and 2.5: `cpanel_account-1.0.0.mkp`, with a rule, graphs and the password store.

Install the package as the site user:

```
mkp add cpanel_account-1.0.0.mkp
mkp enable cpanel_account 1.0.0
```

Guide: https://arabyhost.com/en/guides/monitor-cpanel-account/
