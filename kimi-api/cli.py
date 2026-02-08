#!/usr/bin/env python3
"""
Kimi CLI – use Kimi from the terminal (and from Cursor).

Best: set MOONSHOT_API_KEY → uses Kimi cloud (no local GPU). I can run this from Cursor.
  Get key: https://platform.moonshot.ai/console/api-keys

Usage:
  python cli.py "Your prompt"       Ask Kimi (cloud if key set, else local server)
  python cli.py ask "Your prompt"   Same
  python cli.py serve               Start local API server (for local model only)
  python cli.py --port 9000 serve
"""

import argparse
import os
import sys

try:
    import requests
except ImportError:
    requests = None

DEFAULT_PORT = 8000


def _cloud_available():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    return bool(os.environ.get("MOONSHOT_API_KEY", "").strip())


def run_server(port: int) -> None:
    import uvicorn
    from server import app
    print(f"Starting Kimi API on http://127.0.0.1:{port}")
    uvicorn.run(app, host="127.0.0.1", port=port)


def ask_cloud(prompt: str, max_tokens: int = 2048) -> None:
    try:
        from kimi_cloud import chat
        out = chat(prompt, max_tokens=max_tokens)
        print(out)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def ask_local(prompt: str, port: int = DEFAULT_PORT, max_tokens: int = 256) -> None:
    if not requests:
        print("Install requests: pip install requests", file=sys.stderr)
        sys.exit(1)
    url = f"http://127.0.0.1:{port}/generate"
    params = {"prompt": prompt, "max_tokens": max_tokens}
    try:
        r = requests.get(url, params=params, timeout=120)
        r.raise_for_status()
        data = r.json()
        print(data.get("response", data))
    except requests.exceptions.ConnectionError:
        print("Error: Cannot reach local Kimi server. Start with: python cli.py serve", file=sys.stderr)
        print("Or set MOONSHOT_API_KEY to use Kimi cloud instead.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    port = int(os.environ.get("KIMI_PORT", str(DEFAULT_PORT)))
    argv = sys.argv[1:]

    p = argparse.ArgumentParser(description="Kimi CLI (cloud or local)")
    p.add_argument("--port", "-p", type=int, default=port, help="Local API port")
    p.add_argument("--max-tokens", "-n", type=int, default=None, help="Max tokens (default: 2048 cloud, 256 local)")
    p.add_argument("--local", action="store_true", help="Force local server even if MOONSHOT_API_KEY is set")
    args, rest = p.parse_known_args(argv)

    if not rest:
        run_server(args.port)
        return

    if rest[0].lower() == "serve":
        run_server(args.port)
        return

    if rest[0].lower() == "ask":
        prompt = " ".join(rest[1:]) if len(rest) > 1 else input("Prompt: ").strip()
    else:
        prompt = " ".join(rest)

    if not prompt:
        print("No prompt given.", file=sys.stderr)
        sys.exit(1)

    use_cloud = _cloud_available() and not args.local
    max_tokens = args.max_tokens if args.max_tokens is not None else (2048 if use_cloud else 256)

    if use_cloud:
        ask_cloud(prompt, max_tokens=max_tokens)
    else:
        ask_local(prompt, port=args.port, max_tokens=max_tokens)


if __name__ == "__main__":
    main()
