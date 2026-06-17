import sqlite3
import tkinter as tk
import os


class Database:
    def __init__(self):
        if not os.path.exists("resource"):
            os.makedirs("resource")

        self.conn = sqlite3.connect("resource/students.db")
        self.cursor = self.conn.cursor()
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, surname TEXT, patronymic TEXT, group_name TEXT, grade1 INTEGER, grade2 INTEGER, grade3 INTEGER, grade4 INTEGER)")
        self.conn.commit()

    def add(self, data):
        self.cursor.execute(
            "INSERT INTO students (name,surname,patronymic,group_name,grade1,grade2,grade3,grade4) VALUES (?,?,?,?,?,?,?,?)",
            data)
        self.conn.commit()

    def get_all(self):
        self.cursor.execute("SELECT name,surname,patronymic,group_name,grade1,grade2,grade3,grade4 FROM students")
        return self.cursor.fetchall()

    def get_by_id(self, sid):
        self.cursor.execute(
            "SELECT name,surname,patronymic,group_name,grade1,grade2,grade3,grade4 FROM students WHERE id=?", (sid,))
        return self.cursor.fetchone()

    def update(self, sid, data):
        self.cursor.execute(
            "UPDATE students SET name=?,surname=?,patronymic=?,group_name=?,grade1=?,grade2=?,grade3=?,grade4=? WHERE id=?",
            data + (sid,))
        self.conn.commit()

    def delete(self, sid):
        self.cursor.execute("DELETE FROM students WHERE id=?", (sid,))
        self.conn.commit()
        return True

    def group_avg(self, group):
        self.cursor.execute("SELECT (grade1+grade2+grade3+grade4)/4.0 FROM students WHERE group_name=?", (group,))
        grades = self.cursor.fetchall()
        return sum(g[0] for g in grades) / len(grades) if grades else None


class App:
    def __init__(self, root):
        self.root = root
        self.db = Database()
        self.selected_id = None
        self.root.title("Студенты")
        self.root.geometry("900x500")

        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=5, anchor=tk.W)

        buttons = [("Добавить", self.add), ("Изменить", self.edit), ("Удалить", self.delete),
                   ("Просмотр", self.view), ("Ср.балл", self.group_avg), ("Обновить", self.refresh)]

        for text, cmd in buttons:
            tk.Button(btn_frame, text=text, command=cmd, width=12).pack(side=tk.LEFT, padx=2)

        self.table_frame = tk.Frame(self.root)
        self.table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        headers = ["Фамилия", "Имя", "Отчество", "Группа", "Оценки", "Ср.балл"]
        for i, h in enumerate(headers):
            tk.Label(self.table_frame, text=h, relief=tk.RIDGE).grid(row=0, column=i, sticky="nsew")

        self.inner = tk.Frame(self.table_frame)
        self.inner.grid(row=1, column=0, columnspan=6, sticky="nsew")

        self.rows = []
        self.status = tk.Label(self.root, text="Готово", relief=tk.SUNKEN, anchor=tk.W)
        self.status.pack(side=tk.BOTTOM, fill=tk.X)
        self.refresh()

    def refresh(self):
        for row in self.rows:
            for w in row: w.destroy()
        self.rows.clear()

        students = self.db.get_all()
        for i, s in enumerate(students):
            grades = [s[4], s[5], s[6], s[7]]
            values = [s[0], s[1], s[2] or "", s[3], f"{grades[0]},{grades[1]},{grades[2]},{grades[3]}",
                      f"{sum(grades) / 4:.2f}"]
            row = []
            for j, val in enumerate(values):
                w = tk.Label(self.inner, text=val, relief=tk.RIDGE)
                w.grid(row=i, column=j, sticky="nsew")
                w.bind("<Button-1>", lambda e, sid=i + 1: self.select(sid))
                row.append(w)
            self.rows.append(row)
        self.status.config(text=f"Всего: {len(self.rows)}")
        self.selected_id = None

    def select(self, sid):
        self.selected_id = sid
        for i, row in enumerate(self.rows):
            bg = "#ddd" if i == sid - 1 else "SystemWindow"
            for w in row:
                w.configure(bg=bg)
        self.status.config(text=f"Выбран ID: {sid}")

    def add(self):
        win = tk.Toplevel(self.root)
        win.title("Добавить")
        win.geometry("300x400")

        e = {}
        for t in ["Фамилия", "Имя", "Отчество", "Группа"]:
            tk.Label(win, text=t).pack()
            e[t] = tk.Entry(win)
            e[t].pack()

        tk.Label(win, text="Оценки").pack()
        g = []
        for i in range(4):
            f = tk.Frame(win)
            f.pack()
            tk.Label(f, text=f"{i + 1}:").pack(side=tk.LEFT)
            g.append(tk.Entry(f, width=5))
            g[-1].pack(side=tk.LEFT)

        def save():
            try:
                surname, name, group = e["Фамилия"].get().strip(), e["Имя"].get().strip(), e["Группа"].get().strip()
                if not surname or not name or not group:
                    self.status.config(text="Ошибка: Фамилия, имя, группа обязательны");
                    return
                gr = [int(x.get()) for x in g]
                if any(x < 2 or x > 5 for x in gr):
                    self.status.config(text="Ошибка: оценки 2-5");
                    return
                self.db.add((name, surname, e["Отчество"].get(), group, gr[0], gr[1], gr[2], gr[3]))
                self.status.config(text=f"Добавлен: {surname} {name}")
                win.destroy()
                self.refresh()
            except:
                self.status.config(text="Ошибка: введите числа")

        tk.Button(win, text="Сохранить", command=save).pack(pady=10)

    def edit(self):
        if self.selected_id is None:
            self.status.config(text="Выберите студента")
            return

        s = self.db.get_by_id(self.selected_id)
        if not s:
            self.status.config(text="Студент не найден")
            return

        win = tk.Toplevel(self.root)
        win.title("Изменить")
        win.geometry("300x400")

        e = {}
        for t, v in [("Фамилия", s[0]), ("Имя", s[1]), ("Отчество", s[2] or ""), ("Группа", s[3])]:
            tk.Label(win, text=t).pack()
            e[t] = tk.Entry(win)
            e[t].insert(0, v)
            e[t].pack()

        tk.Label(win, text="Оценки").pack()
        g = []
        for i in range(4):
            f = tk.Frame(win)
            f.pack()
            tk.Label(f, text=f"{i + 1}:").pack(side=tk.LEFT)
            g.append(tk.Entry(f, width=5))
            g[-1].insert(0, str(s[4 + i]))
            g[-1].pack(side=tk.LEFT)

        def update():
            try:
                surname, name, group = e["Фамилия"].get().strip(), e["Имя"].get().strip(), e["Группа"].get().strip()
                if not surname or not name or not group:
                    self.status.config(text="Ошибка: обязательные поля");
                    return
                gr = [int(x.get()) for x in g]
                if any(x < 2 or x > 5 for x in gr):
                    self.status.config(text="Ошибка: оценки 2-5");
                    return
                self.db.update(self.selected_id,
                               (name, surname, e["Отчество"].get(), group, gr[0], gr[1], gr[2], gr[3]))
                self.status.config(text=f"Обновлен: {surname} {name}")
                win.destroy()
                self.refresh()
            except:
                self.status.config(text="Ошибка: введите числа")

        tk.Button(win, text="Обновить", command=update).pack(pady=10)

    def delete(self):
        if self.selected_id is None:
            self.status.config(text="Выберите студента")
            return

        s = self.db.get_by_id(self.selected_id)
        if s:
            self.db.delete(self.selected_id)
            self.status.config(text=f"Удален: {s[0]} {s[1]}")
            self.selected_id = None
            self.refresh()
        else:
            self.status.config(text="Студент не найден")

    def view(self):
        if self.selected_id is None:
            self.status.config(text="Выберите студента")
            return

        s = self.db.get_by_id(self.selected_id)
        if s:
            g = [s[4], s[5], s[6], s[7]]
            win = tk.Toplevel(self.root)
            win.title("Просмотр")
            win.geometry("300x280")
            info = f"Фамилия: {s[0]}\nИмя: {s[1]}\nОтчество: {s[2] or '—'}\nГруппа: {s[3]}\n\nОценки: {g[0]},{g[1]},{g[2]},{g[3]}\nСр.балл: {sum(g) / 4:.2f}"
            tk.Label(win, text=info, justify=tk.LEFT).pack(pady=10)
            tk.Button(win, text="Закрыть", command=win.destroy).pack()

    def group_avg(self):
        win = tk.Toplevel(self.root)
        win.title("Ср.балл")
        win.geometry("250x100")
        tk.Label(win, text="Группа:").pack()
        e = tk.Entry(win)
        e.pack()

        def calc():
            g = e.get().strip()
            if not g:
                self.status.config(text="Введите группу")
                return
            a = self.db.group_avg(g)
            if a:
                self.status.config(text=f"{g}: {a:.2f}")
            else:
                self.status.config(text=f"В {g} нет студентов")
            win.destroy()

        tk.Button(win, text="OK", command=calc).pack()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()