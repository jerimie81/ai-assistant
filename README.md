# Persistent Memory AI Assistant

A Python-based AI assistant with multi-tiered persistent memory, using LanceDB for semantic memory (vector search) and SQLite for episodic memory and user preferences. The assistant runs entirely locally using `llama.cpp` (`llama-server`) as the backend for the LLM.

## Project Structure

```
~/.assistant/
├── scripts/
│   ├── assistant-installer_V01.py     # Unified setup and installer script
│   ├── start_memory_assistant.sh      # Launcher script for the assistant
│   └── setup_memory_env.sh            # Legacy one-shot environment setup
├── src/
│   └── memory_core.py                 # Core AI memory backend 
├── tests/
│   └── test_memory_core.py            # Test suite
├── data/
│   ├── episodic.db                    # SQLite episodic memory and preferences
│   └── semantic/                      # LanceDB vector database
├── bin/
│   └── llama-server                   # Compiled llama.cpp server
├── models/                            # Downloaded LLM weights (.gguf)
└── env/                               # Python Virtual Environment
```

## Installation

Run the interactive Python installer script. This script will:
1. Ensure all workspace directories are properly created.
2. Setup the Python virtual environment and install all dependencies (Torch, LanceDB, etc.).
3. Download and compile `llama.cpp` to provide the `llama-server` binary.
4. Prompt you to optionally download a GGUF model from HuggingFace (e.g., Qwen 2, Gemma 2, Llama 3).
5. Automatically configure `start_memory_assistant.sh` to point to the installed server and model.

```bash
python3 ~/.assistant/scripts/assistant-installer_V01.py
```

## Running the Assistant

Once installed and a model is configured, you can start the assistant at any time:

```bash
bash ~/.assistant/scripts/start_memory_assistant.sh
```

## Testing

To verify the core memory system is working properly, you can run the test suite:

```bash
PYTHONPATH="$HOME/.assistant/src" "$HOME/.assistant/env/bin/python3" -m unittest "$HOME/.assistant/tests/test_memory_core.py"
```
# ai-assistant
