"""Dual-backend database helper supporting MySQL Community Edition and SQLite local fallback."""

import logging
import os
import sqlite3
from pathlib import Path
import pymysql
from pymysql.cursors import DictCursor
from flask import current_app, g

logger = logging.getLogger(__name__)


def _translate_sql_for_sqlite(query: str) -> str:
    """Translate MySQL-style %s placeholders to SQLite ? placeholders."""
    return query.replace("%s", "?")


def _dict_factory(cursor, row):
    """Convert sqlite3 rows to plain dictionaries matching PyMySQL DictCursor."""
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


class DatabaseManager:
    """Abstraction over MySQL (PyMySQL) and SQLite connections."""

    def __init__(self, app=None):
        self.backend = "sqlite"
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        """Detect configured database backend, initialize schema, and register teardown."""
        requested = app.config.get("DB_BACKEND", "auto")
        if requested == "mysql":
            self._connect_mysql_test(app)
            self.backend = "mysql"
        elif requested == "sqlite":
            self.backend = "sqlite"
        else:
            # 'auto' mode: prefer MySQL if running, else fall back cleanly to local SQLite
            try:
                self._connect_mysql_test(app)
                self.backend = "mysql"
            except Exception as exc:
                logger.warning(
                    "MySQL Community Edition not reachable (%s). Using local SQLite fallback at %s.",
                    exc,
                    app.config["SQLITE_DB_PATH"],
                )
                self.backend = "sqlite"

        app.config["ACTIVE_DB_BACKEND"] = self.backend
        self.ensure_schema(app)
        app.teardown_appcontext(self.close_db)

    def _connect_mysql_test(self, app):
        """Verify MySQL server connectivity and create database if it does not exist."""
        conn = pymysql.connect(
            host=app.config["MYSQL_HOST"],
            port=app.config["MYSQL_PORT"],
            user=app.config["MYSQL_USER"],
            password=app.config["MYSQL_PASSWORD"],
            charset="utf8mb4",
            connect_timeout=2,
            cursorclass=DictCursor,
        )
        try:
            db_name = app.config["MYSQL_DATABASE"]
            with conn.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            conn.commit()
        finally:
            conn.close()

    def create_connection(self, app=None):
        """Create a fresh database connection for the active backend."""
        cfg = (app or current_app).config
        if self.backend == "mysql":
            return pymysql.connect(
                host=cfg["MYSQL_HOST"],
                port=cfg["MYSQL_PORT"],
                user=cfg["MYSQL_USER"],
                password=cfg["MYSQL_PASSWORD"],
                database=cfg["MYSQL_DATABASE"],
                charset="utf8mb4",
                cursorclass=DictCursor,
                autocommit=False,
            )

        db_path = Path(cfg["SQLITE_DB_PATH"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = _dict_factory
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def get_db(self):
        """Return request-scoped database connection."""
        if "db_conn" not in g:
            g.db_conn = self.create_connection()
        return g.db_conn

    def close_db(self, exception=None):
        """Close request-scoped database connection."""
        conn = g.pop("db_conn", None)
        if conn is not None:
            conn.close()

    def ensure_schema(self, app):
        """Create tables if they do not exist yet."""
        sql_dir = Path(app.root_path) / "sql"
        conn = self.create_connection(app)
        try:
            if self.backend == "mysql":
                schema_text = (sql_dir / "schema.sql").read_text(encoding="utf-8")
                statements = [
                    stmt.strip()
                    for stmt in schema_text.split(";")
                    if stmt.strip()
                    and not stmt.strip().upper().startswith("CREATE DATABASE")
                    and not stmt.strip().upper().startswith("USE ")
                ]
                with conn.cursor() as cur:
                    for stmt in statements:
                        cur.execute(stmt)
                conn.commit()
            else:
                schema_text = (sql_dir / "schema_sqlite.sql").read_text(encoding="utf-8")
                conn.executescript(schema_text)
                conn.commit()
        finally:
            conn.close()

    def fetch_all(self, query: str, params=()):
        """Execute a SELECT query and return all rows as dicts."""
        conn = self.get_db()
        if self.backend == "sqlite":
            cur = conn.execute(_translate_sql_for_sqlite(query), params)
            return cur.fetchall()
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()

    def fetch_one(self, query: str, params=()):
        """Execute a SELECT query and return a single row as dict or None."""
        conn = self.get_db()
        if self.backend == "sqlite":
            cur = conn.execute(_translate_sql_for_sqlite(query), params)
            return cur.fetchone()
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchone()

    def execute(self, query: str, params=(), commit: bool = True) -> int:
        """Execute INSERT/UPDATE/DELETE and return lastrowid (or affected row id)."""
        conn = self.get_db()
        if self.backend == "sqlite":
            cur = conn.execute(_translate_sql_for_sqlite(query), params)
            if commit:
                conn.commit()
            return cur.lastrowid
        with conn.cursor() as cur:
            cur.execute(query, params)
            last_id = cur.lastrowid
        if commit:
            conn.commit()
        return last_id

    def commit(self):
        """Commit current transaction."""
        self.get_db().commit()

    def rollback(self):
        """Roll back current transaction."""
        self.get_db().rollback()


db = DatabaseManager()
