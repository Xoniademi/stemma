# Security

Treat all identifiers, timings and relationships as potentially identifying.
Do not paste live data into issues, logs or examples. Reproduce defects with
synthetic records. Report security issues privately to the repository owner
using GitHub private vulnerability reporting where enabled. Otherwise request
a private contact without posting details. Before publishing a fork, enable
private reporting and assign a maintainer to triage it.

The implementation assumes an authenticated source, accurate input and a
trusted policy owner. It cannot establish those facts. Validate changes to
upstream schemas on a staging corpus. See OPERATIONS.md for isolation,
release controls and rollback. Tests are regression checks, not certification.
