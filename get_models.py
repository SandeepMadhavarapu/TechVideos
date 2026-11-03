"""Download the free offline Kokoro voice model (~120 MB) into ./models."""
import os
import urllib.request

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
os.makedirs("models", exist_ok=True)
for name in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin"):
    dest = os.path.join("models", name)
    if not os.path.exists(dest):
        print("downloading", name)
        urllib.request.urlretrieve(BASE + name, dest)
print("models ready")
