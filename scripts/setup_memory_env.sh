#!/bin/bash
# === One-shot Setup: Dependencies + Memory System ===
# Run with: bash setup_memory_env.sh

set -e

echo "=== Setting up isolated Python environment for AI Memory ==="

# Install system dependencies
# sudo apt-get update
# sudo apt-get install -y python3-venv python3-full python3-pip build-essential

# Create virtual environment
VENV_PATH="$HOME/.assistant/env"
if [ ! -d "$VENV_PATH" ]; then
    python3 -m venv "$VENV_PATH"
    echo "Virtual environment created at $VENV_PATH"
else
    echo "Virtual environment already exists."
fi

# Activate and install packages
source "$VENV_PATH/bin/activate"

echo "Installing Python dependencies..."
pip install --upgrade pip
pip install lancedb sqlite-utils sentence-transformers pyarrow torch torchvision torchaudio --extra-index-url https://download.pytorch.org/whl/cpu

# Copy or recreate memory_core.py
cat > "$VENV_PATH/memory_core.py" << 'EOF'
#!/usr/bin/env python3
"""
AI Assistant Memory Core - Multi-tier memory system
"""
import os
import json
import sqlite3
import lancedb
import datetime
from pathlib import Path
from sentence_transformers import SentenceTransformer

class AIMemory:
    def __init__(self, db_path="~/.local/ai_assistant", model_name="all-MiniLM-L6-v2"):
        self.base_path = Path(db_path).expanduser()
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        self.vector_db_path = self.base_path / "semantic"
        self.sqlite_path = self.base_path / "episodic.db"
        
        self.embedding_model = SentenceTransformer(model_name)
        
        self._init_lancedb()
        self._init_sqlite()
        self.short_term = []
        self.max_short_term_tokens = 6000
    
    def _init_lancedb(self):
        self.db = lancedb.connect(str(self.vector_db_path))
        if "interactions" not in [t.name for t in self.db.table_list()]:
            self.table = self.db.create_table(
                "interactions",
                data=[{"id": 1, "text": "init", "embedding": self.embedding_model.encode("init").tolist(), 
                       "timestamp": datetime.datetime.now().isoformat(), "metadata": {}}]
            )
        else:
            self.table = self.db.open_table("interactions")
    
    def _init_sqlite(self):
        conn = sqlite3.connect(self.sqlite_path)
        conn.execute("""CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY, timestamp TEXT, user_input TEXT, 
            ai_response TEXT, feedback TEXT, metadata TEXT)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS preferences (
            key TEXT PRIMARY KEY, value TEXT, updated TEXT)""")
        conn.commit()
        conn.close()
    
    def add_interaction(self, user_input: str, ai_response: str, metadata=None):
        ts = datetime.datetime.now().isoformat()
        self.short_term.extend([
            {"role": "user", "content": user_input, "ts": ts},
            {"role": "assistant", "content": ai_response, "ts": ts}
        ])
        if len("".join(m["content"] for m in self.short_term)) > self.max_short_term_tokens * 4:
            self.short_term = self.short_term[-30:]
        
        emb = self.embedding_model.encode(f"Q: {user_input} A: {ai_response}").tolist()
        self.table.add([{"text": f"Q: {user_input}\nA: {ai_response}", "embedding": emb, 
                         "timestamp": ts, "metadata": json.dumps(metadata or {})}])
        
        conn = sqlite3.connect(self.sqlite_path)
        conn.execute("INSERT INTO interactions (timestamp, user_input, ai_response, metadata) VALUES (?, ?, ?, ?)",
                     (ts, user_input, ai_response, json.dumps(metadata or {})))
        conn.commit()
        conn.close()
    
    def retrieve_context(self, query: str, k=5):
        qvec = self.embedding_model.encode(query).tolist()
        results = self.table.search(qvec).limit(k).to_list()
        return [r["text"] for r in results]
    
    def get_recent_context(self):
        return self.short_term[-12:]
    
    def save_preference(self, key: str, value):
        conn = sqlite3.connect(self.sqlite_path)
        conn.execute("INSERT OR REPLACE INTO preferences (key, value, updated) VALUES (?, ?, ?)",
                     (key, value, datetime.datetime.now().isoformat()))
        conn.commit()
        conn.close()

# Quick test
if __name__ == "__main__":
    mem = AIMemory()
    print("✅ Memory system ready!")
EOF

echo "Memory core written to venv."

# Create improved launcher
cat > "$HOME/start_memory_assistant.sh" << 'LAUNCHER'
#!/bin/bash
echo "=== AI Assistant with Persistent Memory ==="

# Start server (update model path!)
nohup /usr/local/lib/ollama/llama-server --model "/path/to/your/model.gguf" \
  --no-mmap --threads 2 --ctx-size 8192 --port 8080 > server.log 2>&1 &
SERVER_PID=$!
sleep 7

source "$HOME/ai_memory_env/bin/activate"
python3 -c '
from memory_core import AIMemory
import json, urllib.request, urllib.parse

mem = AIMemory()

def ask_llm(prompt):
    data = json.dumps({"messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"]

while True:
    q = input("\nYou: ").strip()
    if q.lower() in ["exit", "quit"]: break
    if not q: continue
    
    context = "\n".join(mem.retrieve_context(q, k=4))
    full_prompt = f"Past relevant memory:\n{context}\n\nUser: {q}\nAnswer helpfully:"
    
    resp = ask_llm(full_prompt)
    print("AI:", resp)
    mem.add_interaction(q, resp)
'
LAUNCHER

chmod +x "$HOME/start_memory_assistant.sh"

echo ""
echo "✅ Setup complete!"
echo "Activate venv anytime: source $HOME/ai_memory_env/bin/activate"
echo "Run assistant: $HOME/start_memory_assistant.sh"
echo "Remember to update the model path in start_memory_assistant.sh"
