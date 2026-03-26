#!/usr/bin/env python
"""
Download Qwen3-Omni models from Hugging Face or ModelScope
Requires: pip install -U "huggingface_hub[cli]" or pip install -U modelscope
"""
import os
import sys
import shutil
import subprocess
from pathlib import Path

# Qwen3-Omni models to download
QWEN3_OMNI_MODELS = [
    "Qwen/Qwen3-Omni-30B-A3B-Instruct",
    "Qwen/Qwen3-Omni-30B-A3B-Thinking",
    "Qwen/Qwen3-Omni-30B-A3B-Captioner",
]

# Local cache directory
MODELS_DIR = Path("data/models")
MODELS_DIR.mkdir(parents=True, exist_ok=True)

print("="*80)
print("Qwen3-Omni Model Downloader")
print("="*80)
print(f"\nCache directory: {MODELS_DIR.absolute()}")
print("\nThis will download Qwen3-Omni models from Hugging Face.")
print("Each model is ~30GB, total ~90GB.")
print("Download time: 30-60 minutes per model (depends on internet)\n")

# Check free space (need ~100GB for all three)
try:
    total, used, free = shutil.disk_usage(str(MODELS_DIR))
    free_gb = free // (1024**3)
    print(f"Free disk space: {free_gb} GB")
    
    if free_gb < 100:
        print(f"⚠️  Warning: {free_gb}GB available, but ~100GB needed for all models")
        response = input("Continue anyway? (yes/no): ").strip().lower()
        if response != "yes":
            print("Aborted.")
            sys.exit(0)
except Exception as e:
    print(f"Could not check disk space: {e}")

# Step 1: Install huggingface_hub if needed
print("\n[Step 1] Checking huggingface_hub installation...")
try:
    import huggingface_hub
    print(f"✅ huggingface_hub {huggingface_hub.__version__} already installed")
except ImportError:
    print("📦 Installing huggingface_hub...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-U", "huggingface_hub[cli]"])
    print("✅ huggingface_hub installed")

# Step 2: Download models
print("\n[Step 2] Downloading Qwen3-Omni models...")
downloaded_models = []

for model_id in QWEN3_OMNI_MODELS:
    model_name = model_id.split("/")[-1]
    local_dir = MODELS_DIR / model_name
    
    print(f"\n{'='*60}")
    print(f"Downloading: {model_id}")
    print(f"Location: {local_dir}")
    print(f"{'='*60}")
    
    if local_dir.exists():
        print(f"✅ Already exists: {local_dir}")
        downloaded_models.append(model_id)
        continue
    
    try:
        # Use huggingface-cli (requires CLI installation)
        cmd = [
            "huggingface-cli",
            "download",
            model_id,
            "--local-dir",
            str(local_dir)
        ]
        
        print(f"Running: {' '.join(cmd)}")
        result = subprocess.run(cmd, check=True)
        
        print(f"✅ Successfully downloaded: {model_id}")
        downloaded_models.append(model_id)
        
    except FileNotFoundError:
        print(f"❌ huggingface-cli not found. Install with: pip install -U 'huggingface_hub[cli]'")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"❌ Download failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

# Step 3: Summary
print("\n" + "="*80)
print("Qwen3-Omni Download Summary")
print("="*80)
print(f"\n✅ Successfully downloaded models:")
for model in downloaded_models:
    print(f"   - {model}")

print(f"\nLocation: {MODELS_DIR.absolute()}")
print(f"\n[Step 3] Verify downloads...")

for model_id in downloaded_models:
    model_name = model_id.split("/")[-1]
    local_dir = MODELS_DIR / model_name
    
    if not local_dir.exists():
        print(f"❌ Missing: {local_dir}")
        continue
    
    # Count files
    files = list(local_dir.rglob("*"))
    file_count = len([f for f in files if f.is_file()])
    total_size_gb = sum(f.stat().st_size for f in files if f.is_file()) / (1024**3)
    
    print(f"✅ {model_name}")
    print(f"   Files: {file_count}, Size: {total_size_gb:.2f}GB")

print("\n" + "="*80)
print("Next steps:")
print("="*80)
print("""
1. Update .env to use local models:
   OMNI_GENERATOR_ENDPOINT=file:///absolute/path/to/Qwen3-Omni-30B-A3B-Instruct
   OMNI_GENERATOR_RUNTIME=local

2. Or use with vLLM for inference server:
   pip install vllm
   python -m vllm.entrypoints.openai.api_server \\
     --model data/models/Qwen3-Omni-30B-A3B-Instruct \\
     --port 8001
   
   Then set: OMNI_GENERATOR_ENDPOINT=http://localhost:8001/v1

3. Verify integration:
   .venv310/Scripts/python.exe scripts/staging_smoke.py \\
     --base-url http://127.0.0.1:8000 \\
     --api-key test-key
""")

print("✅ All done!")