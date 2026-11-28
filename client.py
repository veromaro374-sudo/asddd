import os
import threading
from socket import *
from customtkinter import *


class MainWindow(CTk):
    def __init__(self):
        super().__init__()

        self.geometry('400x300')
        self.title("Мій чат")

        self.history_file = "chat_history.txt"
        self.username = "Artem"
        self.is_show_menu = False
        self.menu_width = 30

        # Поле чату
        self.chat_field = CTkTextbox(
            self,
            font=('Arial', 14, 'bold'),
            state='disabled'
        )
        self.chat_field.place(x=self.menu_width, y=0)

        # Поле вводу
        self.message_entry = CTkEntry(
            self,
            placeholder_text='Введіть повідомлення:',
            height=40
        )
        self.message_entry.bind('<Return>', lambda event: self.send_message())

        # Кнопка відправки
        self.send_button = CTkButton(
            self,
            text='>',
            width=50,
            height=40,
            command=self.send_message
        )

        # Меню (створюємо після чату, щоб воно було поверх нього)
        self.menu_frame = CTkFrame(self, width=self.menu_width, height=300)
        self.menu_frame.pack_propagate(False)
        self.menu_frame.place(x=0, y=0)

        self.btn = CTkButton(
            self,
            text='▶️',
            command=self.toggle_show_menu,
            width=30
        )
        self.btn.place(x=0, y=0)

        # Підключення до сервера
        self.sock = socket(AF_INET, SOCK_STREAM)
        try:
            self.sock.connect(('localhost', 8080))
            threading.Thread(target=self.recv_message, daemon=True).start()
        except Exception as e:
            self.add_message(f"Помилка підключення: {e}", save=False)

        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Прив'язуємо оновлення розмірів до зміни вікна замість нескінченного циклу
        self.bind("<Configure>", self.update_layout)

        # Завантажуємо історію з невеликою затримкою, коли вікно вже готове
        self.after(100, self.load_history)

    def load_history(self):
        if os.path.exists(self.history_file):
            with open(self.history_file, "r", encoding="utf-8") as file:
                history = file.read()
                if history:
                    self.chat_field.configure(state='normal')
                    self.chat_field.insert('end', history)
                    self.chat_field.configure(state='disabled')
                    self.chat_field.see('end')

    def toggle_show_menu(self):
        self.is_show_menu = not self.is_show_menu

        if self.is_show_menu:
            self.btn.configure(text='◀️')

            self.label = CTkLabel(self.menu_frame, text='Імʼя')
            self.label.pack(pady=(40, 5))

            self.entry = CTkEntry(self.menu_frame, width=160)
            self.entry.insert(0, self.username)
            self.entry.pack(pady=5)

            self.save_btn = CTkButton(
                self.menu_frame,
                text="Зберегти",
                command=self.change_username
            )
            self.save_btn.pack(pady=5)
        else:
            self.btn.configure(text='▶️')
            for widget in self.menu_frame.winfo_children():
                widget.destroy()

        self.animate_menu()

    def change_username(self):
        new_name = self.entry.get().strip()
        if new_name:
            self.username = new_name

    def animate_menu(self):
        if self.is_show_menu and self.menu_width < 200:
            self.menu_width = min(self.menu_width + 10, 200)
            self.update_layout()
            self.after(10, self.animate_menu)
        elif not self.is_show_menu and self.menu_width > 30:
            self.menu_width = max(self.menu_width - 10, 30)
            self.update_layout()
            self.after(10, self.animate_menu)

    def update_layout(self, event=None):
        w = self.winfo_width()
        h = self.winfo_height()

        if w <= 1 or h <= 1:
            return

        self.menu_frame.configure(width=self.menu_width, height=h)

        chat_width = max(100, w - self.menu_width)
        chat_height = max(100, h - 40)

        self.chat_field.place(x=self.menu_width, y=0)
        self.chat_field.configure(width=chat_width, height=chat_height)

        self.send_button.place(x=w - 50, y=h - 40)
        self.message_entry.place(x=self.menu_width, y=h - 40)
        self.message_entry.configure(width=max(50, w - self.menu_width - 50))

    def add_message(self, text, save=True):
        self.chat_field.configure(state='normal')
        self.chat_field.insert('end', text + '\n')
        self.chat_field.configure(state='disabled')
        self.chat_field.see('end')

        if save:
            with open(self.history_file, "a", encoding="utf-8") as file:
                file.write(text + '\n')

    def send_message(self):
        message = self.message_entry.get().strip()
        if message:
            data = f"{self.username}@{message}\n"
            try:
                self.sock.sendall(data.encode('utf-8'))
                self.add_message(f"Я: {message}")
            except Exception as e:
                self.add_message(f"Помилка відправки: {e}", save=False)

            self.message_entry.delete(0, END)

    def recv_message(self):
        buffer = ""
        while True:
            try:
                data = self.sock.recv(4096).decode('utf-8')
                if not data:
                    break
                buffer += data
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    if '@' in line:
                        name, message = line.split('@', 1)
                        self.after(0, self.add_message, f"{name}: {message}")
            except Exception:
                break

    def on_close(self):
        try:
            self.sock.shutdown(SHUT_RDWR)
            self.sock.close()
        except OSError:
            pass
        self.destroy()


win = MainWindow()
win.mainloop()
