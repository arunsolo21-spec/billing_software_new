import os
import urllib.request

def download_file(url, folder, filename):
    if not os.path.exists(folder):
        os.makedirs(folder)
    
    filepath = os.path.join(folder, filename)
    print(f"⬇️  Downloading {filename}...")
    
    try:
        urllib.request.urlretrieve(url, filepath)
        print(f"✅ Saved to {filepath}")
    except Exception as e:
        print(f"❌ Error downloading {filename}: {e}")

# --- 1. Download Offline Tailwind CSS (Full Standalone Build) ---
# This allows the app to work without internet
download_file(
    "https://cdn.tailwindcss.com/3.4.1", 
    "web/js", 
    "tailwind.js"
)

# --- 2. Create a dummy tailwind.css for reference ---
# This is just so the file exists as per your structure
css_path = "web/css/tailwind.css"
if not os.path.exists("web/css"):
    os.makedirs("web/css")

with open(css_path, "w") as f:
    f.write("/* \n")
    f.write("   NOTE: We are using the Standalone Tailwind Script (web/js/tailwind.js)\n")
    f.write("   for this Python setup to keep things simple and offline-compatible.\n")
    f.write("   Real production builds would compile this file using Node.js.\n")
    f.write("*/")
    
print("\n✨ CSS System Ready! You can now run the software offline.")