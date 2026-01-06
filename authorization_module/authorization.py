from flask import Flask, request, render_template_string, session, redirect, url_for
import requests
import os
import json

app = Flask(__name__)
app.secret_key = 'super-secret-key-for-auth-2025'

STORAGE_SERVICE_URL = os.getenv('STORAGE_SERVICE_URL', 'http://storage:5002')
TRUSTED_USERS_FILE = '/shared_data/trusted_users.json'

def load_trusted_users():  
    if os.path.exists(TRUSTED_USERS_FILE):
        with open(TRUSTED_USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def check_user(username, password): 
    users = load_trusted_users()
    if username in users and users[username]['password'] == password:
        return True
    return False

def send_auth_attempt_to_storage(username, success):
   
    try:
        requests.post(
            f"{STORAGE_SERVICE_URL}/auth/attempt",
            json={
                'username': username,
                'success': success,
                'ip_address': request.remote_addr
            },
            timeout=2
        )
    except Exception as e:
        print(f"Не удалось отправить данные об авторизации в storage: {e}")

def format_filesize(value):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if value < 1024.0:
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} TB"

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Security Pattern - Авторизация</title>
    <style>
        body { font-family: Arial, 
            sans-serif; 
            max-width: 1200px; 
            margin: 0 auto; 
            padding: 20px; 
            background: #f5f5f5; }
        .container { background: white; 
            padding: 20px; 
            border-radius: 8px; 
            box-shadow: 0 1px 6px rgba(0,0,0,0.1); }
        .login-form { max-width: 400px; 
            margin: 100px auto; padding: 20px;
            border: 1px solid #ddd; 
            border-radius: 8px; }
        .login-form input { 
            width: 100%; 
            padding: 10px;
            margin: 10px 0; 
            box-sizing: border-box; }
        .login-form button { 
        width: 100%; 
        padding: 10px; 
        background: #3498db; 
        color: white; 
        border: none; 
        border-radius: 4px; 
        cursor: pointer; }
        .alert { padding: 10px; 
            background: #e74c3c; 
            color: white; 
            border-radius: 4px; 
            margin: 10px 0; }
        table { width: 100%; 
            border-collapse: collapse; 
            margin-top: 20px; }
        th, td { padding: 12px; 
        text-align: left; 
        border-bottom: 1px solid #ddd; }
        th { background-color: #3498db; 
            color: white; }
        .risk-high { background-color: #ffebee; 
            color: #c62828; }
        .risk-medium { background-color: #fff8e1; 
            color: #ff8f00; }
        .risk-low { background-color: #e8f5e8; 
            color: #2e7d32; }
        .no-data { text-align: center; 
            padding: 20px; 
            color: #7f8c8d; }
        .header { display: flex; 
            justify-content: space-between; 
            align-items: center; 
            margin-bottom: 20px; }
        .btn { display: inline-block; 
            padding: 8px 15px; 
            color: white; 
            text-decoration: none; 
            border-radius: 4px; 
            margin: 0 5px; }
        .btn-upload { background: #2ecc71; }
        .btn-prom { background: #8e44ad; }
        .btn-metrics { background: #2c3e50; }
    </style>
</head>
<body>
    <div class="container">
        {% if logged_in %}
        <div class="header">
            <h1>Панель мониторинга</h1>
            <div>
                Привет, {{ username }}! |
                <a href="/logout" style="color: #e74c3c; text-decoration: none;">Выйти</a>
            </div>
        </div>
        <p style="text-align: center; margin: 20px 0;">
            <a href="http://localhost:5005" target="_blank" class="btn btn-upload">📤 Загрузить файл</a>
            <a href="http://localhost:9070" target="_blank" class="btn btn-prom">📊 Prometheus</a>
            <a href="http://localhost:5002/metrics" target="_blank" class="btn btn-metrics">📈 Метрики</a>
    
        </p>
        
        {% if files %}
        <table>
            <thead>
                <tr>
                    <th>Команда</th>
                    <th>Отправитель</th>
                    <th>IP</th>
                    <th>Вес</th>
                    <th>Риск</th>
                    <th>Время</th>
                </tr>
            </thead>
            <tbody>
                {% for f in files %}
                <tr class="risk-{% if f.risk_score >= 0.7 %}high{% elif f.risk_score >= 0.3 %}medium{% else %}low{% endif %}">
                    <td><strong>{{ f.command_text }}</strong></td>
                    <td>{{ f.sender_info.sender_type }}</td>
                    <td>{{ f.sender_info.ip_address }}</td>
                    <td>{{ f.filesize|filesizeformat }}</td>
                    <td>{{ "%.2f"|format(f.risk_score) }}</td>
                    <td>{{ f.timestamp[:19].replace("T", " ") }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        {% else %}
        <div class="no-data">Нет данных. Загрузите файл через <a href="http://localhost:5005">форму</a>.</div>
        {% endif %}
        
        {% else %}
        <div class="login-form">
            <h2>Вход в систему</h2>
            {% if error %}
            <div class="alert">{{ error }}</div>
            {% endif %}
            <form method="POST">
                <input type="text" name="username" placeholder="Имя пользователя" required>
                <input type="password" name="password" placeholder="Пароль" required>
                <button type="submit">Войти</button>
            </form>
            <p style="margin-top: 15px; font-size: 14px; color: #7f8c8d;">
                Стандартные данные: <code>admin / admin</code>
            </p>
        </div>
        {% endif %}
    </div>
</body>
</html>
'''

@app.template_filter('filesizeformat')
def filesizeformat(value):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if value < 1024.0:
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} TB"

@app.route('/')
def home():
    if not session.get('logged_in'):
        return render_template_string(HTML_TEMPLATE, logged_in=False)
    
    try:
        resp = requests.get(f"{STORAGE_SERVICE_URL}/files", timeout=3)
        files = resp.json() if resp.status_code == 200 else []
    except:
        files = []
    
    return render_template_string(
        HTML_TEMPLATE,
        logged_in=True,
        username=session['username'],
        files=files
    )

@app.route('/', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    
    is_valid = check_user(username, password)
    send_auth_attempt_to_storage(username, is_valid)
    
    if is_valid:
        session['logged_in'] = True
        session['username'] = username
        return redirect('/')
    else:
        return render_template_string(HTML_TEMPLATE, logged_in=False, error="Неверный логин или пароль")

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    if not os.path.exists(TRUSTED_USERS_FILE):
        os.makedirs(os.path.dirname(TRUSTED_USERS_FILE), exist_ok=True)
        with open(TRUSTED_USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump({
                "admin": {"password": "admin"},
                "user": {"password": "user"}
            }, f, indent=2, ensure_ascii=False)
        print(f"Создан файл пользователей: {TRUSTED_USERS_FILE}")
    
    app.run(host='0.0.0.0', port=5000)