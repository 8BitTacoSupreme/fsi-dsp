#!/usr/bin/env bash
# PreToolUse hook (Bash): the destructive terraform/docker commands that .claude/settings.json
# denies, in the spellings its prefix rules miss. Tested 2026-12-17 (hard-rules audit §0):
# `terraform -chdir=<dir> destroy` actually ran past `Bash(terraform destroy *)`, and
# `docker container rm` / `docker image rm` got past `Bash(docker rm *)` / `Bash(docker rmi *)`.
# This hook parses the command (quotes, `cd`, `$(...)`, `sh -c`, `eval`, global options such
# as -chdir=, --context, -H) and refuses:
#   - terraform apply | destroy | import
#   - docker rm | rmi, docker container rm|remove, docker image rm|remove
#   - package installs: pip/pip3/pipX.Y install, python[X.Y] -m pip install, uv pip install,
#     pipx install. Allowed only when the hook input's agent_type is gsd-phase-researcher: GSD's
#     phase researcher runs `pip install slopcheck` for its package-legitimacy gate
#     (agents/gsd-phase-researcher.md). agent_type is set for a subagent's tool calls and absent in
#     the main session (live probe 2026-12-18), so a settings.json deny can't express this.
# It catches habits, not intent: a script or Makefile that runs these still gets through.
#
# Exit codes (Claude Code hook contract): 0 = allow, 2 = block (stderr goes to Claude).
# A broken hook also exits 2 (fails closed), labelled HOOK BROKEN.
set -euo pipefail

broken() { echo "HOOK BROKEN (bash-guard): $1 — failing closed" >&2; exit 2; }

command -v jq >/dev/null 2>&1 || broken "jq not found"
command -v python3 >/dev/null 2>&1 || broken "python3 not found"
input=$(cat) || broken "could not read stdin"
[ -n "$input" ] || broken "empty hook input"
cmd=$(printf '%s' "$input" | jq -er '.tool_input.command | strings') || broken "no tool_input.command in hook input"
cwd=$(printf '%s' "$input" | jq -r '.cwd // empty') || broken "could not parse hook input"
agent=$(printf '%s' "$input" | jq -r '.agent_type // empty') || broken "could not parse hook input"

rc=0
GUARD_CMD="$cmd" GUARD_CWD="${cwd:-$PWD}" GUARD_AGENT="$agent" python3 -I - <<'PY' || rc=$?
import os, re, shlex, sys

CMD = os.environ["GUARD_CMD"]
HOOK_CWD = os.environ["GUARD_CWD"]
AGENT = os.environ["GUARD_AGENT"]


class Block(Exception):
    pass


def block(msg):
    raise Block(msg)


SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
PUNCT = set(";&|()<>\n")


def is_punct(t):
    return t != "" and all(c in PUNCT for c in t)


def tokenize(s):
    try:
        lx = shlex.shlex(s, posix=True, punctuation_chars=";&|()<>\n")
        lx.whitespace = " \t\r"
        lx.whitespace_split = True
        lx.commenters = ""
        return list(lx)
    except ValueError:
        # Unbalanced quotes: fall back to a quote-blind split, so the words stay visible.
        s2 = re.sub(r"(&&|\|\||[;&|()\n])", r" \1 ", s.replace("'", " ").replace('"', " "))
        return [t for t in re.split(r"[ \t\r]+", s2) if t]


def strip_heredocs(s):
    """Drop heredoc bodies (data), except bodies fed to a shell. Only an unquoted << counts."""
    out, bodies, pending = [], [], []
    for line in s.split("\n"):
        if pending:
            delim, tabs, feeds, buf = pending[0]
            if (line.lstrip("\t") if tabs else line) == delim:
                pending.pop(0)
                if feeds:
                    bodies.append("\n".join(buf))
            else:
                buf.append(line)
            continue
        out.append(line)
        toks = tokenize(line)
        for i, t in enumerate(toks):
            if t == "<<" and i + 1 < len(toks) and not is_punct(toks[i + 1]):
                delim, tabs = toks[i + 1], False
                if delim.startswith("-"):
                    delim, tabs = delim[1:], True
                start = max([j for j in range(i) if is_punct(toks[j])] + [-1]) + 1
                words = [w for w in toks[start:i] if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w)]
                feeds = bool(words) and os.path.basename(words[0]) in SHELLS
                pending.append((delim, tabs, feeds, []))
    return "\n".join(out), bodies


def parse(s, depth=0):
    """Split command text into simple commands (argv lists), following $(...), `...`, sh -c, eval."""
    if depth > 5:
        block("the command nests too deeply to check; split it into simpler commands")
    text, bodies = strip_heredocs(s)
    toks = tokenize(text)
    segs, cur = [], []
    for m in re.finditer(r"`([^`]*)`", text):
        segs.extend(parse(m.group(1), depth + 1))

    def flush():
        argv = list(cur)
        while argv and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argv[0]):
            argv.pop(0)
        segs.append(argv)
        for k, a in enumerate(argv):
            base = os.path.basename(a)
            if base in SHELLS:
                for j in range(k + 1, len(argv)):
                    o = argv[j]
                    if not o.startswith("-"):
                        break
                    if "c" in o[1:] and not o.startswith("--") and j + 1 < len(argv):
                        segs.extend(parse(argv[j + 1], depth + 1))
                        break
            if base == "eval":
                segs.extend(parse(" ".join(argv[k + 1:]), depth + 1))
        del cur[:]

    i = 0
    while i < len(toks):
        t = toks[i]
        if is_punct(t):
            if "<" in t or ">" in t:
                if cur and cur[-1].isdigit():
                    cur.pop()
                i += 2 if i + 1 < len(toks) and not is_punct(toks[i + 1]) else 1
                continue
            if t.startswith("(") and cur and cur[-1].endswith("$"):
                level, j, inner = t.count("(") - t.count(")"), i + 1, []
                while j < len(toks) and level > 0:
                    if is_punct(toks[j]):
                        level += toks[j].count("(") - toks[j].count(")")
                        if level <= 0:
                            break
                    inner.append(toks[j])
                    j += 1
                segs.extend(parse(" ".join(inner), depth + 1))
                cur[-1] = cur[-1][:-1] + "$(...)"
                i = j + 1
                continue
            flush()
            i += 1
            continue
        if t.startswith("#") and not cur:
            while i < len(toks) and "\n" not in toks[i]:
                i += 1
            continue
        for inner in re.findall(r"\$\(([^()]*)\)", t):
            segs.extend(parse(inner, depth + 1))
        cur.append(t)
        i += 1
    flush()
    for body in bodies:
        segs.extend(parse(body, depth + 1))
    return segs


WHY = (" is denied in this repo's .claude/settings.json (destructive). Ask the user to run it; "
       "don't reach it through another spelling.")
DOCKER_GLOBAL_ARG = {"--config", "-c", "--context", "-H", "--host", "-l", "--log-level",
                     "--tlscacert", "--tlscert", "--tlskey"}
PIP = re.compile(r"^pip[0-9.]*$")
PYTHON = re.compile(r"^python[0-9.]*$")
INSTALLER_AGENT = "gsd-phase-researcher"
PIP_WHY = (" installs packages. In this repo only GSD's phase researcher may (its slopcheck gate, "
           "agents/gsd-phase-researcher.md). Ask the user to install it.")


def first_word(args):
    return next((x for x in args if not x.startswith("-")), None)


def check_install(base, rest):
    """Block a package install, unless the caller is the phase researcher."""
    if AGENT == INSTALLER_AGENT:
        return
    if (PIP.match(base) or base == "pipx") and first_word(rest) == "install":
        block("`" + base + " install`" + PIP_WHY)
    if base == "uv" and [x for x in rest if not x.startswith("-")][:2] == ["pip", "install"]:
        block("`uv pip install`" + PIP_WHY)
    if PYTHON.match(base):
        for j, x in enumerate(rest):
            if x == "-m" or (x.startswith("-m") and len(x) > 2):
                mod, after = (rest[j + 1] if j + 1 < len(rest) else "", rest[j + 2:]) if x == "-m" else (x[2:], rest[j + 1:])
                if PIP.match(mod) and first_word(after) == "install":
                    block("`" + base + " -m " + mod + " install`" + PIP_WHY)
                return
            if not x.startswith("-"):
                return  # python <script> ... or -c <code>: not pip


def check(argv):
    for k, a in enumerate(argv):
        base = os.path.basename(a)
        if PIP.match(base) or PYTHON.match(base) or base in ("pipx", "uv"):
            check_install(base, argv[k + 1:])
            return
        if base == "terraform":
            sub = next((x for x in argv[k + 1:] if not x.startswith("-")), None)
            if sub in ("apply", "destroy", "import"):
                block("`terraform " + sub + "`" + WHY)
            return
        if base == "docker":
            rest, j = argv[k + 1:], 0
            words = []
            while j < len(rest):
                x = rest[j]
                if x in DOCKER_GLOBAL_ARG and not words:
                    j += 2
                    continue
                if x.startswith("-"):
                    j += 1
                    continue
                words.append(x)
                j += 1
                if len(words) == 2:
                    break
            if words[:1] and words[0] in ("rm", "rmi"):
                block("`docker " + words[0] + "`" + WHY)
            if len(words) == 2 and words[0] in ("container", "image") and words[1] in ("rm", "remove"):
                block("`docker " + " ".join(words) + "` (the same as docker rm/rmi)" + WHY)
            return


try:
    for argv in parse(CMD):
        check(argv)
except Block as e:
    print("BLOCKED (bash-guard): " + str(e), file=sys.stderr)
    sys.exit(2)
sys.exit(0)
PY
case $rc in
  0) exit 0 ;;
  2) exit 2 ;;
  *) broken "analyzer exited $rc" ;;
esac
