import os
import json
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, jsonify, g, send_from_directory

app = Flask(__name__)
app.config['SECRET_KEY'] = 'mbrowser_secret_key_2024'
app.config['DATABASE'] = 'mbrowser.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(app.config['DATABASE'])
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        # Create bookmarks table
        cursor.execute(
            'CREATE TABLE IF NOT EXISTS bookmarks ('
            'id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'title TEXT NOT NULL, '
            'url TEXT NOT NULL, '
            'created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)'
        )
        # Create history table
        cursor.execute(
            'CREATE TABLE IF NOT EXISTS history ('
            'id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'url TEXT NOT NULL, '
            'visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)'
        )
        db.commit()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/bookmarks', methods=['GET', 'POST'])
def bookmarks():
    db = get_db()
    cursor = db.cursor()
    if request.method == 'POST':
        data = request.json
        cursor.execute('INSERT INTO bookmarks (title, url) VALUES (?, ?)',
                       (data.get('title'), data.get('url')))
        db.commit()
        return jsonify({'status': 'success'}), 201
    else:
        cursor.execute('SELECT * FROM bookmarks ORDER BY created_at DESC')
        rows = cursor.fetchall()
        return jsonify([dict(row) for row in rows])

@app.route('/api/history', methods=['GET'])
def history():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM history ORDER BY visited_at DESC LIMIT 50')
    rows = cursor.fetchall()
    return jsonify([dict(row) for row in rows])

@app.route('/api/history', methods=['POST'])
def add_history():
    db = get_db()
    cursor = db.cursor()
    data = request.json
    cursor.execute('INSERT INTO history (url) VALUES (?)', (data.get('url'),))
    db.commit()
    return jsonify({'status': 'success'}), 201

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
