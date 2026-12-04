"""Print one field from the hook JSON on stdin: _field.py tool_input.file_path

Writes raw bytes so Windows Python does not append \r\n (which would break shell `case` matching).
"""
import json
import sys

try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)
for key in sys.argv[1].split("."):
    data = data.get(key, "") if isinstance(data, dict) else ""
sys.stdout.buffer.write((data if isinstance(data, str) else "").encode("utf-8"))
