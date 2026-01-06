
from flask import Flask, request
import sys

app = Flask(__name__)

@app.route('/notify', methods=['POST'])
def notify_file_received():
 
    data = request.get_json() or {}
    filename = data.get('filename', 'unknown')
    command = data.get('command_text', 'no command')
    
  
    print(f"\n✅ [USER CLIENT] ФАЙЛ ПОЛУЧЕН ДЛЯ ИСПОЛНЕНИЯ!", flush=True)
    print(f"    Имя файла: {filename}", flush=True)
    print(f"    Команда:   {command}", flush=True)
    print("-" * 50, flush=True)
    
    
    return '{"status": "notified"}', 200, {'Content-Type': 'application/json'}

if __name__ == '__main__':
    print("🚀 [USER CLIENT] Запущен. Ожидаю уведомления от storage на /notify", flush=True)
    app.run(host='0.0.0.0', port=5001)