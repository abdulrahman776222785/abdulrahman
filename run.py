import os
import sys
import subprocess
import webbrowser
import socket

def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('127.0.0.1', port)) == 0

def run_server():
    port = 8000
    if is_port_in_use(port):
        print("الخادم يعمل بالفعل على المنفذ 8000. افتح http://127.0.0.1:8000 في المتصفح.")
        webbrowser.open(f'http://127.0.0.1:{port}')
        return
    
    # Change to the project directory
    project_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_dir)
    
    # Open browser in Chrome if available, else default
    url = f'http://127.0.0.1:{port}'
    try:
        webbrowser.get('chrome').open(url)
    except:
        webbrowser.open(url)
    
    # Run the Django server
    subprocess.run([sys.executable, 'manage.py', 'runserver', f'0.0.0.0:{port}'])

if __name__ == '__main__':
    run_server()