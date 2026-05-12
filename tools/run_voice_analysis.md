# Voice Analysis Orchestration

This workflow starts after exporting an opt-in local JSONL corpus from `tools/export_message_corpus.py`. It keeps sanitized outgoing message text on disk, partitions the corpus into small local files, assigns independent analysis roles, and merges only synthesized findings into a final voice guide.

## Privacy Boundary

- Use local files only. Do not paste raw JSONL into hosted tools, issue trackers, PR comments, chat apps, or remote agent sessions.
- Keep exported corpora under `./tmp/voice/`, which should remain uncommitted.
- Give subagents bucket files with the minimum fields they need: `timestamp` and sanitized `text`.
- Ask agents to return patterns, examples rewritten in abstract form, and cautions. Avoid copying long verbatim messages into the final guide.
- Delete intermediate buckets after the guide is accepted if they are no longer needed.

## Current Blocker

If macOS Full Disk Access is missing for the terminal running the exporter, corpus export can fail when reading `~/Library/Messages/chat.db`. Grant Full Disk Access to the terminal app or Codex host, then rerun the export. Until that permission is available, continue only with an already exported JSONL fixture.

## 1. Export A Local Corpus

Create a working directory and export sanitized outgoing messages:

```sh
mkdir -p ./tmp/voice
python3 tools/export_message_corpus.py \
  --days 365 \
  --limit 10000 \
  --min-chars 8 \
  --output ./tmp/voice/outgoing.jsonl
```

Each JSONL record contains only `timestamp` and redacted `text`. It does not include chat IDs, handles, recipients, or inbound messages.

## 2. Split Into Buckets

Create recent, short, long, and questions buckets. These buckets intentionally overlap so agents can study the same voice from different angles.

```sh
python3 - <<'PY'
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

src = Path("./tmp/voice/outgoing.jsonl")
outdir = Path("./tmp/voice/buckets")
outdir.mkdir(parents=True, exist_ok=True)

cutoff = datetime.now(timezone.utc) - timedelta(days=90)
handles = {
    "recent": (outdir / "recent.jsonl").open("w"),
    "short": (outdir / "short.jsonl").open("w"),
    "long": (outdir / "long.jsonl").open("w"),
    "questions": (outdir / "questions.jsonl").open("w"),
}

def parse_date(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

try:
    with src.open() as inp:
        for line in inp:
            item = json.loads(line)
            text = item["text"]
            words = text.split()
            created = parse_date(item.get("timestamp"))
            payload = json.dumps(item, ensure_ascii=False) + "\n"

            if created and created >= cutoff:
                handles["recent"].write(payload)
            if len(words) <= 8:
                handles["short"].write(payload)
            if len(words) >= 40:
                handles["long"].write(payload)
            if "?" in text:
                handles["questions"].write(payload)
finally:
    for handle in handles.values():
        handle.close()
PY
```

Check bucket sizes before dispatch:

```sh
wc -l ./tmp/voice/buckets/*.jsonl
```

## 3. Assign Local Analysis Roles

Run subagents locally and give each one only its bucket path plus the role prompt. Each agent should write a markdown report under `./tmp/voice/findings/`.

```sh
mkdir -p ./tmp/voice/findings
```

Suggested assignments:

- `recent.jsonl` -> recency analyst: identify current phrasing, energy level, sign-offs, emoji/punctuation habits, and themes that differ from older writing.
- `short.jsonl` -> brevity analyst: identify one-liners, acknowledgements, softeners, reaction style, casual confirmations, and how the user says no or yes quickly.
- `long.jsonl` -> structure analyst: identify argument shape, paragraph rhythm, caveats, examples, transitions, and how the user handles nuance.
- `recent.jsonl` plus `questions.jsonl` -> conversational analyst: identify likely turn-taking signals, repair moves, warmth, directness, and follow-up behavior from outgoing text only.
- `questions.jsonl` -> curiosity analyst: identify question framing, information-seeking style, implied preferences, and how the user asks for help.

Use a role prompt like this, substituting the bucket path and output path:

```text
Read only the local JSONL file at ./tmp/voice/buckets/recent.jsonl.
Analyze outgoing message voice patterns for the assigned role.
Do not quote long raw messages. Use short abstracted examples or invented composites.
Write findings to ./tmp/voice/findings/recent.md with:
- stable traits
- variable traits
- do / avoid guidance
- 5-10 reusable phrasing patterns
- confidence notes and gaps
```

## 4. Merge Findings Into A Voice Guide

After all role reports exist, run a final local synthesis pass:

```sh
ls ./tmp/voice/findings/*.md
```

Final synthesizer prompt:

```text
Read the markdown reports in ./tmp/voice/findings/.
Merge them into ./tmp/voice/voice_guide.md.
Do not include raw private messages.
Resolve contradictions by favoring recent findings, then question framing, then long-form structure.
Produce:
- voice summary
- tone range
- phrasing patterns
- conversation moves
- question style
- long-form structure
- do / avoid checklist
- examples as invented composites only
- uncertainty notes
```

Optionally create a compact version for downstream agents:

```sh
python3 - <<'PY'
from pathlib import Path

guide = Path("./tmp/voice/voice_guide.md").read_text()
compact = "\n".join(line.rstrip() for line in guide.splitlines() if line.strip())
Path("./tmp/voice/voice_guide.compact.md").write_text(compact + "\n")
PY
```

## 5. Cleanup

Keep only the guide if the raw corpus is no longer needed:

```sh
mkdir -p ./tmp/voice/final
cp ./tmp/voice/voice_guide.md ./tmp/voice/final/voice_guide.md
cp ./tmp/voice/voice_guide.compact.md ./tmp/voice/final/voice_guide.compact.md
rm -f ./tmp/voice/*.jsonl ./tmp/voice/buckets/*.jsonl ./tmp/voice/findings/*.md
```
