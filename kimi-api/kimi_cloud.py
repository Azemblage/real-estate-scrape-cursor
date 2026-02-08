"""
Kimi Cloud API client (Moonshot). Use this so Cursor can call Kimi from the CLI.
Set MOONSHOT_API_KEY in env or .env. Get a key: https://platform.moonshot.ai/console/api-keys
"""

import os
import sys

def _load_dotenv():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

def get_client():
    _load_dotenv()
    api_key = os.environ.get("MOONSHOT_API_KEY", "").strip()
    if not api_key:
        return None, "MOONSHOT_API_KEY not set. Get a key at https://platform.moonshot.ai/console/api-keys"
    try:
        from openai import OpenAI
    except ImportError:
        return None, "Install openai: pip install openai"
    return OpenAI(api_key=api_key, base_url="https://api.moonshot.ai/v1"), None


# Default model; K2 turbo is fast and capable
DEFAULT_MODEL = os.environ.get("KIMI_MODEL", "kimi-k2-turbo-preview")


def chat(prompt: str, model: str = DEFAULT_MODEL, max_tokens: int = 2048, temperature: float = 0.6) -> str:
    """Send one user message to Kimi and return the assistant reply."""
    client, err = get_client()
    if err:
        raise RuntimeError(err)
    completion = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are Kimi, an AI assistant. Be helpful, accurate, and concise.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return (completion.choices[0].message.content or "").strip()


def main():
    if len(sys.argv) < 2:
        print("Usage: python kimi_cloud.py \"Your prompt\"", file=sys.stderr)
        sys.exit(1)
    prompt = " ".join(sys.argv[1:])
    try:
        out = chat(prompt)
        print(out)
    except Exception as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
