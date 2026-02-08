"""
All-in-One Local Kimi API Server for Cursor
- Requires Python 3.10+
- Works with CPU or GPU (PyTorch)
- Run in a virtual environment (recommended)
"""

import os
from fastapi import FastAPI
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
import uvicorn

# -----------------------------
# CONFIG
# -----------------------------
MODEL_NAME = os.environ.get("KIMI_MODEL", "moonshotai/Kimi-K2-Instruct")
PORT = int(os.environ.get("KIMI_PORT", "8000"))
MAX_TOKENS = int(os.environ.get("KIMI_MAX_TOKENS", "256"))

# -----------------------------
# INIT
# -----------------------------
print("Loading Kimi model... This may take a few minutes.")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
    device_map="auto",
)

print("Model loaded successfully.")

# -----------------------------
# FASTAPI APP
# -----------------------------
app = FastAPI(title="Kimi Local API")


@app.get("/generate")
def generate(prompt: str, max_tokens: int = MAX_TOKENS):
    """
    Example request:
    http://127.0.0.1:8000/generate?prompt=Hello+world
    """
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    outputs = model.generate(
        **inputs,
        max_new_tokens=max_tokens,
        do_sample=True,
        temperature=0.7,
    )
    text = tokenizer.decode(outputs[0], skip_special_tokens=True)
    return {"response": text}


@app.get("/health")
def health():
    return {"status": "ok"}


# -----------------------------
# RUN SERVER
# -----------------------------
if __name__ == "__main__":
    print(f"Starting Kimi API server on http://127.0.0.1:{PORT}")
    uvicorn.run(app, host="127.0.0.1", port=PORT)
