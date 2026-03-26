#!/usr/bin/env python
"""
Download Qwen3-Omni models directly using Python
"""
import sys
import os
from pathlib import Path
from huggingface_hub import snapshot_download

MODELS = [
    "Qwen/Qwen3-Omni-30B-A3B-Instruct",
    "Qwen/Qwen3-Omni-30B-A3B-Thinking",
    "Qwen/Qwen3-Omni-30B-A3B-Captioner",
]

MODELS_DIR = Path("data/models")
MODELS_DIR.mkdir(parents=True, exist_ok=True)

print("="*80)
print("Downloading Qwen3-Omni Models")
print("="*80)
print(f"Cache directory: {MODELS_DIR.absolute()}\n")

for i, model_id in enumerate(MODELS, 1):
    model_name = model_id.split("/")[-1]
    local_dir = MODELS_DIR / model_name
    
    print(f"\n[{i}/{len(MODELS)}] {model_id}")
    print(f"Location: {local_dir}")
    
    if local_dir.exists():
        print(f"✅ Already exists, skipping")
        continue
    
    try:
        print(f"⏳ Downloading (~30GB, may take 15-30 minutes)...")
        
        path = snapshot_download(
            repo_id=model_id,
            local_dir=str(local_dir),
            local_dir_use_symlinks=False,
            resume_download=True,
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
        print(f"❌ Error: {e}")
        sys.exit(1)

print("\n" + "="*80)
print("✅ All models downloaded successfully!")
print("="*80)
print(f"\nModels location: {MODELS_DIR.absolute()}")
print("\nNext steps:")
print("1. Use with vLLM server:")
print("   python -m vllm.entrypoints.openai.api_server \\")
print("     --model data/models/Qwen3-Omni-30B-A3B-Instruct")
print("\n2. Update .env:")
print("   OMNI_GENERATOR_ENDPOINT=http://localhost:8001/v1")
print("   OMNI_GENERATOR_MODEL=qwen3-omni")
