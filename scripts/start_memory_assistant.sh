#!/bin/bash
echo "=== AI Assistant with Persistent Memory ==="

# Start server (update model path!)
nohup /usr/local/lib/ollama/llama-server --model "/path/to/your/model.gguf" \
  --no-mmap --threads 2 --ctx-size 8192 --port 8080 > server.log 2>&1 &
SERVER_PID=$!
sleep 7

source "$HOME/.assistant/env/bin/activate"
PYTHONPATH="$HOME/.assistant/src" python3 -c '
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
