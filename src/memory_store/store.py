import asyncio
import json
import sqlite3
import threading
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging
from pathlib import Path


class MemoryStore:
    """
    Memory Store that provides persistent storage for user data and context.
    Uses SQLite for local storage with thread-safe operations.
    """

    def __init__(self, db_path: str = "local_context.db"):
        self.db_path = db_path
        self.lock = threading.Lock()
        self.logger = self._setup_logger()
        self._connection = None
        self._init_database()

    def _setup_logger(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger("MemoryStore")
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    def _init_database(self):
        """Initialize the SQLite database with required tables."""
        try:
            # Handle in-memory database specially
            if self.db_path == ":memory:":
                self._connection = sqlite3.connect(":memory:", check_same_thread=False)
                conn = self._connection
            else:
                conn = sqlite3.connect(self.db_path)

            cursor = conn.cursor()

            # Create user_data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    data_type TEXT NOT NULL,
                    data TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create context table for storing interpretation results
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS context (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    context_type TEXT NOT NULL,
                    context_data TEXT NOT NULL,
                    confidence_score REAL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create suggestions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS suggestions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    context_id INTEGER,
                    suggestion_type TEXT NOT NULL,
                    suggestion_data TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (context_id) REFERENCES context (id)
                )
            """)

            conn.commit()
            self.logger.info("Database initialized successfully")

        except Exception as e:
            self.logger.error(f"Error initializing database: {e}")
            raise

    def store_user_data(self, data: Dict[str, Any]) -> bool:
        """Store user data in the memory store."""
        try:
            with self.lock:
                # Handle in-memory database specially
                if self.db_path == ":memory:" and self._connection:
                    conn = self._connection
                else:
                    conn = sqlite3.connect(self.db_path)

                cursor = conn.cursor()

                cursor.execute(
                    """
                    INSERT INTO user_data (timestamp, data_type, data)
                    VALUES (?, ?, ?)
                """,
                    (
                        data.get("timestamp", datetime.now().isoformat()),
                        data.get("type", "unknown"),
                        json.dumps(data),
                    ),
                )

                conn.commit()
                self.logger.debug(f"Stored user data: {data.get('type', 'unknown')}")
                return True

        except Exception as e:
            self.logger.error(f"Error storing user data: {e}")
            return False

    def store_context(
        self,
        session_id: str,
        context_type: str,
        context_data: Dict[str, Any],
        confidence_score: float = 0.0,
    ) -> int:
        """Store interpreted context data."""
        try:
            with self.lock:
                # Handle in-memory database specially
                if self.db_path == ":memory:" and self._connection:
                    conn = self._connection
                else:
                    conn = sqlite3.connect(self.db_path)

                cursor = conn.cursor()

                cursor.execute(
                    """
                    INSERT INTO context (session_id, context_type, context_data, confidence_score)
                    VALUES (?, ?, ?, ?)
                """,
                    (
                        session_id,
                        context_type,
                        json.dumps(context_data),
                        confidence_score,
                    ),
                )

                conn.commit()
                context_id = cursor.lastrowid
                self.logger.debug(
                    f"Stored context: {context_type} with ID {context_id}"
                )
                return context_id

        except Exception as e:
            self.logger.error(f"Error storing context: {e}")
            return -1

    def store_suggestion(
        self, context_id: int, suggestion_type: str, suggestion_data: Dict[str, Any]
    ) -> int:
        """Store a suggestion based on context."""
        try:
            with self.lock:
                # Handle in-memory database specially
                if self.db_path == ":memory:" and self._connection:
                    conn = self._connection
                else:
                    conn = sqlite3.connect(self.db_path)

                cursor = conn.cursor()

                cursor.execute(
                    """
                    INSERT INTO suggestions (context_id, suggestion_type, suggestion_data)
                    VALUES (?, ?, ?)
                """,
                    (context_id, suggestion_type, json.dumps(suggestion_data)),
                )

                conn.commit()
                suggestion_id = cursor.lastrowid
                self.logger.debug(
                    f"Stored suggestion: {suggestion_type} with ID {suggestion_id}"
                )
                return suggestion_id

        except Exception as e:
            self.logger.error(f"Error storing suggestion: {e}")
            return -1

    def get_recent_user_data(
        self, limit: int = 10, data_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve recent user data."""
        try:
            # Handle in-memory database specially
            if self.db_path == ":memory:" and self._connection:
                conn = self._connection
            else:
                conn = sqlite3.connect(self.db_path)

            cursor = conn.cursor()

            if data_type:
                cursor.execute(
                    """
                    SELECT timestamp, data_type, data, created_at
                    FROM user_data
                    WHERE data_type = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                """,
                    (data_type, limit),
                )
            else:
                cursor.execute(
                    """
                    SELECT timestamp, data_type, data, created_at
                    FROM user_data
                    ORDER BY created_at DESC
                    LIMIT ?
                """,
                    (limit,),
                )

            rows = cursor.fetchall()

            results = []
            for row in rows:
                results.append(
                    {
                        "timestamp": row[0],
                        "type": row[1],
                        "data": json.loads(row[2]),
                        "created_at": row[3],
                    }
                )

            return results

        except Exception as e:
            self.logger.error(f"Error retrieving recent user data: {e}")
            return []

    def get_context_by_session(self, session_id: str) -> List[Dict[str, Any]]:
        """Retrieve all context for a specific session."""
        try:
            # Handle in-memory database specially
            if self.db_path == ":memory:" and self._connection:
                conn = self._connection
            else:
                conn = sqlite3.connect(self.db_path)

            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id, context_type, context_data, confidence_score, created_at
                FROM context
                WHERE session_id = ?
                ORDER BY created_at DESC
            """,
                (session_id,),
            )

            rows = cursor.fetchall()

            results = []
            for row in rows:
                results.append(
                    {
                        "id": row[0],
                        "context_type": row[1],
                        "context_data": json.loads(row[2]),
                        "confidence_score": row[3],
                        "created_at": row[4],
                    }
                )

            return results

        except Exception as e:
            self.logger.error(f"Error retrieving context for session {session_id}: {e}")
            return []

    def get_suggestions_for_context(self, context_id: int) -> List[Dict[str, Any]]:
        """Retrieve suggestions for a specific context."""
        try:
            # Handle in-memory database specially
            if self.db_path == ":memory:" and self._connection:
                conn = self._connection
            else:
                conn = sqlite3.connect(self.db_path)

            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id, suggestion_type, suggestion_data, status, created_at
                FROM suggestions
                WHERE context_id = ?
                ORDER BY created_at DESC
            """,
                (context_id,),
            )

            rows = cursor.fetchall()

            results = []
            for row in rows:
                results.append(
                    {
                        "id": row[0],
                        "suggestion_type": row[1],
                        "suggestion_data": json.loads(row[2]),
                        "status": row[3],
                        "created_at": row[4],
                    }
                )

            return results

        except Exception as e:
            self.logger.error(
                f"Error retrieving suggestions for context {context_id}: {e}"
            )
            return []

    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about stored data."""
        try:
            # Handle in-memory database specially
            if self.db_path == ":memory:" and self._connection:
                conn = self._connection
            else:
                conn = sqlite3.connect(self.db_path)

            cursor = conn.cursor()

            # Count user data by type
            cursor.execute("""
                SELECT data_type, COUNT(*) as count
                FROM user_data
                GROUP BY data_type
            """)
            data_type_counts = dict(cursor.fetchall())

            # Count contexts by type
            cursor.execute("""
                SELECT context_type, COUNT(*) as count
                FROM context
                GROUP BY context_type
            """)
            context_type_counts = dict(cursor.fetchall())

            # Count suggestions by status
            cursor.execute("""
                SELECT status, COUNT(*) as count
                FROM suggestions
                GROUP BY status
            """)
            suggestion_status_counts = dict(cursor.fetchall())

            return {
                "user_data_counts": data_type_counts,
                "context_type_counts": context_type_counts,
                "suggestion_status_counts": suggestion_status_counts,
                "total_user_data": sum(data_type_counts.values()),
                "total_contexts": sum(context_type_counts.values()),
                "total_suggestions": sum(suggestion_status_counts.values()),
            }

        except Exception as e:
            self.logger.error(f"Error retrieving statistics: {e}")
            return {}

    def cleanup_old_data(self, days: int = 30) -> bool:
        """Clean up data older than specified days."""
        try:
            with self.lock:
                # Handle in-memory database specially
                if self.db_path == ":memory:" and self._connection:
                    conn = self._connection
                else:
                    conn = sqlite3.connect(self.db_path)

                cursor = conn.cursor()

                cutoff_date = (
                    datetime.now().replace(tzinfo=None) - datetime.timedelta(days=days)
                ).isoformat()

                # Delete old user data
                cursor.execute(
                    """
                    DELETE FROM user_data
                    WHERE created_at < ?
                """,
                    (cutoff_date,),
                )

                # Delete old contexts
                cursor.execute(
                    """
                    DELETE FROM context
                    WHERE created_at < ?
                """,
                    (cutoff_date,),
                )

                # Delete old suggestions
                cursor.execute(
                    """
                    DELETE FROM suggestions
                    WHERE created_at < ?
                """,
                    (cutoff_date,),
                )

                conn.commit()
                self.logger.info(f"Cleaned up data older than {days} days")
                return True

        except Exception as e:
            self.logger.error(f"Error cleaning up old data: {e}")
            return False


async def main():
    """Test the memory store."""
    store = MemoryStore()

    # Test storing some data
    test_data = {
        "timestamp": datetime.now().isoformat(),
        "type": "test_data",
        "data": {"message": "Hello, Memory Store!"},
    }

    store.store_user_data(test_data)

    # Retrieve and print recent data
    recent_data = store.get_recent_user_data(limit=5)
    print("Recent data:", recent_data)

    # Print statistics
    stats = store.get_statistics()
    print("Statistics:", stats)


if __name__ == "__main__":
    asyncio.run(main())
