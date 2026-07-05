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
    def __init__(self, db_path="~/.assistant/data", model_name="all-MiniLM-L6-v2"):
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
        if "interactions" not in self.db.table_names():
            self.table = self.db.create_table(
                "interactions",
                data=[{"id": 1, "text": "init", "embedding": self.embedding_model.encode("init").tolist(), 
                       "timestamp": datetime.datetime.now().isoformat(), "metadata": "{}"}]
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
