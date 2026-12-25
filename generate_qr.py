"""
Generate a QR code PNG for your deployed Streamlit app URL.
Usage:
    pip install qrcode[pil]
    python generate_qr.py "https://your-app-name.streamlit.app"
"""
import sys
import os

try:
    import qrcode
except ImportError:
    print("Install qrcode first: pip install qrcode[pil]")
    sys.exit(1)

url = sys.argv[1] if len(sys.argv) > 1 else "https://your-app-name.streamlit.app"
os.makedirs("figures", exist_ok=True)
img = qrcode.make(url)
out_path = os.path.join("figures", "streamlit_qr.png")
img.save(out_path)
print(f"Saved QR code for {url} -> {out_path}")
