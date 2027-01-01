# Operating stemma-cti

The command uses standard input and output. It needs no credentials, network
access, writable state, or service account privileges. Use one process per
trusted job or tenant. A wheel installs the same library the command uses.

## Build and promote

From a clean checkout, use a trusted build image with Python 3.11–3.13,
pip and setuptools 77 or later with wheel support. In a network-isolated
build, provision these from your approved mirror before starting.

```sh
python3 -m unittest discover -s tests -v
python3 -m pip wheel --no-deps --no-build-isolation --no-index -w dist .
(cd dist && sha256sum *.whl > SHA256SUMS)
```

GitHub Actions tests the installed distribution on pushes and pull requests.
A passing v-prefixed tag delivers a wheel and checksum as a workflow artifact.
Protect the tag pattern and review workflow changes. The hosted build uses
the runner's pip and build isolation. Pin your build image and mirror if your
organisation requires reproducible builds. There is no registry publish token.

Transfer the reviewed artifact by a trusted route. Authenticate its digest
separately. A checksum in the same directory only detects accidental damage.
On the worker, in a fresh versioned directory containing dist, run

```sh
(cd dist && sha256sum -c SHA256SUMS)
python3 -m venv runtime
runtime/bin/python -I -m pip install --no-index --no-deps dist/*.whl
runtime/bin/python -I -m stemma_cti --help
```

Run the README example before switching your job to that interpreter.
Keep the previous environment and input revision for rollback. Never mix
versions in one decision. Keep production data out of the checkout.

## Unattended execution

Run with a read-only filesystem, unprivileged UID, no egress and a private
working directory. Use a supervised job with limits on CPU time, memory and
output. For example, on Linux, start with a 512 MiB memory limit and a
60 second job deadline, then size for your measured workload. Use a trusted
executable path and redirect input from an authorised export. Set umask 077.
Only consume complete output after checking exit status. Quarantine invalid
jobs and timeouts, never translate them into approvals. Disable core dumps
and locals capture in exception reporting. Retain aggregate status and elapsed
time separately from the sensitive input and decision documents.

If you embed the package, impose equivalent limits before decoding data.
Keep callers serial per job. JSON on stdin must be UTF-8 without duplicate
keys or non-finite numbers. Unknown fields in the documented local formats
are errors. External protocol frames may include additional fields.
