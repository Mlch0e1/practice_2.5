import sqlite3
import tkinter as tk
import os

class DB:
    def __init__(self):
        if not os.path.exists("resource"):
            os.makedirs("resource")

        self.conn = sqlite3.connect("resource/bar.db")
        self.c = self.conn.cursor()
        self.c.execute(
            "CREATE TABLE IF NOT EXISTS drinks (id INTEGER PRIMARY KEY, name TEXT, alcohol REAL, stock INTEGER, price REAL)")
        self.c.execute(
            "CREATE TABLE IF NOT EXISTS cocktails (id INTEGER PRIMARY KEY, name TEXT, ingredients TEXT, strength REAL, stock INTEGER, price REAL)")
        self.conn.commit()

    def add_drink(self, d):
        self.c.execute("INSERT INTO drinks VALUES (NULL,?,?,?,?)", d); self.conn.commit()

    def get_drinks(self):
        return self.c.execute("SELECT * FROM drinks").fetchall()

    def upd_stock(self, t, i, s):
        self.c.execute(f"UPDATE {t} SET stock=? WHERE id=?", (s, i)); self.conn.commit()

    def add_cocktail(self, c):
        self.c.execute("INSERT INTO cocktails VALUES (NULL,?,?,?,?,?)", c); self.conn.commit()

    def get_cocktails(self):
        return self.c.execute("SELECT * FROM cocktails").fetchall()

    def calc_strength(self, ing):
        total, vol = 0, 0
        for name in ing.split(','):
            name = name.strip()
            d = self.c.execute("SELECT alcohol FROM drinks WHERE name=?", (name,)).fetchone()
            if d:
                total += d[0]
                vol += 1
        return total / vol if vol else 0

    def sell(self, t, i, q):
        d = self.c.execute(f"SELECT stock FROM {t} WHERE id=?", (i,)).fetchone()
        if d and d[0] >= q:
            self.c.execute(f"UPDATE {t} SET stock=stock-? WHERE id=?", (q, i))
            self.conn.commit()
            return True
        return False


class App:
    def __init__(self, r):
        self.db, self.r = DB(), r
        self.r.title("I love drink")
        self.r.geometry("700x550")

        f = tk.Frame(self.r);
        f.pack(pady=5)
        for t, c in [("Напитки", self.show_drinks), ("Коктейли", self.show_cocktails), ("Продажа", self.sell),
                     ("Пополнение", self.restock)]:
            tk.Button(f, text=t, command=c, width=12).pack(side=tk.LEFT, padx=2)

        self.main = tk.Frame(self.r);
        self.main.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.bottom = tk.Frame(self.r);
        self.bottom.pack(fill=tk.X, padx=10, pady=5)
        self.status = tk.Label(self.r, text="Готово", relief=tk.SUNKEN, anchor=tk.W)
        self.status.pack(side=tk.BOTTOM, fill=tk.X)
        self.show_drinks()

    def clear(self):
        for w in self.main.winfo_children(): w.destroy()
        for w in self.bottom.winfo_children(): w.destroy()

    def show_drinks(self):
        self.clear()
        for d in self.db.get_drinks():
            f = tk.Frame(self.main);
            f.pack(fill=tk.X, pady=2)
            tk.Label(f, text=f"{d[1]} | {d[2]}% | {d[3]} шт | {d[4]} руб", anchor=tk.W).pack(side=tk.LEFT)

        e = [tk.Entry(self.bottom) for _ in range(4)]
        for i, t in enumerate(["Название", "%", "Кол-во", "Цена"]):
            tk.Label(self.bottom, text=t).grid(row=i, column=0);
            e[i].grid(row=i, column=1)

        def add():
            try:
                self.db.add_drink((e[0].get(), float(e[1].get()), int(e[2].get()), float(e[3].get())))
                self.status.config(text=f"Добавлен: {e[0].get()}")
                self.show_drinks()
            except:
                self.status.config(text="Ошибка")

        tk.Button(self.bottom, text="Добавить", command=add).grid(row=4, columnspan=2, pady=5)

    def show_cocktails(self):
        self.clear()
        for c in self.db.get_cocktails():
            f = tk.Frame(self.main);
            f.pack(fill=tk.X, pady=2)
            tk.Label(f, text=f"{c[1]} | {c[3]:.1f}% | {c[4]} шт | {c[5]} руб", anchor=tk.W).pack(side=tk.LEFT)
            tk.Label(f, text=f"{c[2]}", fg="gray").pack(side=tk.LEFT)

        e = [tk.Entry(self.bottom) for _ in range(4)]
        for i, t in enumerate(["Название", "Состав", "Кол-во", "Цена"]):
            tk.Label(self.bottom, text=t).grid(row=i, column=0);
            e[i].grid(row=i, column=1)
        tk.Label(self.bottom, text="Пример: Водка,Ликер,Сок", fg="gray").grid(row=4, column=1)

        drinks = self.db.get_drinks()
        drinks_str = " | ".join([f"{d[1]}" for d in drinks])
        tk.Label(self.bottom, text=f"Напитки: {drinks_str}", fg="blue").grid(row=5, columnspan=2)

        def add():
            try:
                name = e[0].get()
                ing = e[1].get()
                stock = int(e[2].get())
                price = float(e[3].get())

                if not name or not ing:
                    self.status.config(text="Ошибка: заполните поля")
                    return

                drinks = self.db.get_drinks()
                drink_names = [d[1] for d in drinks]

                ok = True
                for item in ing.split(','):
                    item = item.strip()
                    found = False
                    for dn in drink_names:
                        if dn == item:
                            found = True
                            break
                    if not found:
                        self.status.config(text=f"Ошибка: {item} не найден")
                        ok = False
                        break
                if not ok:
                    return

                strength = self.db.calc_strength(ing)
                self.db.add_cocktail((name, ing, strength, stock, price))
                self.status.config(text=f"Добавлен: {name} (крепость: {strength:.1f}%)")
                self.show_cocktails()
            except ValueError:
                self.status.config(text="Ошибка: введите числа")
            except:
                self.status.config(text="Ошибка")

        tk.Button(self.bottom, text="Добавить", command=add).grid(row=6, columnspan=2, pady=5)

    def sell(self):
        self.clear()
        tk.Label(self.main, text="НАПИТКИ").pack()
        for d in self.db.get_drinks():
            f = tk.Frame(self.main);
            f.pack(fill=tk.X, pady=2)
            tk.Label(f, text=f"{d[1]} ({d[3]} шт) - {d[4]} руб").pack(side=tk.LEFT)
            tk.Button(f, text="Продать",
                      command=lambda i=d[0], n=d[1], st=d[3], pr=d[4]: self.sell_item("drinks", i, n, st, pr)).pack(
                side=tk.RIGHT)

        tk.Label(self.main, text="КОКТЕЙЛИ").pack(pady=(10, 0))
        for c in self.db.get_cocktails():
            f = tk.Frame(self.main);
            f.pack(fill=tk.X, pady=2)
            tk.Label(f, text=f"{c[1]} ({c[4]} шт) - {c[5]} руб").pack(side=tk.LEFT)
            tk.Button(f, text="Продать",
                      command=lambda i=c[0], n=c[1], st=c[4], pr=c[5]: self.sell_item("cocktails", i, n, st, pr)).pack(
                side=tk.RIGHT)

    def sell_item(self, table, i, name, stock, price):
        w = tk.Toplevel(self.r)
        w.title("Продажа")
        tk.Label(w, text=f"{name} (в наличии: {stock} шт)").pack(pady=5)
        tk.Label(w, text="Количество:").pack()
        e = tk.Entry(w)
        e.pack()

        def sell():
            try:
                q = int(e.get())
                if q > 0 and self.db.sell(table, i, q):
                    self.status.config(text=f"Продано {q} шт на {price * q} руб")
                    w.destroy()
                    self.sell()
                else:
                    self.status.config(text="Ошибка: недостаточно")
            except:
                self.status.config(text="Ошибка: введите число")

        tk.Button(w, text="Продать", command=sell).pack(pady=10)

    def restock(self):
        self.clear()
        tk.Label(self.main, text="ПОПОЛНЕНИЕ").pack()
        for d in self.db.get_drinks():
            f = tk.Frame(self.main);
            f.pack(fill=tk.X, pady=2)
            tk.Label(f, text=f"{d[1]} (сейчас {d[3]} шт)").pack(side=tk.LEFT)
            tk.Button(f, text="+", command=lambda i=d[0], n=d[1], s=d[3]: self.restock_item("drinks", i, n, s)).pack(
                side=tk.RIGHT)
        for c in self.db.get_cocktails():
            f = tk.Frame(self.main);
            f.pack(fill=tk.X, pady=2)
            tk.Label(f, text=f"{c[1]} (сейчас {c[4]} шт)").pack(side=tk.LEFT)
            tk.Button(f, text="+", command=lambda i=c[0], n=c[1], s=c[4]: self.restock_item("cocktails", i, n, s)).pack(
                side=tk.RIGHT)

    def restock_item(self, table, i, name, current):
        w = tk.Toplevel(self.r)
        w.title("Пополнение")
        tk.Label(w, text=f"{name} (сейчас: {current} шт)").pack(pady=5)
        tk.Label(w, text="Добавить:").pack()
        e = tk.Entry(w)
        e.pack()

        def add():
            try:
                q = int(e.get())
                if q > 0:
                    self.db.upd_stock(table, i, current + q)
                    self.status.config(text=f"Добавлено {q} шт")
                    w.destroy()
                    self.restock()
                else:
                    self.status.config(text="Ошибка: >0")
            except:
                self.status.config(text="Ошибка")

        tk.Button(w, text="OK", command=add).pack(pady=10)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()