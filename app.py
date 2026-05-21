from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from database import get_db, init_db
from datetime import datetime

app = Flask(__name__)
CORS(app)

# تهيئة قاعدة البيانات
init_db()

# ========================
# دوال مساعدة
# ========================
def add_session_log(username, action):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO sessions (username, action, time)
        VALUES (?, ?, ?)
    ''', (username, action, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

# ========================
# صفحات الواجهة
# ========================
@app.route('/')
def index():
    return render_template('index.html')

# ========================
# API
# ========================
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))
    user = cursor.fetchone()
    
    if user:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute('UPDATE users SET last_login = ?, last_active = ? WHERE id = ?', (now, now, user['id']))
        conn.commit()
        add_session_log(username, "تسجيل دخول")
        conn.close()
        return jsonify({
            'success': True,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'role': user['role'],
                'last_login': now
            }
        })
    conn.close()
    return jsonify({'success': False, 'message': 'خطأ في اسم المستخدم أو كلمة المرور'})

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    email = data.get('email')
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
    if cursor.fetchone():
        conn.close()
        return jsonify({'success': False, 'message': 'اسم المستخدم موجود بالفعل'})
    
    cursor.execute('''
        INSERT INTO users (username, password, email, role)
        VALUES (?, ?, ?, 'user')
    ''', (username, password, email))
    conn.commit()
    add_session_log(username, "تسجيل حساب جديد")
    conn.close()
    return jsonify({'success': True})

@app.route('/api/users', methods=['GET'])
def get_users():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, email, role, last_login, last_active FROM users')
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(users)

@app.route('/api/users', methods=['POST'])
def add_user():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    email = data.get('email')
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
    if cursor.fetchone():
        conn.close()
        return jsonify({'success': False, 'message': 'اسم المستخدم موجود'})
    
    cursor.execute('''
        INSERT INTO users (username, password, email, role)
        VALUES (?, ?, ?, 'user')
    ''', (username, password, email))
    conn.commit()
    add_session_log(username, "تم إنشاء الحساب بواسطة المدير")
    conn.close()
    return jsonify({'success': True})

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT username FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    if user:
        cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
        add_session_log(user['username'], "تم حذف الحساب")
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/users/<int:user_id>/role', methods=['PUT'])
def update_user_role(user_id):
    data = request.json
    new_role = data.get('role')
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET role = ? WHERE id = ?', (new_role, user_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/clients', methods=['GET'])
def get_clients():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, name, company, date_added FROM clients')
    clients = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(clients)

@app.route('/api/clients', methods=['POST'])
def add_client():
    data = request.json
    name = data.get('name')
    company = data.get('company')
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO clients (name, company, date_added)
        VALUES (?, ?, ?)
    ''', (name, company, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/clients/<int:client_id>', methods=['DELETE'])
def delete_client(client_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM clients WHERE id = ?', (client_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, action, time FROM sessions ORDER BY id DESC LIMIT 50')
    sessions = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(sessions)

if __name__ == '__main__':
    app.run(debug=True)