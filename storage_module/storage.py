# storage/storage.py
from flask import Flask, request, jsonify
import json
import os
import time
import hashlib
import uuid
import requests 
import datetime
import base64
from prometheus_client import generate_latest, Counter, Histogram, Gauge

app = Flask(__name__)
DATA_DIR = '/data'
METADATA_FILE = os.path.join(DATA_DIR, 'mp3_metadata.json')
AUTH_LOG_FILE = os.path.join(DATA_DIR, 'auth_attempts.json')

CONTAINER_API_SECRET = "container-secret-2024"

os.makedirs(DATA_DIR, exist_ok=True)
if not os.path.exists(METADATA_FILE):
    with open(METADATA_FILE, 'w') as f:
        json.dump([], f)
if not os.path.exists(AUTH_LOG_FILE):
    with open(AUTH_LOG_FILE, 'w') as f:
        json.dump([], f)

def load_metadata():
    with open(METADATA_FILE, 'r') as f:
        return json.load(f)

def save_metadata(data):
    with open(METADATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def log_auth_attempt(username, success, ip_address):
    attempt = {
        'timestamp': datetime.datetime.now().isoformat(),
        'username': username,
        'success': success,
        'ip_address': ip_address
    }
    
  
    with open(AUTH_LOG_FILE, 'r+') as f:
        attempts = json.load(f)
        attempts.append(attempt)
        f.seek(0)
        json.dump(attempts, f, indent=2)
    
 
    AUTH_ATTEMPTS_TOTAL.inc()
    if success:
        AUTH_SUCCESSFUL.inc()
    else:
        AUTH_FAILED.inc()


MP3_FILES_COUNTER = Counter('security_mp3_total', 'Total MP3 files processed')
RISK_SCORE_GAUGE = Gauge('security_risk_score', 'Current risk score', ['sender_type'])
FILE_SIZE_HISTOGRAM = Histogram('security_mp3_file_size_bytes', 'Size of uploaded MP3 files')


AUTH_ATTEMPTS_TOTAL = Counter('security_auth_attempts_total', 'Total authentication attempts')
AUTH_SUCCESSFUL = Counter('security_auth_successful', 'Successful authentication attempts')
AUTH_FAILED = Counter('security_auth_failed', 'Failed authentication attempts')

def analyze_mp3(command_text: str, file_size_bytes: int) -> dict:
    dangerous = ['перевод', 'платеж', 'удалить', 'деньги', 'банк', 'взлом', 'пароль', 'кредит', 'счёт']
   
    
    risk_score = 0.0
    found_dangerous = []
    
    cmd_lower = command_text.lower()
    

    for word in dangerous:
        if word in cmd_lower:
            risk_score += 0.6
            found_dangerous.append(word)
    

    if file_size_bytes < 1024:
        risk_score += 0.3
    elif file_size_bytes > 10 * 1024 * 1024: 
        risk_score += 0.2

    risk_score = max(0.0, min(risk_score, 1.0))

    return {
        'risk_score': round(risk_score, 2),
        'file_size_bytes': file_size_bytes,
        'sample_rate': 44100 if file_size_bytes > 5000 else 22050
    }

def add_metadata(command_text, sender_type, device_id, ip_address, audio_data):
    file_size = len(audio_data)
    analysis = analyze_mp3(command_text, file_size)
    
    metadata = {
        'id': str(uuid.uuid4()),
        'filename': f"{sender_type}_{int(time.time())}.mp3",
        'command_text': command_text,
        'sender_info': {
            'sender_type': sender_type,
            'device_id': device_id,
            'ip_address': ip_address
        },
        'risk_score': analysis['risk_score'],
        'hash': hashlib.sha256(audio_data).hexdigest()[:16] + "...",
        'filesize': analysis['file_size_bytes'],
        'audio_features': {
            'sample_rate': analysis['sample_rate']
        },
        'timestamp': datetime.datetime.now().isoformat(),
        'status': 'analyzed'
    }

    current = load_metadata()
    current.append(metadata)
    save_metadata(current)

    MP3_FILES_COUNTER.inc()
    RISK_SCORE_GAUGE.labels(sender_type=sender_type).set(analysis['risk_score'])
    FILE_SIZE_HISTOGRAM.observe(file_size)
    

    if analysis['risk_score'] < 0.6 and sender_type == 'web_user':
        try:
            
            requests.post(
                "http://user_client:5001/notify",
                json={
                    'filename': metadata['filename'],
                    'command_text': command_text
                },
                timeout=2
            )
        except Exception as e:
            print(f"Не удалось уведомить user_client: {e}")
    
    return metadata, analysis['risk_score']


@app.route('/upload', methods=['POST'])
def upload_from_gateway():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data"}), 400
    sender_ip = data.get('sender_ip', request.remote_addr)    
    metadata, risk_score = add_metadata(
        command_text=data.get('command_text', ''),
        sender_type='web_user',
        device_id=f"web_{request.remote_addr}",
        ip_address=sender_ip,
        audio_data=data.get('audio_data_b64', '').encode()
    )
    
    return jsonify({
        'success': True,
        'risk_score': risk_score,
        'recommendation': 'blocked' if risk_score >= 0.5 else 'allowed'
    })


@app.route('/auth/attempt', methods=['POST'])
def receive_auth_attempt():
 
    data = request.get_json()
    username = data.get('username', 'unknown')
    success = data.get('success', False)
    ip_address = data.get('ip_address', request.remote_addr)
    
    log_auth_attempt(username, success, ip_address)
    
    return jsonify({"status": "logged"}), 200


@app.route('/files', methods=['GET'])
def get_files():
    return jsonify(load_metadata()[-20:])

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': 'text/plain'}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002)