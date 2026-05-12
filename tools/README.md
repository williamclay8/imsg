# Tools

## Export outgoing message corpus

`export_message_corpus.py` reads `~/Library/Messages/chat.db` with a read-only
SQLite connection and writes sanitized JSONL for style analysis. The output only
contains `timestamp` and redacted `text`; it does not include chat IDs, handles,
recipients, or other conversation identifiers.

The terminal or runner must have Full Disk Access in macOS System Settings.

```bash
python3 tools/export_message_corpus.py --days 365 --limit 5000 --output corpus.jsonl
```

Useful options:

- `--days N` limits the export to recent messages.
- `--limit N` caps the number of source messages scanned, newest first.
- `--min-chars N` skips short messages after redaction. The default is `8`.
- `--output PATH` chooses the JSONL destination.
