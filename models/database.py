"""
Database layer using sqlite3.
Tables: texts, words, corpus_stats
Idioms are managed by IdiomAnalyzer from CSV (not stored in DB).
"""

import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

DB_PATH = Path(__file__).parent / "corpus.db"


def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS texts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            filename TEXT,
            content TEXT NOT NULL,
            topic TEXT DEFAULT 'music',
            language TEXT DEFAULT 'en',
            total_words INTEGER DEFAULT 0,
            unique_words INTEGER DEFAULT 0,
            unique_lemmas INTEGER DEFAULT 0,
            total_sentences INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text_id INTEGER NOT NULL,
            word_form TEXT NOT NULL,
            lemma TEXT NOT NULL,
            pos TEXT DEFAULT '',
            frequency INTEGER DEFAULT 1,
            FOREIGN KEY (text_id) REFERENCES texts(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_words_text ON words(text_id);
        CREATE INDEX IF NOT EXISTS idx_words_lemma ON words(lemma);
        CREATE INDEX IF NOT EXISTS idx_words_form ON words(word_form);

        CREATE TABLE IF NOT EXISTS corpus_stats (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            total_texts INTEGER DEFAULT 0,
            total_words INTEGER DEFAULT 0,
            updated_at TEXT
        );

        INSERT OR IGNORE INTO corpus_stats(id, total_texts, total_words, updated_at)
        VALUES (1, 0, 0, datetime('now'));
        """)
        conn.commit()


def save_text(title, content, filename, stats, words):
    now = datetime.now().isoformat()
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO texts(title, filename, content, created_at, updated_at,
               total_words, unique_words, unique_lemmas, total_sentences)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (title, filename, content, now, now,
             stats.get("total_words", 0), stats.get("unique_words", 0),
             stats.get("unique_lemmas", 0), stats.get("total_sentences", 0))
        )
        text_id = cur.lastrowid
        if words:
            conn.executemany(
                "INSERT INTO words(text_id, word_form, lemma, pos, frequency) VALUES (?,?,?,?,?)",
                [(text_id, w["word_form"], w["lemma"], w.get("pos", ""), w["frequency"])
                 for w in words]
            )
        conn.execute(
            "UPDATE corpus_stats SET total_texts=total_texts+1, total_words=total_words+?, updated_at=? WHERE id=1",
            (stats.get("total_words", 0), now)
        )
        conn.commit()
    return text_id


def get_all_texts():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM texts ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def get_text(text_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM texts WHERE id=?", (text_id,)).fetchone()
        return dict(row) if row else None


def delete_text(text_id):
    with get_db() as conn:
        w = conn.execute("SELECT total_words FROM texts WHERE id=?", (text_id,)).fetchone()
        conn.execute("DELETE FROM texts WHERE id=?", (text_id,))
        if w:
            conn.execute(
                "UPDATE corpus_stats SET total_texts=total_texts-1, total_words=total_words-? WHERE id=1",
                (w[0],)
            )
        conn.commit()
    return True


def get_words_for_text(text_id, search="", sort="word_form", order="asc"):
    valid_sorts = {"word_form", "lemma", "frequency", "pos"}
    sort = sort if sort in valid_sorts else "word_form"
    order = "ASC" if order == "asc" else "DESC"
    with get_db() as conn:
        if search:
            rows = conn.execute(
                f"SELECT * FROM words WHERE text_id=? AND (word_form LIKE ? OR lemma LIKE ?) ORDER BY {sort} {order}",
                (text_id, f"%{search}%", f"%{search}%")
            ).fetchall()
        else:
            rows = conn.execute(
                f"SELECT * FROM words WHERE text_id=? ORDER BY {sort} {order}",
                (text_id,)
            ).fetchall()
        return [dict(r) for r in rows]


def get_corpus_word_frequencies(limit=50):
    with get_db() as conn:
        rows = conn.execute(
            """SELECT lemma, pos, SUM(frequency) as total_freq, COUNT(DISTINCT text_id) as in_texts
               FROM words GROUP BY lemma ORDER BY total_freq DESC LIMIT ?""",
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_corpus_stats():
    with get_db() as conn:
        text_count = conn.execute("SELECT COUNT(*) as c FROM texts").fetchone()["c"]
        word_count = conn.execute("SELECT SUM(total_words) as s FROM texts").fetchone()["s"] or 0
        unique_lemmas = conn.execute("SELECT COUNT(DISTINCT lemma) as c FROM words").fetchone()["c"]
        return {
            "total_texts": text_count,
            "total_words": word_count,
            "unique_lemmas": unique_lemmas,
        }


def update_word_morphology(word_id, pos):
    with get_db() as conn:
        conn.execute("UPDATE words SET pos=? WHERE id=?", (pos.strip(), word_id))
        conn.commit()


def search_corpus(query):
    """
    Поиск подстроки по всему корпусу.
    Ищет в: заголовке текста, содержимом, словоформах и леммах.
    """
    q = f"%{query}%"
    results = []

    with get_db() as conn:
        # 1. Поиск по содержимому текстов
        texts = conn.execute(
            "SELECT id, title, content FROM texts WHERE title LIKE ? OR content LIKE ?",
            (q, q)
        ).fetchall()

        for t in texts:
            content = t["content"]
            query_lower = query.lower()
            content_lower = content.lower()
            occurrences = []
            start = 0
            while True:
                pos = content_lower.find(query_lower, start)
                if pos == -1:
                    break
                ctx_start = max(0, pos - 80)
                ctx_end = min(len(content), pos + len(query) + 80)
                snippet = content[ctx_start:ctx_end].replace('\n', ' ')
                if ctx_start > 0:
                    snippet = '...' + snippet
                if ctx_end < len(content):
                    snippet = snippet + '...'
                occurrences.append({"position": pos, "snippet": snippet})
                start = pos + 1
                if len(occurrences) >= 5:
                    break

            results.append({
                "text_id": t["id"],
                "text_title": t["title"],
                "occurrences": occurrences,
                "count": len(occurrences),
            })

        # 2. Поиск по словоформам и леммам
        words = conn.execute(
            """SELECT w.word_form, w.lemma, w.pos, w.frequency, w.text_id, t.title as text_title
               FROM words w JOIN texts t ON w.text_id = t.id
               WHERE w.word_form LIKE ? OR w.lemma LIKE ?
               ORDER BY w.frequency DESC""",
            (q, q)
        ).fetchall()
        word_results = [dict(w) for w in words]

    return results, word_results