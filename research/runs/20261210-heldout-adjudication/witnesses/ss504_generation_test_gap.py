#!/usr/bin/env python3
import argparse
import hashlib
import json
import pathlib

parser = argparse.ArgumentParser()
parser.add_argument("checkout", type=pathlib.Path)
args = parser.parse_args()
source_text = (args.checkout / "session_search/maxsim_manifest.py").read_text()
assert '_digest(source_identity) == source["generation"]' in source_text
assert "_generation_id(source) == generation" in source_text

SCHEMA = "theseus.session-search-maxsim-encoded-roster.v1"
SOURCE_SCHEMA = "theseus.session-search-semantic-generation.v1"
RECIPE = "deepvk/USER2-small@23f65b34cf7632032061f5cc66c14714e6d4cee4:fp32:512:mean:l2:v1"
WINDOW_RECIPE = RECIPE.removesuffix(":v1") + ":full-windows:overlap32:v1"
CURRENTNESS = "UNKNOWN_WITHOUT_SOURCE_WATERMARK"

def digest(value):
    raw = json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()
    return hashlib.sha256(raw).hexdigest()

def outer(source):
    return digest({"schema": SCHEMA, "recipe": WINDOW_RECIPE, "source": source})

def identity(source):
    return {
        k: source[k]
        for k in (
            "schema",
            "recipe",
            "accepted_set_sha256",
            "occurrence_sha256",
            "content_sha256",
            "occurrences",
            "distinct",
        )
    }

key = "1" * 64
source = {
    "schema": SOURCE_SCHEMA,
    "status": "CAPTURED",
    "recipe": RECIPE,
    "generation": None,
    "accepted_set_sha256": "2" * 64,
    "occurrence_sha256": "3" * 64,
    "content_sha256": digest([key]),
    "occurrences": 1,
    "distinct": 1,
    "verification_level": "projection_consistency",
    "currentness": CURRENTNESS,
}
source["generation"] = digest(identity(source))
old_outer = outer(source)

existing = json.loads(json.dumps(source))
existing["content_sha256"] = "0" * 64
assert digest(identity(existing)) != existing["generation"]
assert outer(existing) != old_outer

isolated = json.loads(json.dumps(source))
isolated["generation"] = "0" * 64
new_outer = outer(isolated)
assert digest(identity(isolated)) != isolated["generation"]
assert outer(isolated) == new_outer

print("SS504_EXISTING_TEST_MUTANT_REJECTS=true")
print("SS504_ISOLATED_MUTANT_OUTER_PASSES=true")
print("SS504_TEST_GAP_CONFIRMED")
