import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch, MagicMock

# Assuming this test runs from within the environment or directory where memory_core can be imported
from memory_core import AIMemory

class TestAIMemoryAsIs(unittest.TestCase):
    """
    Test suite for the current implementation of AIMemory.
    """
    def setUp(self):
        # Create a temporary directory for our test databases
        self.test_dir = tempfile.TemporaryDirectory()
        # We can use a smaller/faster embedding model for testing if available, 
        # or stick with the default. The default all-MiniLM-L6-v2 is small enough.
        self.memory = AIMemory(db_path=self.test_dir.name)

    def tearDown(self):
        # Clean up the temporary directory
        self.test_dir.cleanup()

    def test_initialization(self):
        """Test that the memory system initializes correctly and creates necessary files."""
        self.assertTrue(os.path.exists(os.path.join(self.test_dir.name, "episodic.db")))
        self.assertTrue(os.path.exists(os.path.join(self.test_dir.name, "semantic")))
        
        # Verify sqlite tables exist
        conn = sqlite3.connect(os.path.join(self.test_dir.name, "episodic.db"))
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='interactions'")
        self.assertIsNotNone(cursor.fetchone())
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='preferences'")
        self.assertIsNotNone(cursor.fetchone())
        conn.close()

    def test_add_interaction(self):
        """Test adding an interaction stores it in short term, SQLite, and LanceDB."""
        self.memory.add_interaction("Hello", "Hi there!", {"sentiment": "positive"})
        
        # Check short term
        recent = self.memory.get_recent_context()
        self.assertEqual(len(recent), 2)  # User and assistant messages
        self.assertEqual(recent[0]["role"], "user")
        self.assertEqual(recent[0]["content"], "Hello")
        self.assertEqual(recent[1]["role"], "assistant")
        self.assertEqual(recent[1]["content"], "Hi there!")

        # Check sqlite
        conn = sqlite3.connect(os.path.join(self.test_dir.name, "episodic.db"))
        cursor = conn.cursor()
        cursor.execute("SELECT user_input, ai_response, metadata FROM interactions")
        row = cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "Hello")
        self.assertEqual(row[1], "Hi there!")
        self.assertIn("sentiment", row[2])
        conn.close()

    def test_retrieve_context(self):
        """Test that semantic search returns the added interaction."""
        self.memory.add_interaction("What is the capital of France?", "Paris.")
        self.memory.add_interaction("What is the capital of Japan?", "Tokyo.")
        
        # Retrieve context relevant to France
        results = self.memory.retrieve_context("Tell me about France", k=1)
        self.assertEqual(len(results), 1)
        self.assertIn("France", results[0])
        self.assertIn("Paris", results[0])

    def test_save_preference(self):
        """Test saving and updating a user preference in sqlite."""
        self.memory.save_preference("username", "Alice")
        
        conn = sqlite3.connect(os.path.join(self.test_dir.name, "episodic.db"))
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM preferences WHERE key='username'")
        self.assertEqual(cursor.fetchone()[0], "Alice")
        
        # Test update (INSERT OR REPLACE)
        self.memory.save_preference("username", "Bob")
        cursor.execute("SELECT value FROM preferences WHERE key='username'")
        self.assertEqual(cursor.fetchone()[0], "Bob")
        conn.close()

class TestAIMemoryFutureExtensions(unittest.TestCase):
    """
    Test suite outlining potential future features and robustness improvements ("as it could be").
    These tests are partially mocked or test expected edge cases that a mature memory system should handle.
    """
    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.memory = AIMemory(db_path=self.test_dir.name)

    def tearDown(self):
        self.test_dir.cleanup()

    def test_short_term_memory_eviction(self):
        """
        Future: Ensure the short-term memory accurately evicts old messages when token limit is reached.
        Currently it uses a simplistic character length check (* 4) and blindly keeps the last 30 messages.
        A better implementation would use tiktoken and exact token counting.
        """
        # Simulate adding many messages
        for i in range(50):
            self.memory.add_interaction(f"Msg {i}", f"Reply {i}")
            
        recent = self.memory.get_recent_context()
        # Currently the system returns up to 12 recent messages in get_recent_context()
        self.assertLessEqual(len(recent), 12)
        # Verify we kept the most recent ones, not the oldest
        self.assertEqual(recent[-1]["content"], "Reply 49")

    def test_retrieve_preference(self):
        """
        Future: The system currently saves preferences but has no `get_preference` method!
        A mature system would allow retrieving these to inject into the LLM system prompt.
        """
        self.memory.save_preference("language", "Spanish")
        
        # Proposed future method:
        # value = self.memory.get_preference("language")
        # self.assertEqual(value, "Spanish")
        
        # Manual check for now:
        conn = sqlite3.connect(os.path.join(self.test_dir.name, "episodic.db"))
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM preferences WHERE key='language'")
        self.assertEqual(cursor.fetchone()[0], "Spanish")
        conn.close()

    def test_metadata_filtering(self):
        """
        Future: LanceDB supports pre-filtering by metadata (e.g., time range, topic).
        The retrieve_context method currently does not support this.
        """
        # self.memory.retrieve_context("query", k=5, filter_sql="metadata.topic = 'coding'")
        pass

    def test_error_handling_empty_queries(self):
        """
        Future: How does the system handle empty or invalid inputs?
        """
        # Currently it doesn't raise an exception, but it shouldn't crash
        results = self.memory.retrieve_context("", k=1)
        self.assertIsInstance(results, list)

if __name__ == '__main__':
    unittest.main()
