import flet as ft
import threading
import socket
import json
import time
from cryptography.fernet import Fernet
import os

# ========== 1. 密钥与加密模块 ==========
KEY_FILE = "starpost.key"
def load_or_create_key():
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "rb") as f: return f.read()
    key = Fernet.generate_key()
    with open(KEY_FILE, "wb") as f: f.write(key)
    return key

cryptor = Fernet(load_or_create_key())

# ========== 2. P2P 通信核心 ==========
class StarPostNode:
    def __init__(self, port=9999):
        self.port = port
        self.connected = False
        self.socket = None
        self.on_message = None  # 回调函数

    def start_listener(self):
        """启动监听线程"""
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("0.0.0.0", self.port))
            s.listen()
            while True:
                conn, addr = s.accept()
                with conn:
                    while True:
                        data = conn.recv(4096)
                        if not data: break
                        try:
                            decrypted = cryptor.decrypt(data).decode()
                            if self.on_message:
                                self.on_message(addr, json.loads(decrypted))
                        except: pass

    def send(self, ip, text):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((ip, self.port))
                msg = {"text": text, "time": time.time()}
                s.sendall(cryptor.encrypt(json.dumps(msg).encode()))
                return True
        except: return False

# ========== 3. UI 界面 (对应示例图3) ==========
def main(page: ft.Page):
    page.title = "StarPost 星驿"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0f172a"
    page.padding = 0

    node = StarPostNode()
    
    # UI 组件定义
    chat_log = ft.ListView(expand=True, spacing=10, padding=20)
    msg_input = ft.TextField(hint_text="输入消息（端到端加密）", expand=True, border_radius=20, 
                             bgcolor="#1e293b", border_color="#334155")
    
    def add_msg(role, text):
        chat_log.controls.append(
            ft.Container(
                content=ft.Text(text),
                padding=10,
                border_radius=10,
                bgcolor="#1e40af" if role == "me" else "#334155",
                alignment=ft.alignment.center_left if role == "me" else ft.alignment.center_right
            )
        )
        page.update()

    def handle_receive(addr, msg):
        add_msg("peer", f"[{addr[0]}]: {msg['text']}")

    node.on_message = handle_receive
    node.start_listener()

    def send_click(e):
        if msg_input.value:
            # 这里简化处理，实际应指定目标IP
            add_msg("me", msg_input.value) 
            msg_input.value = ""
            page.update()

    # 布局构建
    sidebar = ft.Container(
        content=ft.Column([
            ft.Text("StarPost 星驿", size=20, weight=ft.FontWeight.BOLD, color="white"),
            ft.Divider(),
            ft.ListTile(title=ft.Text("节点 A"), subtitle=ft.Text("等待 P2P 连接...", size=10)),
            ft.ListTile(title=ft.Text("节点 B"), subtitle=ft.Text("公钥: 0x92a7...", size=10)),
        ], expand=True),
        width=250, bgcolor="#1e293b", padding=10
    )

    chat_area = ft.Container(
        content=ft.Column([
            ft.Container(content=ft.Text("节点 A  P2P 未连接", color="gray"), padding=10),
            chat_log,
            ft.Row([msg_input, ft.Button("发送", on_click=send_click, bgcolor="#3b82f6", color="white")], padding=10)
        ], expand=True),
        expand=True
    )

    page.add(ft.Row([sidebar, chat_area], expand=True))

ft.app(target=main)
