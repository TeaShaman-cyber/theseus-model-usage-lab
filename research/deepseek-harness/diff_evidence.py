"""Head-side provenance from a supervisor-pinned, actually delivered Git diff.

Conservative text-only subset of the native --no-renames unified format.
Unsupported or inconsistent diffs fail closed. No files are opened here.
"""
import re

FILE = re.compile(r"diff --git a/(\S+) b/(\S+)")
HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: .*)?")
META = re.compile(r"(?:index [0-9a-f]+\.\.[0-9a-f]+(?: [0-7]{6})?|(?:new|deleted) file mode [0-7]{6})")


def delivered_diff_lines(sources, diff_path, delivered):
    """Map exact delivered diff-line numbers to verified current source lines.

    The caller must supply the pinned diff identity and immutable head sources.
    This does not certify the old revision or infer that a model read a hunk.
    """
    lines = sources[diff_path].splitlines()
    result = {}
    seen = set()
    i = 0
    while i < len(lines):
        match = FILE.fullmatch(lines[i])
        if not match or match[1] != match[2]:
            raise ValueError("unsupported diff file header")
        path = match[1]
        if path in seen or path == diff_path:
            raise ValueError("ambiguous diff source")
        seen.add(path)
        i += 1
        while i < len(lines) and META.fullmatch(lines[i]):
            i += 1
        if i+1 >= len(lines):
            raise ValueError("missing diff paths")
        before, after = lines[i:i+2]
        if before not in ("--- a/"+path, "--- /dev/null"):
            raise ValueError("unsupported old path")
        deleted = after == "+++ /dev/null"
        if deleted:
            if path in sources or before == "--- /dev/null":
                raise ValueError("deleted path inconsistent with head")
            original = []
        else:
            if after != "+++ b/"+path or path not in sources:
                raise ValueError("unknown diff head path")
            original = sources[path].splitlines()
        i += 2
        previous_end = 0
        hunks = 0
        while i < len(lines) and not lines[i].startswith("diff --git "):
            hunk = HUNK.fullmatch(lines[i])
            if not hunk:
                raise ValueError("unsupported hunk header")
            old_start, old_count, new_start, new_count = (
                int(hunk[1]), int(hunk[2] or "1"),
                int(hunk[3]), int(hunk[4] or "1"))
            if ((old_count and not old_start) or (new_count and not new_start)
                    or (deleted and new_count)
                    or (before == "--- /dev/null" and old_count)
                    or (new_count and new_start <= previous_end)
                    or new_start + max(new_count-1, 0) > len(original)):
                raise ValueError("invalid diff range")
            i += 1
            hunks += 1
            old_used = new_used = 0
            while old_used < old_count or new_used < new_count:
                if i >= len(lines):
                    raise ValueError("incomplete diff hunk")
                text = lines[i]
                mark = text[:1]
                if mark not in (" ", "+", "-"):
                    raise ValueError("unsupported diff hunk line")
                if mark in (" ", "-"):
                    old_used += 1
                if mark in (" ", "+"):
                    n = new_start + new_used
                    if not 1 <= n <= len(original) or text[1:] != original[n-1]:
                        raise ValueError("diff head line mismatch")
                    new_used += 1
                    if i+1 in delivered:
                        result.setdefault(path, set()).add(n)
                if old_used > old_count or new_used > new_count:
                    raise ValueError("diff hunk count mismatch")
                i += 1
                if i < len(lines) and lines[i] == r"\ No newline at end of file":
                    i += 1
            previous_end = max(previous_end, new_start + new_count - 1)
        if not hunks:
            raise ValueError("missing textual diff hunk")
    return result
