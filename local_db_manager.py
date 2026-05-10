"""
local_db_manager.py
-------------------
Thin compatibility wrapper. Since DatabaseManager is now a Singleton
managing the local MySQL database (srijan_v2), this class simply shares
the same pool and provides backward-compatible access for any code
that still references LocalDBManager.
"""

import mysql.connector
from mysql.connector import pooling
import uuid


class LocalDBManager:
    """Lightweight wrapper around the main DatabaseManager's pool.
    Exists only for backward compatibility with app.py and sync_worker.py."""

    def __init__(self, host="localhost", user="root", password="1123", database="srijan_v2"):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.pool = None
        self._init_db()

    def _init_db(self):
        """Verify database exists and create a small connection pool."""
        try:
            # Connect without DB to create it if missing
            conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password
            )
            cursor = conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            cursor.close()
            conn.close()

            # Create a small pool (5 connections) for sync operations
            self.pool = mysql.connector.pooling.MySQLConnectionPool(
                pool_name="local_pool",
                pool_size=5,
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            print(f"[LOCAL DB] MySQL pool initialized ({self.database}, pool_size=5).")
        except Exception as e:
            print(f"Failed to initialize Local MySQL: {e}")
            raise

    @staticmethod
    def generate_uuid():
        return str(uuid.uuid4())
