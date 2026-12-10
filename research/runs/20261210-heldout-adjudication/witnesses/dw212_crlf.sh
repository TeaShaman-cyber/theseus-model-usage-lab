#!/bin/sh
set -eu
repo=$1
base=556b6cd2869ae4c7ec03432f9710585ff08f6309
head=949425a7b75762ab915024da41a15c7d422da120
p1=research/runs/20261204-native-observation-packet/packet.json
p2=research/runs/20261204-native-property-lookup/report.json
e1=3bcfff9b37892cfeba7b6665eabe0b51346bf9d94c5811375bfe8a9a9e54508a
e2=b97997dfb4640795f099d3f99a8f7a5d00d00a590d0348d7761ff4f24a201c0e

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git clone -q --no-checkout "$repo" "$tmp/w"
git -C "$tmp/w" config core.autocrlf true

git -C "$tmp/w" checkout -q "$base" -- "$p1" "$p2"
b1=$(sha256sum "$tmp/w/$p1" | cut -d' ' -f1)
b2=$(sha256sum "$tmp/w/$p2" | cut -d' ' -f1)
[ "$b1" != "$e1" ]
[ "$b2" != "$e2" ]

git -C "$tmp/w" checkout -q "$head" -- .gitattributes
git -C "$tmp/w" reset -q --mixed "$head"
a1=$(sha256sum "$tmp/w/$p1" | cut -d' ' -f1)
a2=$(sha256sum "$tmp/w/$p2" | cut -d' ' -f1)
[ "$a1" = "$b1" ]
[ "$a2" = "$b2" ]

git -C "$tmp/w" restore --source="$head" --worktree -- "$p1" "$p2"
r1=$(sha256sum "$tmp/w/$p1" | cut -d' ' -f1)
r2=$(sha256sum "$tmp/w/$p2" | cut -d' ' -f1)
[ "$r1" = "$e1" ]
[ "$r2" = "$e2" ]

echo DW212_CRLF_STALE_WORKTREE_CONFIRMED
