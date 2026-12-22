# Security Policy

## Supported versions

Only the latest release of parsedatetime receives security fixes. If a
vulnerability affects an older release and a fix is practical, it may be
backported on a best-effort basis.

## Reporting a vulnerability

Please do not open a public issue or pull request for a security problem.

Report it privately through GitHub:
[Report a vulnerability](https://github.com/bear/parsedatetime/security/advisories/new)
(the **Security** tab, then **Report a vulnerability**).

Helpful details: the affected version(s), a minimal input or script that
reproduces the problem, and the impact you observed (for example timings for a
denial of service).

parsedatetime is maintained by volunteers, so responses are best-effort. We
will acknowledge a report, work on a fix, and publish a GitHub security
advisory once a fixed release is available. Reporters are credited in the
advisory unless they ask not to be.

## Scope notes

parsedatetime parses text supplied by the caller. Applications that pass
untrusted input to `Calendar.parse()`, `Calendar.parseDT()` or `Calendar.nlp()`
should also bound the input size they accept.
