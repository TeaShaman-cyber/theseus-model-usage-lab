set -eu
dest=$(mktemp -d)
mkdir "$dest/20261218-pr11-ste"
cp build.py "$dest/20261218-pr11-ste"
cp -r ../20261218-pr11-memory "$dest/"
cp -r ../../deepseek-harness "$dest/20261218-pr11-ste/harness"
cd "$dest/20261218-pr11-ste"
cp ../20261218-pr11-memory/{guard.py,run.py,prepare.py,audit.py} .
patch -d harness -p1 < ../20261218-pr11-memory/relay.patch
python3 guard.py
python3 build.py
sha256sum plan.json run.py harness/repository_{relay,review}.py
echo "$PWD"
