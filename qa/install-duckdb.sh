#!/bin/sh
# Pin the exact Linux AMD64 CLI used by the governed evidence experiments.
set -eu
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --connect-timeout 10 --max-time 90 \
    https://github.com/duckdb/duckdb/releases/download/v1.5.5/duckdb_cli-linux-amd64.zip -o "$d/duckdb.zip"
printf '%s  %s\n' 08c0ca117111fcede14239d0093792352befdc174218c344d232c13279643d05 "$d/duckdb.zip" | sha256sum -c -
unzip -p "$d/duckdb.zip" duckdb > "$d/duckdb"
printf '%s  %s\n' 3d33b1df037cb049155c393778df7853fafb23e9d49d7c9cacdde4dd67155788 "$d/duckdb" | sha256sum -c -
sudo install -m 0755 "$d/duckdb" /usr/local/bin/duckdb
printf '%s  %s\n' 3d33b1df037cb049155c393778df7853fafb23e9d49d7c9cacdde4dd67155788 /usr/local/bin/duckdb | sha256sum -c -
/usr/local/bin/duckdb --version
