import argparse
import json
import socket
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("command", nargs="?", default="execute_code")
parser.add_argument("--code-file", type=Path)
parser.add_argument("--timeout", type=float, default=20)
args = parser.parse_args()
params = {}
if args.code_file is not None:
    params["code"] = args.code_file.read_text(encoding="utf-8-sig")
request = json.dumps({"type": args.command, "params": params}).encode()
with socket.create_connection(("127.0.0.1", 9876), timeout=5) as connection:
    connection.settimeout(args.timeout)
    connection.sendall(request)
    response = bytearray()
    while chunk := connection.recv(65536):
        response.extend(chunk)
        try:
            payload = json.loads(response)
            break
        except (json.JSONDecodeError, UnicodeDecodeError):
            pass
    else:
        raise SystemExit("Blender MCP disconnected before returning JSON")
result = payload.get("result", {})
if args.command == "execute_code" and payload.get("status") == "success":
    print(result.get("result", ""))
else:
    print(json.dumps(payload, ensure_ascii=True))
sys.exit(0 if payload.get("status") == "success" else 1)



