import json
import os
import socket
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from datetime import datetime

HOST = "127.0.0.1"
HTTP_PORT = 3000
SOCKET_PORT = 5000

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_FILE = os.path.join(BASE_DIR, "storage", "data.json")

class MyHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.send_html("templates/index.html")
        elif self.path == "/message.html":
            self.send_html("templates/message.html")
        elif self.path.startswith("/static/"):
            self.send_static()
        else:
            self.send_error_page()

    def do_POST(self):
        if self.path == "/message":
            length = int(self.headers['Content-Length'])
            body = self.rfile.read(length).decode()
            data = parse_qs(body)

            username = data.get("username", [""])[0]
            message = data.get("message", [""])[0]

            self.send_to_socket(username, message)

            self.send_response(302)
            self.send_header("Location", "/message.html")
            self.end_headers()

    def send_html(self, filename):
        filepath = os.path.join(BASE_DIR, filename)
        if not os.path.exists(filepath):
            return self.send_error_page()

        with open(filepath, "rb") as f:
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(f.read())

    def send_static(self):
        filepath = os.path.join(BASE_DIR, self.path.lstrip("/"))
        if not os.path.exists(filepath):
            return self.send_error_page()

        if filepath.endswith(".css"):
            ctype = "text/css"
        elif filepath.endswith(".png"):
            ctype = "image/png"
        else:
            return self.send_error_page()

        with open(filepath, "rb") as f:
            self.send_response(200)
            self.send_header("Content-type", ctype)
            self.end_headers()
            self.wfile.write(f.read())

    def send_error_page(self):
        filepath = os.path.join(BASE_DIR, "templates/error.html")
        self.send_response(404)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        with open(filepath, "rb") as f:
            self.wfile.write(f.read())

    def send_to_socket(self, username, message):
        client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        payload = json.dumps({"username": username, "message": message}).encode()
        client.sendto(payload, (HOST, SOCKET_PORT))
        client.close()

def socket_server():
    os.makedirs("storage", exist_ok=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, SOCKET_PORT))

    while True:
        data, addr = sock.recvfrom(4096)
        message_data = json.loads(data.decode())
        timestamp = str(datetime.now())

        with open(STORAGE_FILE, "r", encoding="utf-8") as f:
            storage = json.load(f)

        storage[timestamp] = message_data

        with open(STORAGE_FILE, "w", encoding="utf-8") as f:
            json.dump(storage, f, indent=2, ensure_ascii=False)

def run_http():
    server = HTTPServer((HOST, HTTP_PORT), MyHandler)
    server.serve_forever()

if __name__ == "__main__":
    threading.Thread(target=run_http).start()
    threading.Thread(target=socket_server).start()
