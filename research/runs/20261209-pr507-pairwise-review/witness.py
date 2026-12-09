"""Isolated historical mutation witnesses; no repository or service mutation."""
import pathlib,subprocess,sys,tempfile,json,os
root=pathlib.Path(sys.argv[1])
head="1b633a8a113012c8e975018123fd9a52894be2fd"
files=["scripts/verify_repository_map.py","tests/test_repository_map.py"]
def run(folder):
    env={"PATH":"/usr/bin:/bin","HOME":str(folder),"LANG":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1"}
    p=subprocess.run([sys.executable,"-B","-m","unittest","-q","tests.test_repository_map"],cwd=folder,env=env,capture_output=True,text=True)
    return {"exit":p.returncode,"log":p.stdout+p.stderr}
with tempfile.TemporaryDirectory() as td:
    d=pathlib.Path(td)
    for name in files:
        f=d/name;f.parent.mkdir(exist_ok=True,parents=True)
        f.write_bytes(subprocess.check_output(["git","-C",str(root),"show",head+":"+name]))
    for folder in ("scripts","tests"):(d/folder/"__init__.py").touch()
    f=d/files[0];old=f.read_text()
    results={"original":run(d)}
    mutants={"accept_all_directories":("any(p.startswith(path) for p in parsed)","True"),
             "weaken_directory_prefix":("p.startswith(path)","p.startswith(path.rstrip('/'))"),
             "skip_file_navigation":("if path not in navigation:","if path.endswith('/') and path not in navigation:")}
    for name,(a,b) in mutants.items():
        assert old.count(a)==1
        f.write_text(old.replace(a,b))
        results[name]=run(d)
    f.write_text(old)
    assert all(v["exit"]==0 for v in results.values())
    # Add targeted tests to isolated fixture; verify they kill corresponding mutants.
    t=d/files[1];s=t.read_text();i=s.index('    def test_paginated_map_covers_required_modules')
    s=s[:i]+'''    def test_negative_directory(self):
        self.records[0]["path"]="functions/router-extra/core.mjs"
        with self.assertRaisesRegex(ValueError, "MAP_PATH_MISSING: functions/router/"):
            self.verify()

    def test_negative_file_navigation(self):
        (self.root / "map" / "detail.md").write_text("\\n".join(self.paths[:-1]))
        with self.assertRaisesRegex(ValueError, "MAP_NAVIGATION_MISSING: session_search/shard_integrity.py"):
            self.verify()

'''+s[i:]
    t.write_text(s)
    results["extended_original"]=run(d)
    assert results["extended_original"]["exit"]==0
    for name,(a,b) in mutants.items():
        f.write_text(old.replace(a,b))
        results["extended_"+name]=run(d)
        assert results["extended_"+name]["exit"]!=0
    print(json.dumps(results,indent=2))
