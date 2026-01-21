from flask import Flask, request, jsonify, render_template_string
import requests
import os
import time
from collections import defaultdict
from threading import Lock

app = Flask(__name__)

last_upload_times = defaultdict(float)
upload_lock = Lock()
UPLOAD_COOLDOWN = 5 

STORAGE_SERVICE_URL = os.getenv('STORAGE_SERVICE_URL', 'http://storage:5002')

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Security Pattern - Загрузка MP3</title>
    <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22><text y=%2214%22 font-size=%2216%22>📤</text></svg>">
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        .upload-container {
            background: white;
            border-radius: 16px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
            width: 100%;
            max-width: 600px;
            padding: 40px;
            text-align: center;
        }
        h1 {
            color: #2c3e50;
            margin-bottom: 10px;
            font-size: 28px;
        }
        .subtitle {
            color: #7f8c8d;
            margin-bottom: 30px;
            font-size: 16px;
        }
        
        .upload-area {
            border: 2px dashed #3498db;
            border-radius: 12px;
            padding: 30px 20px;
            margin-bottom: 25px;
            background: #f8fbff;
            transition: all 0.3s ease;
            cursor: pointer;
        }
        .upload-area:hover {
            background: #e3f2fd;
            border-color: #2980b9;
        }
        .upload-icon {
            font-size: 48px;
            color: #3498db;
            margin-bottom: 15px;
        }
        .upload-text {
            color: #2c3e50;
            font-weight: 600;
            margin-bottom: 5px;
        }
        .upload-hint {
            color: #7f8c8d;
            font-size: 14px;
        }
        #file-input {
            display: none;
        }
        #file-name {
            margin-top: 10px;
            font-size: 14px;
            color: #27ae60;
            font-weight: 600;
        }
        
        .form-group {
            margin-bottom: 20px;
            text-align: left;
        }
        label {
            display: block;
            margin-bottom: 8px;
            color: #2c3e50;
            font-weight: 600;
            text-align: left;
        }
        input[type="text"] {
            width: 100%;
            padding: 14px;
            border: 2px solid #ddd;
            border-radius: 8px;
            font-size: 16px;
            transition: border-color 0.3s;
        }
        input[type="text"]:focus {
            outline: none;
            border-color: #3498db;
        }
        
        .upload-btn {
            background: linear-gradient(to right, #3498db, #2c3e50);
            color: white;
            border: none;
            border-radius: 8px;
            padding: 16px 24px;
            font-size: 18px;
            font-weight: 600;
            cursor: pointer;
            width: 100%;
            transition: transform 0.2s, box-shadow 0.2s;
            margin-top: 10px;
        }
        .upload-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(52, 152, 219, 0.4);
        }
        .upload-btn:active {
            transform: translateY(0);
        }
        
        #result {
            margin-top: 25px;
            padding: 15px;
            border-radius: 8px;
            font-weight: 600;
            display: none;
        }
        .result-success {
            background: #d4edda;
            color: #155724;
            display: block;
        }
        .result-error {
            background: #f8d7da;
            color: #721c24;
            display: block;
        }
        
        .back-link {
            display: inline-block;
            margin-top: 25px;
            color: #3498db;
            text-decoration: none;
            font-weight: 600;
            transition: color 0.2s;
        }
        .back-link:hover {
            color: #2980b9;
            text-decoration: underline;
        }
        
        .footer {
            margin-top: 30px;
            color: #7f8c8d;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="upload-container">
        <h1>📤 Загрузка голосовой команды</h1>
        <p class="subtitle">Анализ на предмет несанкционированного доступа</p>
        
        <div class="upload-area" onclick="document.getElementById('file-input').click();">
            <div class="upload-icon">📁</div>
            <div class="upload-text">Выберите MP3 файл</div>
            <div class="upload-hint">Поддерживаются файлы формата .mp3</div>
            <input type="file" id="file-input" name="mp3_file" accept=".mp3" required>
            <div id="file-name"></div>
        </div>
        
        <div class="form-group">
            <label for="command_text">Текст голосовой команды</label>
            <input type="text" id="command_text" name="command_text" placeholder="Например: 'открой калькулятор'" required>
        </div>
        
        <button class="upload-btn" onclick="uploadFile()">Анализировать команду</button>
        
        <div id="result"></div>
        
        <a href="http://localhost:5000" class="back-link" target="_blank">Вернуться к панели мониторинга</a>
        
        <div class="footer">
            Система защиты голосовых помощников
        </div>
    </div>

    <script>
        
        document.getElementById('file-input').addEventListener('change', function(e) {
            const fileName = e.target.files[0] ? e.target.files[0].name : '';
            document.getElementById('file-name').textContent = fileName;
        });

        async function uploadFile() {
            const fileInput = document.getElementById('file-input');
            const commandInput = document.getElementById('command_text');
            const resultDiv = document.getElementById('result');
            
            if (!fileInput.files[0]) {
                resultDiv.className = 'result-error';
                resultDiv.textContent = 'Пожалуйста, выберите MP3 файл.';
                resultDiv.style.display = 'block';
                return;
            }
            
            if (!commandInput.value.trim()) {
                resultDiv.className = 'result-error';
                resultDiv.textContent = 'Пожалуйста, введите текст команды.';
                resultDiv.style.display = 'block';
                return;
            }

            const formData = new FormData();
            formData.append('mp3_file', fileInput.files[0]);
            formData.append('command_text', commandInput.value.trim());

            try {
                resultDiv.className = '';
                resultDiv.textContent = 'Анализ команды...';
                resultDiv.style.display = 'block';
                
                const response = await fetch('/api/upload-real', {
                    method: 'POST',
                    body: formData
                });
                
                const data = await response.json();
                
                if (data.success) {
                    resultDiv.className = 'result-success';
                    resultDiv.innerHTML = `Успех! Оценка риска: <strong>${data.risk_score}</strong><br>
                    Рекомендация: <strong>${data.recommendation === 'blocked' ? 'ЗАБЛОКИРОВАНО' : 'РАЗРЕШЕНО'}</strong>`;
                } else {
                    resultDiv.className = 'result-error';
                    resultDiv.innerHTML = `Ошибка: <strong>${data.error}</strong>`;
                }
                
            } catch (error) {
                resultDiv.className = 'result-error';
                resultDiv.textContent = `Сетевая ошибка: ${error.message}`;
                resultDiv.style.display = 'block';
            }
        }
    </script>
</body>
</html>
'''

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

def check_upload_cooldown(client_ip):
    
    current_time = time.time()
    
    with upload_lock:
        last_time = last_upload_times.get(client_ip, 0)
        
        if current_time - last_time < UPLOAD_COOLDOWN:
            wait_time = UPLOAD_COOLDOWN - int(current_time - last_time)
            return False, wait_time
        
     
        last_upload_times[client_ip] = current_time
        return True, 0

@app.route('/api/upload-real', methods=['POST'])
def api_upload_real():
    if 'mp3_file' not in request.files:
        return jsonify({'success': False, 'error': 'Файл не выбран'}), 400

    # Получаем реальный файл
    mp3_file = request.files['mp3_file']
    command_text = request.form.get('command_text', 'default command')
    sender_ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    
    try:
        # Читаем байты файла
        audio_bytes = mp3_file.read()
        
        # Кодируем в base64 для передачи через JSON
        import base64
        audio_data_b64 = base64.b64encode(audio_bytes).decode('utf-8')
        
        # Отправляем реальные данные
        resp = requests.post(
            f"{STORAGE_SERVICE_URL}/upload",
            json={
                'command_text': command_text,
                'audio_data_b64': audio_data_b64,  # ← РЕАЛЬНЫЕ ДАННЫЕ ФАЙЛА
                'device_id': 'web_user',
                'sender_ip': sender_ip
            }
        )
        return resp.json(), resp.status_code
    except Exception as e:
        with upload_lock:
            if sender_ip in last_upload_times:
                del last_upload_times[sender_ip]
        
        return jsonify({'success': False, 'error': f'Ошибка обработки файла: {str(e)}'}), 500

@app.route('/api/upload-status', methods=['GET'])
def get_upload_status():
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    if ',' in client_ip:
        client_ip = client_ip.split(',')[0].strip()
    
    current_time = time.time()
    last_time = last_upload_times.get(client_ip, 0)
    
    if current_time - last_time < UPLOAD_COOLDOWN:
        wait_time = UPLOAD_COOLDOWN - int(current_time - last_time)
        return jsonify({
            'on_cooldown': True,
            'wait_time': wait_time,
            'last_upload': last_time,
            'current_time': current_time
        })
    
    return jsonify({
        'on_cooldown': False,
        'wait_time': 0,
        'last_upload': last_time if last_time > 0 else None
    })

if __name__ == '__main__':
    print(f"Сервис создания файлов запущен. Ограничение: {UPLOAD_COOLDOWN} секунд между загрузками.")
    app.run(host='0.0.0.0', port=5005, debug=True)