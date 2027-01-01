# Verification on 1 January 2027

8 unittest methods passed on CPython 3.12.16 using an installed wheel
in a fresh virtual environment with isolated imports. All 8 also passed
from source on CPython 3.13.5. The packaged CLI was invoked outside the
source directory. Its example exit codes and rejection of invalid input
were checked. See tests/test_cli.py for the automated cases.

The suite compares 350 seeded histories against direct enumeration of
route packings, including the effect of removing each group and report.
It also checks forced rerouting, tampered proofs, ordering independence,
expiry, invalid histories and a 4,096-report chain.

No external intelligence feeds were used. Have reviewers agree on the
origin groups and acceptable relay semantics before relying on a count.

## Repeat locally

From the extracted directory on Linux, using the included wheel, run

```sh
(cd dist && sha256sum -c SHA256SUMS)
python3 -m venv .check
.check/bin/python -I -m pip install --no-index --no-deps dist/*.whl
.check/bin/python -I -m unittest discover -s tests -v
```

The workflow YAML was parsed locally. GitHub-hosted automation, Python
3.11, third-party security review and operation at production load were
not verified. No external account, network service or API key is needed
to reproduce the local tests. The wheel digest is an integrity check.
Authenticate the release through a trusted channel before deployment.

Wheel SHA-256

```
3208316fb84dcd1161028fa2129c8b00c481a9a793084158d7a7c60b00bffbf9
```
