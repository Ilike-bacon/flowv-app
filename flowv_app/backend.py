import sqlite3
import os
import hashlib

DB_PATH = os.path.join('data', 'flowv.db')

def init_db():
    os.makedirs('data', exist_ok=True)
    os.makedirs('music', exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        email TEXT,
        rating INTEGER DEFAULT 0
    )''')
    
    # Таблица постов
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        author TEXT NOT NULL,
        content TEXT NOT NULL,
        image_url TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Таблица Лайков и Дизлайков
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS reactions (
        user_id TEXT NOT NULL,
        post_id INTEGER NOT NULL,
        type TEXT NOT NULL, -- 'like' или 'dislike'
        PRIMARY KEY (user_id, post_id)
    )''')
    
    # Таблица Друзей (ВК стиль)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS followers (
        follower TEXT NOT NULL,
        following TEXT NOT NULL,
        PRIMARY KEY (follower, following)
    )''')
    
    # Таблица Гостей (ОК стиль)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS guests (
        host TEXT NOT NULL,
        visitor TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (host, visitor)
    )''')
    
    # Таблица комментариев
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id INTEGER NOT NULL,
        author TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')

    # Таблица Личных Сообщений (ЛС)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender TEXT NOT NULL,
        receiver TEXT NOT NULL,
        message TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')
    
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username, password, email=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password_hash, email) VALUES (?, ?, ?)",
                       (username, hash_password(password), email if email else None))
        conn.commit()
        return True
    except sqlite3.IntegrityError: return False
    finally: conn.close()

def check_login(username, password):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ? AND password_hash = ?", (username, hash_password(password)))
    user = cursor.fetchone()
    conn.close()
    return user is not None

def add_post(author, content, image_url=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO posts (author, content, image_url) VALUES (?, ?, ?)", (author, content, image_url))
    conn.commit()
    conn.close()

def set_reaction(username, post_id, react_type):
    """Установка Лайка или Дизлайка"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT type FROM reactions WHERE user_id = ? AND post_id = ?", (username, post_id))
    row = cursor.fetchone()
    if row:
        cursor.execute("DELETE FROM reactions WHERE user_id = ? AND post_id = ?", (username, post_id))
        if row[0] != react_type:
            cursor.execute("INSERT INTO reactions (user_id, post_id, type) VALUES (?, ?, ?)", (username, post_id, react_type))
    else:
        cursor.execute("INSERT INTO reactions (user_id, post_id, type) VALUES (?, ?, ?)", (username, post_id, react_type))
    conn.commit()
    conn.close()

def toggle_follow(follower, following):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM followers WHERE follower = ? AND following = ?", (follower, following))
    if cursor.fetchone(): cursor.execute("DELETE FROM followers WHERE follower = ? AND following = ?", (follower, following))
    else: cursor.execute("INSERT INTO followers (follower, following) VALUES (?, ?)", (follower, following))
    conn.commit()
    conn.close()

def log_visit(host, visitor):
    if host == visitor: return
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO guests (host, visitor, timestamp) VALUES (?, ?, CURRENT_TIMESTAMP)", (host, visitor))
    conn.commit()
    conn.close()

def add_comment(post_id, author, content):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO comments (post_id, author, content) VALUES (?, ?, ?)", (post_id, author, content))
    conn.commit()
    conn.close()

def send_direct_message(sender, receiver, text):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO messages (sender, receiver, message) VALUES (?, ?, ?)", (sender, receiver, text))
    conn.commit()
    conn.close()

def get_direct_messages(user1, user2):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT sender, message, timestamp FROM messages 
        WHERE (sender = ? AND receiver = ?) OR (sender = ? AND receiver = ?)
        ORDER BY id ASC
    ''', (user1, user2, user2, user1))
    msgs = cursor.fetchall()
    conn.close()
    return msgs

def get_all_users():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT username FROM users")
    users = [r[0] for r in cursor.fetchall()]
    conn.close()
    return users

def get_feed_data(filter_by_following=False, current_user=""):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if filter_by_following and current_user:
        cursor.execute('''
            SELECT id, author, content, image_url, timestamp FROM posts 
            WHERE author IN (SELECT following FROM followers WHERE follower = ?) OR author = ?
            ORDER BY id DESC
        ''', (current_user, current_user))
    else:
        cursor.execute("SELECT id, author, content, image_url, timestamp FROM posts ORDER BY id DESC")
    posts = cursor.fetchall()
    feed = []
    for p_id, author, content, img_url, timestamp in posts:
        cursor.execute("SELECT COUNT(*) FROM reactions WHERE post_id = ? AND type = 'like'", (p_id,))
        likes = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM reactions WHERE post_id = ? AND type = 'dislike'", (p_id,))
        dislikes = cursor.fetchone()[0]
        cursor.execute("SELECT type FROM reactions WHERE user_id = ? AND post_id = ?", (current_user, p_id))
        user_react = cursor.fetchone()
        user_react = user_react[0] if user_react else None
        cursor.execute("SELECT 1 FROM followers WHERE follower = ? AND following = ?", (current_user, author))
        is_following = cursor.fetchone() is not None
        cursor.execute("SELECT author, content FROM comments WHERE post_id = ? ORDER BY id ASC", (p_id,))
        comments = cursor.fetchall()
        feed.append({
            'id': p_id, 'author': author, 'content': content, 'img': img_url, 'time': timestamp,
            'likes': likes, 'dislikes': dislikes, 'user_react': user_react, 'is_following': is_following, 'comments': comments
        })
    conn.close()
    return feed
