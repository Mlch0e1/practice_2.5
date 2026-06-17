import sqlite3
import tkinter as tk
from tkinter import messagebox
import requests
import os

URL = "https://www.cbr-xml-daily.ru/daily_json.js"
DB_PATH = "resource/currency.db"


class Database:
    def __init__(self):
        if not os.path.exists("resource"):
            os.makedirs("resource")

        self.conn = sqlite3.connect(DB_PATH)
        self.c = self.conn.cursor()
        self.c.execute("CREATE TABLE IF NOT EXISTS groups (id INTEGER PRIMARY KEY, name TEXT UNIQUE)")
        self.c.execute(
            "CREATE TABLE IF NOT EXISTS currencies (id INTEGER PRIMARY KEY, group_id INTEGER, code TEXT, FOREIGN KEY(group_id) REFERENCES groups(id))")
        self.conn.commit()

    def get_groups(self):
        return self.c.execute("SELECT name FROM groups").fetchall()

    def create_group(self, name):
        try:
            self.c.execute("INSERT INTO groups (name) VALUES (?)", (name,))
            self.conn.commit()
            return True
        except:
            return False

    def get_group_id(self, name):
        res = self.c.execute("SELECT id FROM groups WHERE name=?", (name,)).fetchone()
        return res[0] if res else None

    def add_currency(self, group_name, code):
        gid = self.get_group_id(group_name)
        if gid:
            self.c.execute("INSERT INTO currencies (group_id, code) VALUES (?,?)", (gid, code))
            self.conn.commit()
            return True
        return False

    def get_currencies(self, group_name):
        gid = self.get_group_id(group_name)
        if gid:
            return [c[0] for c in self.c.execute("SELECT code FROM currencies WHERE group_id=?", (gid,)).fetchall()]
        return []

    def remove_currency(self, group_name, code):
        gid = self.get_group_id(group_name)
        if gid:
            self.c.execute("DELETE FROM currencies WHERE group_id=? AND code=?", (gid, code))
            self.conn.commit()
            return True
        return False

    def delete_group(self, name):
        gid = self.get_group_id(name)
        if gid:
            self.c.execute("DELETE FROM currencies WHERE group_id=?", (gid,))
            self.c.execute("DELETE FROM groups WHERE id=?", (gid,))
            self.conn.commit()
            return True
        return False


def get_currency():
    try:
        return requests.get(URL).json().get("Valute", {})
    except:
        return None


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Курсы валют")
        self.root.geometry("500x600")

        self.curr = get_currency()
        if not self.curr:
            messagebox.showerror("Ошибка", "Нет интернета")
            root.destroy()
            return

        self.db = Database()
        self.selected_group = None
        self.create_widgets()

    def create_widgets(self):
        tk.Label(self.root, text="КУРСЫ ВАЛЮТ", font=("Arial", 14, "bold")).pack(pady=10)

        input_frame = tk.Frame(self.root)
        input_frame.pack(pady=5)
        tk.Label(input_frame, text="Ввод:").pack(side="left", padx=5)
        self.input_entry = tk.Entry(input_frame, width=25)
        self.input_entry.pack(side="left", padx=5)

        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=5)

        btns = [
            ("1. Все валюты", self.show_all),
            ("2. Курс по коду", self.show_one),
            ("3. Мои группы", self.show_groups),
            ("4. Создать группу", self.create_group),
            ("5. Выбрать группу", self.select_group),
            ("6. Добавить валюту", self.add_to_group),
            ("7. Удалить валюту", self.remove_from_group),
            ("8. Курсы из группы", self.group_rates),
            ("9. Удалить группу", self.delete_group),
            ("0. Выход", self.exit_app)
        ]

        for text, cmd in btns:
            tk.Button(btn_frame, text=text, command=cmd, width=20).pack(pady=1)

        self.text = tk.Text(self.root, height=15, width=60, font=("Courier", 10))
        self.text.pack(pady=10)
        self.status = tk.Label(self.root, text="Готов", relief="sunken", anchor="w")
        self.status.pack(side="bottom", fill="x")

    def show_all(self):
        self.text.delete(1.0, tk.END)
        res = "\nВСЕ ВАЛЮТЫ:\n" + "-" * 40 + "\n"
        for code, info in self.curr.items():
            res += f"{code}: {info['Value']:.2f} руб.\n"
        self.text.insert(tk.END, res)

    def show_one(self):
        code = self.input_entry.get().strip().upper()
        if code and code in self.curr:
            info = self.curr[code]
            self.text.delete(1.0, tk.END)
            self.text.insert(tk.END, f"{code}: {info['Value']:.2f} руб.\n{info['Name']}")
            self.input_entry.delete(0, tk.END)
        elif code:
            messagebox.showerror("Ошибка", "Валюта не найдена")
        else:
            messagebox.showwarning("Ошибка", "Введите код валюты")

    def show_groups(self):
        self.text.delete(1.0, tk.END)
        groups = self.db.get_groups()
        if not groups:
            self.text.insert(tk.END, "Нет групп")
            return
        res = "\nГРУППЫ:\n" + "-" * 30 + "\n"
        for g in groups:
            name = g[0]
            vals = self.db.get_currencies(name)
            res += f"{name}: {', '.join(vals) if vals else 'пусто'}\n"
        self.text.insert(tk.END, res)

    def create_group(self):
        name = self.input_entry.get().strip()
        if name:
            if self.db.get_group_id(name):
                messagebox.showwarning("Ошибка", "Уже есть")
            else:
                self.db.create_group(name)
                self.status.config(text=f"Группа '{name}' создана")
                self.input_entry.delete(0, tk.END)
        else:
            messagebox.showwarning("Ошибка", "Введите название группы")

    def select_group(self):
        groups = self.db.get_groups()
        if not groups:
            messagebox.showinfo("Инфо", "Нет групп")
            return

        name = self.input_entry.get().strip()
        if self.db.get_group_id(name):
            self.selected_group = name
            self.status.config(text=f"Выбрана группа: {name}")
            self.input_entry.delete(0, tk.END)
        else:
            messagebox.showwarning("Ошибка", "Группа не найдена")

    def add_to_group(self):
        if not self.selected_group:
            messagebox.showinfo("Инфо", "Сначала выберите группу (кнопка 5)")
            return

        code = self.input_entry.get().strip().upper()
        if code:
            if code in self.curr:
                if code not in self.db.get_currencies(self.selected_group):
                    self.db.add_currency(self.selected_group, code)
                    self.status.config(text=f"{code} добавлена в {self.selected_group}")
                    self.input_entry.delete(0, tk.END)
                else:
                    messagebox.showwarning("Ошибка", "Уже есть в группе")
            else:
                messagebox.showerror("Ошибка", "Нет такой валюты")
        else:
            messagebox.showwarning("Ошибка", "Введите код валюты")

    def remove_from_group(self):
        if not self.selected_group:
            messagebox.showinfo("Инфо", "Сначала выберите группу (кнопка 5)")
            return

        code = self.input_entry.get().strip().upper()
        if code:
            if code in self.db.get_currencies(self.selected_group):
                self.db.remove_currency(self.selected_group, code)
                self.status.config(text=f"{code} удалена из {self.selected_group}")
                self.input_entry.delete(0, tk.END)
            else:
                messagebox.showwarning("Ошибка", "Нет в группе")
        else:
            messagebox.showwarning("Ошибка", "Введите код валюты")

    def group_rates(self):
        if not self.selected_group:
            messagebox.showinfo("Инфо", "Сначала выберите группу (кнопка 5)")
            return

        vals = self.db.get_currencies(self.selected_group)
        self.text.delete(1.0, tk.END)
        if not vals:
            self.text.insert(tk.END, "Группа пуста")
            return
        res = f"\nКУРСЫ В ГРУППЕ '{self.selected_group}':\n" + "-" * 40 + "\n"
        for code in vals:
            if code in self.curr:
                res += f"{code}: {self.curr[code]['Value']:.2f} руб.\n"
            else:
                res += f"{code}: не найдена\n"
        self.text.insert(tk.END, res)

    def delete_group(self):
        if not self.selected_group:
            messagebox.showinfo("Инфо", "Сначала выберите группу (кнопка 5)")
            return

        if messagebox.askyesno("Подтверждение", f"Удалить группу '{self.selected_group}'?"):
            self.db.delete_group(self.selected_group)
            self.status.config(text=f"Группа '{self.selected_group}' удалена")
            self.selected_group = None
            self.input_entry.delete(0, tk.END)

    def exit_app(self):
        if messagebox.askokcancel("Выход", "Вы уверены?"):
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()