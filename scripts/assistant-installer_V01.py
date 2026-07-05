#!/usr/bin/env python3
import os
import sys
import subprocess
import urllib.request
import platform

WORKSPACE_DIR = os.path.expanduser("~/.assistant")
ENV_DIR = os.path.join(WORKSPACE_DIR, "env")
MODELS_DIR = os.path.join(WORKSPACE_DIR, "models")
BIN_DIR = os.path.join(WORKSPACE_DIR, "bin")

MODELS = {
    "1": {
        "name": "Qwen 2 (7B Instruct, Q4_K_M)",
        "repo": "Qwen/Qwen2-7B-Instruct-GGUF",
        "file": "qwen2-7b-instruct-q4_k_m.gguf"
    },
    "2": {
        "name": "Gemma 2 (9B Instruct, Q4_K_M)",
        "repo": "bartowski/gemma-2-9b-it-GGUF",
        "file": "gemma-2-9b-it-Q4_K_M.gguf"
    },
    "3": {
        "name": "Llama 3 (8B Instruct, Q4_K_M)",
        "repo": "QuantFactory/Meta-Llama-3-8B-Instruct-GGUF",
        "file": "Meta-Llama-3-8B-Instruct.Q4_K_M.gguf"
    }
}

def run_cmd(cmd, cwd=None, check=True):
    print(f"Running: {cmd}")
    subprocess.run(cmd, shell=True, cwd=cwd, check=check)

def setup_directories():
    print("=== 1. Setting up Workspace Directories ===")
    os.makedirs(WORKSPACE_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BIN_DIR, exist_ok=True)
    os.makedirs(os.path.join(WORKSPACE_DIR, "scripts"), exist_ok=True)
    os.makedirs(os.path.join(WORKSPACE_DIR, "src"), exist_ok=True)
    os.makedirs(os.path.join(WORKSPACE_DIR, "data"), exist_ok=True)
    print(f"Workspace directories created at {WORKSPACE_DIR}\n")

def install_python_deps():
    print("=== 2. Setting up Python Environment & Dependencies ===")
    if not os.path.exists(ENV_DIR):
        run_cmd(f"python3 -m venv {ENV_DIR}")
    
    pip = os.path.join(ENV_DIR, "bin", "pip")
    run_cmd(f"{pip} install --upgrade pip")
    
    deps = "lancedb sqlite-utils sentence-transformers pyarrow torch torchvision torchaudio huggingface_hub"
    extra_url = "--extra-index-url https://download.pytorch.org/whl/cpu"
    run_cmd(f"{pip} install {deps} {extra_url}")
    print("Dependencies installed.\n")

def install_llamacpp():
    print("=== 3. Installing llama.cpp (llama-server) ===")
    llama_server_path = os.path.join(BIN_DIR, "llama-server")
    if os.path.exists(llama_server_path):
        print(f"llama-server already exists at {llama_server_path}\n")
        return llama_server_path

    build_dir = os.path.join(WORKSPACE_DIR, "llama.cpp")
    if not os.path.exists(build_dir):
        run_cmd(f"git clone https://github.com/ggerganov/llama.cpp.git {build_dir}")
    
    print("Compiling llama.cpp (this may take a few minutes)...")
    run_cmd("make -j4 llama-server", cwd=build_dir)
    run_cmd(f"cp {build_dir}/llama-server {BIN_DIR}/")
    print(f"llama-server installed to {BIN_DIR}\n")
    return llama_server_path

def download_model():
    print("=== 4. Download LLM Model ===")
    print("Please select a model to download:")
    for key, model in MODELS.items():
        print(f"  {key}) {model['name']}")
    print("  0) Skip downloading a model")
    
    choice = input("Enter choice (1-3, or 0 to skip): ").strip()
    if choice == "0" or choice not in MODELS:
        print("Skipping model download.\n")
        return "/path/to/your/model.gguf"

    model = MODELS[choice]
    repo = model["repo"]
    filename = model["file"]
    dest_path = os.path.join(MODELS_DIR, filename)

    if os.path.exists(dest_path):
        print(f"Model already exists at {dest_path}\n")
        return dest_path

    print(f"Downloading {model['name']} from HuggingFace...")
    # Use the huggingface-cli installed in the venv
    hf_cli = os.path.join(ENV_DIR, "bin", "huggingface-cli")
    run_cmd(f"{hf_cli} download {repo} {filename} --local-dir {MODELS_DIR} --local-dir-use-symlinks False")
    print(f"Model downloaded to {dest_path}\n")
    return dest_path

def update_launcher(model_path, server_path):
    print("=== 5. Configuring Launcher Script ===")
    launcher_path = os.path.join(WORKSPACE_DIR, "scripts", "start_memory_assistant.sh")
    
    if not os.path.exists(launcher_path):
        print(f"Launcher script not found at {launcher_path}. Skipping update.")
        return

    with open(launcher_path, "r") as f:
        content = f.read()

    # We replace the placeholders for model and server path
    import re
    # Update llama-server path
    content = re.sub(r'nohup /usr/local/lib/ollama/llama-server', f'nohup {server_path}', content)
    content = re.sub(r'nohup \S+/llama-server', f'nohup {server_path}', content)
    
    # Update model path
    content = re.sub(r'--model "[^"]+"', f'--model "{model_path}"', content)

    with open(launcher_path, "w") as f:
        f.write(content)
    
    print(f"Updated {launcher_path} with new model and server paths.\n")

def main():
    print("========================================")
    print("   AI Assistant Installer V0.1")
    print("========================================\n")
    
    setup_directories()
    install_python_deps()
    server_path = install_llamacpp()
    model_path = download_model()
    update_launcher(model_path, server_path)
    
    print("========================================")
    print(" Installation Complete!")
    print(f" Run the assistant using: {WORKSPACE_DIR}/scripts/start_memory_assistant.sh")
    print("========================================")

if __name__ == "__main__":
    main()
