# Kimi CLI (free version)

Use Kimi from the terminal and from Cursor via **Moonshot’s free API**. No subscription, no local GPU.

## 1. Get a free API key

1. Go to **[platform.moonshot.ai](https://platform.moonshot.ai/console/api-keys)** and sign up / log in.
2. Create an API key in the console (they often give free credits for new accounts).

## 2. Setup (one time)

```bash
cd kimi-api
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install openai python-dotenv requests
```

Create a `.env` file in the `kimi-api` folder (or export the variable):

```bash
MOONSHOT_API_KEY=your_api_key_here
```

Use your real key from the Moonshot console. Don’t commit `.env` to git.

## 3. Use Kimi from the terminal

```bash
python cli.py "Explain recursion in one sentence"
python cli.py "Write a short Python function that adds two numbers"
```

I (Cursor) can also run these commands and use Kimi’s replies when you ask.

## Optional: local server

The local Kimi model (Kimi-K2-Instruct) needs a lot of GPU VRAM and is not required for the free cloud setup. To run the local server anyway, see the rest of `requirements.txt` and use `python cli.py serve` in one terminal, then `python cli.py "prompt"` in another (without `MOONSHOT_API_KEY` set, the CLI will use the local server).
