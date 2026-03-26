#!/usr/bin/env python
"""
Download Qwen3-Omni from ModelScope (faster for Qwen models)
ModelScope is the official Qwen model repository (owned by Alibaba)
"""
import sys
import subprocess
from pathlib import Path

MODELS = [
    "Qwen/Qwen3-Omni-30B-A3B-Instruct",
    "Qwen/Qwen3-Omni-30B-A3B-Thinking", 
    "Qwen/Qwen3-Omni-30B-A3B-Captioner",
]

MODELS_DIR = Path("data/models")
MODELS_DIR.mkdir(parents=True, exist_ok=True)

print("="*80)
print("Downloading Qwen3-Omni from ModelScope (Official Qwen Repository)")
print("="*80)
print(f"Destination: {MODELS_DIR.absolute()}\n")

# Install modelscope if needed
print("[Step 1] Installing modelscope...")
try:
    import modelscope
    print(f"✅ modelscope already installed")
except ImportError:
    print("📦 Installing modelscope...")
    subprocess.check_call([
        sys.executable, "-m", "pip", "install", "-U", "modelscope"
    ])
    print("✅ modelscope installed")

print("\n[Step 2] Downloading models from ModelScope...")

for i, model_id in enumerate(MODELS, 1):
    model_name = model_id.split("/")[-1]
    local_dir = MODELS_DIR / model_name
    
    print(f"\n[{i}/{len(MODELS)}] {model_id}")
    print(f"Location: {local_dir}")
    
    if local_dir.exists() and list(local_dir.glob("*")):
        print(f"✅ Already exists, skipping")
        continue
    
    try:
        from modelscope import snapshot_download
        
        print(f"⏳ Downloading from ModelScope...")
        path = snapshot_download(
            model_id=model_id,
            cache_dir=str(MODELS_DIR),
            revision="master"
        )
        
        print(f"✅ Download complete!")
        
        # Get size
        total_size = sum(
            f.stat().st_size 
            for f in Path(path).rglob("*") 
            if f.is_file()
        ) / (1024**3)
        print(f"   Size: {total_size:.2f}GB")
        
    except Exception as e:
        print(f"❌ Error downloading {model_id}: {e}")
        print("   Trying next model...")
        continue

print("\n" + "="*80)
print("✅ ModelScope download complete!")
print("="*80)
print(f"\nModels saved to: {MODELS_DIR.absolute()}")
print("\nNext step: Install vLLM and start server")
print("  .venv310/Scripts/python.exe -m pip install vllm")
print("  .venv310/Scripts/python.exe -m vllm.entrypoints.openai.api_server \\")
print("    --model data/models/Qwen3-Omni-30B-A3B-Instruct --port 8001")
