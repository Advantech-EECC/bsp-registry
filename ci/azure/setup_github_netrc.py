#!/usr/bin/env python3
"""Give the build access to private GitHub and Azure Repos repositories.

usage: setup_github_netrc.py <netrc-file>

Some presets use layers from private GitHub repositories (e.g. the OTA
features use Advantech-EECC/meta-modular-bsp-ota). When the secret pipeline
variable GITHUB_FETCH_TOKEN is set (mapped into this step's environment), a
netrc entry with that token for github.com is written to <netrc-file> (mode
0600) and NETRC_FILE is exported to the following steps.

With "Fetch layers from pre-production repositories" the pipeline maps its
System.AccessToken to AZURE_DEVOPS_FETCH_TOKEN, and an entry for
dev.azure.com is added, so the pre-production layers (Azure Repos, over
HTTPS) can be fetched too. The project's Build Service identity needs Read
on those repositories.

kas-container mounts NETRC_FILE into the build container and kas installs it
as ~/.netrc of the build, so both the kas layer checkout and BitBake's git
fetcher authenticate with it. The token never appears in a repository URL,
so it does not end up in logs, git mirrors in DL_DIR or build artifacts.

Use a read-only GitHub token: a fine-grained personal access token (or GitHub
App installation token) with "Contents: read" on the private repositories only.

Without any token nothing is written: public presets build as before,
presets with private repositories fail to fetch them.
"""

import os
import sys

TOKEN_VAR = "GITHUB_FETCH_TOKEN"
HOST = "github.com"
# Any user name works with a PAT; GitHub App tokens require this one.
LOGIN = "x-access-token"

AZURE_TOKEN_VAR = "AZURE_DEVOPS_FETCH_TOKEN"
AZURE_HOST = "dev.azure.com"
# Azure DevOps ignores the user name for token (basic) authentication.
AZURE_LOGIN = "azure-pipelines"


def token_from(env, var):
    """The token in *env[var]*, or "" when unset, blank or an unresolved $(...) macro.

    Azure Pipelines passes the macro text literally when the variable is not
    defined, e.g. "$(GITHUB_FETCH_TOKEN)".
    """
    token = (env.get(var) or "").strip()
    if token.startswith("$("):
        return ""
    return token


def github_token(env):
    """The GitHub token from *env* (see token_from)."""
    return token_from(env, TOKEN_VAR)


def netrc_entry(host, login, token, var):
    """netrc entry authenticating *token* for *host*."""
    if any(c.isspace() for c in token):
        raise ValueError(f"{var} must not contain whitespace")
    return f"machine {host}\nlogin {login}\npassword {token}\n"


def netrc_text(token):
    """netrc entry authenticating *token* for github.com."""
    return netrc_entry(HOST, LOGIN, token, TOKEN_VAR)


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    netrc_file = os.path.abspath(argv[1])
    github = github_token(os.environ)
    azure = token_from(os.environ, AZURE_TOKEN_VAR)
    if not github:
        print(f"{TOKEN_VAR} is not set: private GitHub repositories cannot be fetched "
              "(public presets are not affected).")
    if not github and not azure:
        return 0
    try:
        text = netrc_text(github) if github else ""
        if azure:
            text += netrc_entry(AZURE_HOST, AZURE_LOGIN, azure, AZURE_TOKEN_VAR)
    except ValueError as e:
        print(f"##vso[task.logissue type=error]{e}")
        return 1

    os.makedirs(os.path.dirname(netrc_file), exist_ok=True)
    fd = os.open(netrc_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(netrc_file, 0o600)  # also when the file already existed

    hosts = [h for h, t in ((HOST, github), (AZURE_HOST, azure)) if t]
    print(f"Credentials for {', '.join(hosts)} written to {netrc_file}")
    print(f"##vso[task.setvariable variable=NETRC_FILE]{netrc_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
