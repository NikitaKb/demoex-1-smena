import sqlite3
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None
    ImageTk = None

from shoe_shop.config import APP_TITLE, BASE_DIR, IMAGE_DIR
from shoe_shop.database import get_connection


SORTS = {
    "По названию": "name ASC",
    "Цена по возрастанию": "price ASC",
    "Цена по убыванию": "price DESC",
    "Скидка по убыванию": "discount DESC",
    "Остаток по возрастанию": "quantity ASC",
}

ORDER_SORTS = {
    "Дата по убыванию": "orders.order_date DESC",
    "Дата по возрастанию": "orders.order_date ASC",
    "Сумма по убыванию": "orders.total_amount DESC",
    "Сумма по возрастанию": "orders.total_amount ASC",
    "Номер по возрастанию": "orders.id ASC",
    "Номер по убыванию": "orders.id DESC",
}

ROLES = {
    "ADMIN": "Администратор",
    "MANAGER": "Менеджер",
    "CLIENT": "Клиент",
    "GUEST": "Гость",
}

ORDER_STATUSES = ("Новый", "Завершен", "Отменен")

FONT_FAMILY = "Arial"
PRIMARY_BG = "#FFFFFF"
SECONDARY_BG = "#F5DEB3"
ACCENT_BG = "#DEB887"
LARGE_DISCOUNT_BG = "#FFDEAD"
TEXT_COLOR = "#1F1A14"
ERROR_COLOR = "#B42318"
THUMBNAIL_SIZE = (64, 64)


def rows(sql: str, params: tuple = ()) -> list[dict]:
    with get_connection() as connection:
        return [dict(row) for row in connection.execute(sql, params).fetchall()]


def one(sql: str, params: tuple = ()) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(sql, params).fetchone()
        return dict(row) if row else None


def image_path(value: str) -> Path:
    path = Path(value or "")
    if path.is_absolute():
        return path
    if value:
        return BASE_DIR / path
    return IMAGE_DIR / "picture.png"


def load_photo(value: str, size: tuple[int, int]) -> tk.PhotoImage | None:
    path = image_path(value)
    if not path.exists():
        path = IMAGE_DIR / "picture.png"
    if not path.exists():
        return None

    if Image and ImageTk:
        with Image.open(path) as source:
            picture = source.copy()
        picture.thumbnail(size)
        return ImageTk.PhotoImage(picture)

    if path.suffix.lower() == ".png":
        image = tk.PhotoImage(file=str(path))
        step = max(image.width() // size[0], image.height() // size[1], 1)
        return image.subsample(step, step)
    return None


class ShoeShopApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.user: dict | None = None
        self.role = ""
        self.title(APP_TITLE)
        self.geometry("1120x680")
        self.minsize(960, 600)
        self._set_icon()
        self._style()
        self.container = ttk.Frame(self, padding=18)
        self.container.pack(fill="both", expand=True)
        self.show_login()

    def _set_icon(self) -> None:
        if sys.platform == "win32":
            try:
                import ctypes

                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("demoex.shoe_shop")
            except (AttributeError, OSError):
                pass

        ico = IMAGE_DIR / "icon.ico"
        if ico.exists():
            try:
                self.iconbitmap(str(ico.resolve()))
                self.iconbitmap(default=str(ico.resolve()))
            except tk.TclError:
                pass

        icon = IMAGE_DIR / "icon.png"
        if icon.exists():
            self.icon_image = load_photo(str(icon), (64, 64))
            if self.icon_image:
                self.iconphoto(True, self.icon_image)

    def _style(self) -> None:
        self.configure(bg=PRIMARY_BG)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=(FONT_FAMILY, 10), background=PRIMARY_BG, foreground=TEXT_COLOR)
        style.configure("TFrame", background=PRIMARY_BG)
        style.configure("TLabel", background=PRIMARY_BG, foreground=TEXT_COLOR)
        style.configure("Title.TLabel", font=(FONT_FAMILY, 20, "bold"), background=PRIMARY_BG, foreground=TEXT_COLOR)
        style.configure("Panel.TLabel", background=SECONDARY_BG, foreground=TEXT_COLOR)
        style.configure("Panel.TFrame", background=SECONDARY_BG, relief="solid", borderwidth=1)
        style.configure("Panel.TEntry", fieldbackground=PRIMARY_BG)
        style.configure("Surface.TFrame", background=SECONDARY_BG)
        style.configure("Surface.TLabel", background=SECONDARY_BG, foreground=TEXT_COLOR)
        style.configure("Accent.TButton", foreground=TEXT_COLOR, background=ACCENT_BG, bordercolor=ACCENT_BG)
        style.map("Accent.TButton", background=[("active", SECONDARY_BG), ("pressed", ACCENT_BG)])
        style.configure("Treeview", font=(FONT_FAMILY, 10), rowheight=72, background=PRIMARY_BG, fieldbackground=PRIMARY_BG, foreground=TEXT_COLOR)
        style.configure("Treeview.Heading", font=(FONT_FAMILY, 10, "bold"), background=ACCENT_BG, foreground=TEXT_COLOR)
        style.map("Treeview", background=[("selected", ACCENT_BG)], foreground=[("selected", TEXT_COLOR)])

    def clear(self) -> None:
        for child in self.container.winfo_children():
            child.destroy()

    def show_login(self) -> None:
        self.clear()
        LoginFrame(self.container, self).pack(fill="both", expand=True)

    def show_products(self) -> None:
        self.clear()
        ProductsFrame(self.container, self).pack(fill="both", expand=True)

    def login(self, user: dict | None, role: str) -> None:
        self.user = user
        self.role = role
        self.show_products()

    def can_filter(self) -> bool:
        return self.role in {"ADMIN", "MANAGER"}

    def can_edit(self) -> bool:
        return self.role == "ADMIN"

    def can_orders(self) -> bool:
        return self.role in {"ADMIN", "MANAGER"}

    def username(self) -> str:
        return "Гость" if self.role == "GUEST" else self.user["full_name"]


class LoginFrame(ttk.Frame):
    def __init__(self, parent, app: ShoeShopApp) -> None:
        super().__init__(parent)
        self.app = app
        self.login_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.error_var = tk.StringVar()
        self._build()

    def _build(self) -> None:
        panel = ttk.Frame(self, style="Panel.TFrame", padding=28)
        panel.place(relx=0.5, rely=0.5, anchor="center", width=430)

        logo = IMAGE_DIR / "icon.png"
        if logo.exists():
            self.logo_image = load_photo(str(logo), (160, 160))
            ttk.Label(panel, image=self.logo_image, style="Panel.TLabel").pack(anchor="center", pady=(0, 14))

        ttk.Label(panel, text="ООО «МирИгрушек» ", style="Panel.TLabel", font=(FONT_FAMILY, 22, "bold")).pack(anchor="w")
        ttk.Label(panel, text="Информационная система магазина", style="Panel.TLabel").pack(anchor="w", pady=(2, 22))
        ttk.Label(panel, text="Логин", style="Panel.TLabel").pack(anchor="w")
        ttk.Entry(panel, textvariable=self.login_var, style="Panel.TEntry").pack(fill="x", pady=(4, 12))
        ttk.Label(panel, text="Пароль", style="Panel.TLabel").pack(anchor="w")
        password = ttk.Entry(panel, textvariable=self.password_var, show="*", style="Panel.TEntry")
        password.pack(fill="x", pady=(4, 12))
        password.bind("<Return>", lambda _event: self.login())

        ttk.Label(panel, textvariable=self.error_var, style="Panel.TLabel", foreground=ERROR_COLOR).pack(anchor="w", pady=(0, 12))
        ttk.Button(panel, text="Войти", style="Accent.TButton", command=self.login).pack(fill="x", pady=(0, 8))
        ttk.Button(panel, text="Войти как гость", command=lambda: self.app.login(None, "GUEST")).pack(fill="x")
        ttk.Label(panel, text="admin/admin, manager/manager, client/client", style="Panel.TLabel").pack(anchor="w", pady=(18, 0))

    def login(self) -> None:
        user = one("SELECT * FROM users WHERE login = ?", (self.login_var.get().strip(),))
        if not user or user["password"] != self.password_var.get():
            self.error_var.set("Неверный логин или пароль")
            return
        self.app.login(user, user["role"])


class ProductsFrame(ttk.Frame):
    def __init__(self, parent, app: ShoeShopApp) -> None:
        super().__init__(parent)
        self.app = app
        self.by_row: dict[str, dict] = {}
        self.selected: dict | None = None
        self.search_var = tk.StringVar()
        self.category_var = tk.StringVar(value="Все")
        self.sort_var = tk.StringVar(value="По названию")
        self.count_var = tk.StringVar()
        self.product_images: dict[str, tk.PhotoImage] = {}
        self._build()
        self.load()

    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 14))
        logo = IMAGE_DIR / "icon.png"
        if logo.exists():
            self.logo_image = load_photo(str(logo), (64, 64))
            ttk.Label(top, image=self.logo_image).pack(side="left", padx=(0, 14))
        ttk.Label(top, text="Каталог товаров", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text=f"{self.app.username()} | {ROLES[self.app.role]}").pack(side="left", padx=(18, 0))
        ttk.Button(top, text="Выйти", command=self.logout).pack(side="right")
        if self.app.can_orders():
            ttk.Button(top, text="Заказы", style="Accent.TButton", command=lambda: OrdersWindow(self.app)).pack(side="right", padx=(0, 8))

        if self.app.can_filter():
            filters = ttk.Frame(self, style="Surface.TFrame", padding=10)
            filters.pack(fill="x", pady=(0, 10))
            ttk.Label(filters, text="Поиск", style="Surface.TLabel").pack(side="left")
            ttk.Entry(filters, textvariable=self.search_var, width=28).pack(side="left", padx=(6, 14))
            ttk.Label(filters, text="Категория", style="Surface.TLabel").pack(side="left")
            self.category_box = ttk.Combobox(filters, textvariable=self.category_var, width=18, state="readonly")
            self.category_box.pack(side="left", padx=(6, 14))
            ttk.Label(filters, text="Сортировка", style="Surface.TLabel").pack(side="left")
            ttk.Combobox(filters, textvariable=self.sort_var, values=list(SORTS), width=22, state="readonly").pack(side="left", padx=(6, 14))
            ttk.Button(filters, text="Применить", command=self.load).pack(side="left")
            ttk.Button(filters, text="Сброс", command=self.reset).pack(side="left", padx=(8, 0))

        columns = ("article", "name", "category", "price", "discount", "final", "quantity", "supplier", "manufacturer")
        self.table = ttk.Treeview(self, columns=columns, show="tree headings", selectmode="browse")
        self.table.heading("#0", text="Фото")
        self.table.column("#0", width=86, minwidth=86, stretch=False, anchor="center")
        titles = ("Артикул", "Название", "Категория", "Цена", "Скидка", "Со скидкой", "Остаток", "Поставщик", "Производитель")
        widths = (90, 150, 120, 80, 70, 90, 70, 120, 120)
        for column, title, width in zip(columns, titles, widths):
            self.table.heading(column, text=title)
            self.table.column(column, width=width, anchor="w")
        self.table.pack(fill="both", expand=True)
        self.table.tag_configure("large_discount", background=LARGE_DISCOUNT_BG)
        self.table.bind("<<TreeviewSelect>>", self.select)
        self.table.bind("<Double-1>", lambda _event: self.edit())

        bottom = ttk.Frame(self, style="Surface.TFrame", padding=10)
        bottom.pack(fill="x", pady=(12, 0))
        ttk.Label(bottom, textvariable=self.count_var, style="Surface.TLabel").pack(side="left")
        if self.app.can_edit():
            ttk.Button(bottom, text="Удалить", command=self.delete).pack(side="right", padx=(8, 0))
            ttk.Button(bottom, text="Редактировать", command=self.edit).pack(side="right", padx=(8, 0))
            ttk.Button(bottom, text="Добавить товар", style="Accent.TButton", command=self.add).pack(side="right", padx=(8, 0))

    def load(self) -> None:
        sql = "SELECT *, ROUND(price * (100 - discount) / 100, 2) AS final FROM products WHERE 1=1"
        params: list[str] = []
        if self.app.can_filter():
            if self.search_var.get().strip():
                sql += " AND (LOWER(name) LIKE ? OR LOWER(article) LIKE ? OR LOWER(manufacturer) LIKE ?)"
                value = f"%{self.search_var.get().strip().lower()}%"
                params += [value, value, value]
            if self.category_var.get() != "Все":
                sql += " AND category = ?"
                params.append(self.category_var.get())
        sql += f" ORDER BY {SORTS.get(self.sort_var.get(), 'name ASC')}"
        products = rows(sql, tuple(params))
        total = one("SELECT COUNT(*) AS total FROM products")["total"]

        self.table.delete(*self.table.get_children())
        self.by_row.clear()
        self.product_images.clear()
        for product in products:
            image = load_photo(product["image_url"], THUMBNAIL_SIZE)
            row_id = self.table.insert("", "end", values=(
                product["article"], product["name"], product["category"], f'{product["price"]:.2f}',
                f'{product["discount"]}%', f'{product["final"]:.2f}', product["quantity"],
                product["supplier"], product["manufacturer"],
            ), image=image, tags=("large_discount",) if product["discount"] > 17 else ())
            if image:
                self.product_images[row_id] = image
            self.by_row[row_id] = product
        self.selected = None
        self.count_var.set(f"Показано: {len(products)} из {total}")

        if self.app.can_filter() and hasattr(self, "category_box"):
            categories = ["Все"] + [item["category"] for item in rows("SELECT DISTINCT category FROM products ORDER BY category")]
            self.category_box.configure(values=categories)

    def select(self, _event) -> None:
        selected = self.table.selection()
        self.selected = self.by_row.get(selected[0]) if selected else None

    def reset(self) -> None:
        self.search_var.set("")
        self.category_var.set("Все")
        self.sort_var.set("По названию")
        self.load()

    def add(self) -> None:
        form = ProductForm(self.app)
        self.wait_window(form)
        if form.saved:
            self.load()

    def edit(self) -> None:
        if not self.app.can_edit():
            return
        if not self.selected:
            messagebox.showerror("Ошибка", "Выберите товар")
            return
        form = ProductForm(self.app, self.selected)
        self.wait_window(form)
        if form.saved:
            self.load()

    def delete(self) -> None:
        if not self.selected:
            messagebox.showerror("Ошибка", "Выберите товар")
            return
        if messagebox.askyesno("Подтверждение", f'Удалить товар {self.selected["article"]}?'):
            with get_connection() as connection:
                connection.execute("DELETE FROM products WHERE id = ?", (self.selected["id"],))
            self.load()

    def logout(self) -> None:
        self.app.user = None
        self.app.role = ""
        self.app.show_login()


class ProductForm(tk.Toplevel):
    fields = (
        ("article", "Артикул*"), ("name", "Название*"), ("category", "Категория*"),
        ("price", "Цена*"), ("discount", "Скидка (%)*"), ("quantity", "Количество*"),
        ("supplier", "Поставщик"), ("unit", "Единица"), ("manufacturer", "Производитель"),
        ("image_url", "Изображение"),
    )

    def __init__(self, parent: ShoeShopApp, product: dict | None = None) -> None:
        super().__init__(parent)
        self.product = product
        self.saved = False
        self.vars: dict[str, tk.StringVar] = {}
        self.title("Редактирование товара" if product else "Добавление товара")
        self.configure(bg=PRIMARY_BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.build()

    def build(self) -> None:
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.title(), font=(FONT_FAMILY, 16, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        for index, (name, label) in enumerate(self.fields, start=1):
            value = self.product[name] if self.product and name in self.product else ("шт." if name == "unit" else "0" if name == "discount" else "")
            self.vars[name] = tk.StringVar(value=str(value))
            ttk.Label(frame, text=label).grid(row=index, column=0, sticky="w", pady=4)
            ttk.Entry(frame, textvariable=self.vars[name], width=42).grid(row=index, column=1, sticky="ew", pady=4)

        ttk.Label(frame, text="Описание").grid(row=11, column=0, sticky="nw", pady=4)
        self.description = tk.Text(frame, width=40, height=4)
        self.description.configure(font=(FONT_FAMILY, 10), bg=PRIMARY_BG, fg=TEXT_COLOR, insertbackground=TEXT_COLOR)
        self.description.insert("1.0", self.product["description"] if self.product else "")
        self.description.grid(row=11, column=1, sticky="ew", pady=4)
        self.error = ttk.Label(frame, foreground=ERROR_COLOR)
        self.error.grid(row=12, column=0, columnspan=2, sticky="w", pady=(8, 10))

        buttons = ttk.Frame(frame)
        buttons.grid(row=13, column=0, columnspan=2, sticky="e")
        ttk.Button(buttons, text="Сохранить", style="Accent.TButton", command=self.save).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Отмена", command=self.destroy).pack(side="left")

    def save(self) -> None:
        try:
            data = {name: var.get().strip() for name, var in self.vars.items()}
            data["price"] = float(data["price"])
            data["discount"] = int(data["discount"] or 0)
            data["quantity"] = int(data["quantity"])
            if not data["article"] or not data["name"] or not data["category"]:
                raise ValueError("Заполните артикул, название и категорию")
            if data["price"] <= 0:
                raise ValueError("Цена должна быть больше 0")
            if data["discount"] < 0 or data["discount"] > 100:
                raise ValueError("Скидка должна быть от 0 до 100")
            if data["quantity"] < 0:
                raise ValueError("Количество не может быть отрицательным")

            current_id = self.product["id"] if self.product else 0
            if one("SELECT id FROM products WHERE LOWER(article)=LOWER(?) AND id<>?", (data["article"], current_id)):
                raise ValueError("Товар с таким артикулом уже существует")

            data["description"] = self.description.get("1.0", "end").strip()
            data["unit"] = data["unit"] or "шт."
            columns = ("article", "name", "description", "category", "price", "discount", "quantity", "supplier", "unit", "manufacturer", "image_url")
            with get_connection() as connection:
                if self.product:
                    values = [data[column] for column in columns] + [self.product["id"]]
                    connection.execute(f"UPDATE products SET {', '.join(column + '=?' for column in columns)} WHERE id=?", values)
                else:
                    values = [data[column] for column in columns]
                    marks = ", ".join("?" for _ in columns)
                    connection.execute(f"INSERT INTO products ({', '.join(columns)}) VALUES ({marks})", values)
            self.saved = True
            self.destroy()
        except (ValueError, sqlite3.IntegrityError) as error:
            self.error.configure(text=str(error))


class OrdersWindow(tk.Toplevel):
    def __init__(self, parent: ShoeShopApp) -> None:
        super().__init__(parent)
        self.app = parent
        self.by_row: dict[str, dict] = {}
        self.selected: dict | None = None
        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Все")
        self.sort_var = tk.StringVar(value="Дата по убыванию")
        self.count_var = tk.StringVar()
        self.title("Заказы")
        self.geometry("1120x600")
        self.configure(bg=PRIMARY_BG)
        self.transient(parent)
        self._build()
        self.load()

    def _build(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", padx=18, pady=(16, 10))
        ttk.Label(top, text="Заказы", style="Title.TLabel").pack(side="left")
        if self.app.can_edit():
            ttk.Button(top, text="Создать заказ", style="Accent.TButton", command=self.add).pack(side="right")

        filters = ttk.Frame(self, style="Surface.TFrame", padding=10)
        filters.pack(fill="x", padx=18, pady=(0, 10))
        ttk.Label(filters, text="Поиск", style="Surface.TLabel").pack(side="left")
        ttk.Entry(filters, textvariable=self.search_var, width=28).pack(side="left", padx=(6, 14))
        ttk.Label(filters, text="Статус", style="Surface.TLabel").pack(side="left")
        ttk.Combobox(filters, textvariable=self.status_var, values=("Все", *ORDER_STATUSES), width=16, state="readonly").pack(side="left", padx=(6, 14))
        ttk.Label(filters, text="Сортировка", style="Surface.TLabel").pack(side="left")
        ttk.Combobox(filters, textvariable=self.sort_var, values=list(ORDER_SORTS), width=22, state="readonly").pack(side="left", padx=(6, 14))
        ttk.Button(filters, text="Применить", command=self.load).pack(side="left")
        ttk.Button(filters, text="Сброс", command=self.reset).pack(side="left", padx=(8, 0))

        columns = ("id", "user", "date", "delivery", "point", "code", "status", "total")
        titles = ("Номер", "Клиент", "Дата", "Доставка", "Пункт выдачи", "Код", "Статус", "Сумма")
        widths = (70, 180, 130, 130, 300, 90, 120, 90)
        self.table = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")
        for column, title, width in zip(columns, titles, widths):
            self.table.heading(column, text=title)
            self.table.column(column, width=width, anchor="w")
        self.table.pack(fill="both", expand=True, padx=18, pady=(0, 10))
        self.table.bind("<<TreeviewSelect>>", self.select)
        self.table.bind("<Double-1>", lambda _event: self.edit())

        bottom = ttk.Frame(self, style="Surface.TFrame", padding=10)
        bottom.pack(fill="x", padx=18, pady=(0, 18))
        ttk.Label(bottom, textvariable=self.count_var, style="Surface.TLabel").pack(side="left")
        ttk.Button(bottom, text="Закрыть", command=self.destroy).pack(side="right")
        if self.app.can_edit():
            ttk.Button(bottom, text="Удалить", command=self.delete).pack(side="right", padx=(8, 0))
            ttk.Button(bottom, text="Редактировать", command=self.edit).pack(side="right", padx=(8, 0))

    def load(self) -> None:
        sql = """
            SELECT orders.*, users.full_name, pickup_points.address
            FROM orders
            JOIN users ON users.id = orders.user_id
            LEFT JOIN pickup_points ON pickup_points.id = orders.pickup_point_id
            WHERE 1=1
        """
        params: list[str] = []
        search = self.search_var.get().strip().lower()
        if search:
            sql += """
                AND (
                    CAST(orders.id AS TEXT) LIKE ?
                    OR LOWER(users.full_name) LIKE ?
                    OR LOWER(orders.status) LIKE ?
                    OR LOWER(orders.receive_code) LIKE ?
                    OR LOWER(COALESCE(pickup_points.address, '')) LIKE ?
                )
            """
            value = f"%{search}%"
            params += [value, value, value, value, value]
        if self.status_var.get() != "Все":
            sql += " AND TRIM(orders.status) = ?"
            params.append(self.status_var.get())
        sql += f" ORDER BY {ORDER_SORTS.get(self.sort_var.get(), 'orders.order_date DESC')}"

        data = rows(sql, tuple(params))
        total = one("SELECT COUNT(*) AS total FROM orders")["total"]
        self.table.delete(*self.table.get_children())
        self.by_row.clear()
        for order in data:
            row_id = self.table.insert("", "end", values=(
                order["id"], order["full_name"], order["order_date"][:10],
                (order["delivery_date"] or "")[:10], order["address"] or "",
                order["receive_code"], order["status"], f'{order["total_amount"]:.2f}',
            ))
            self.by_row[row_id] = order
        self.selected = None
        self.count_var.set(f"Показано: {len(data)} из {total}")

    def select(self, _event) -> None:
        selected = self.table.selection()
        self.selected = self.by_row.get(selected[0]) if selected else None

    def reset(self) -> None:
        self.search_var.set("")
        self.status_var.set("Все")
        self.sort_var.set("Дата по убыванию")
        self.load()

    def add(self) -> None:
        if not self.app.can_edit():
            return
        form = OrderForm(self.app)
        self.wait_window(form)
        if form.saved:
            self.load()

    def edit(self) -> None:
        if not self.app.can_edit():
            return
        if not self.selected:
            messagebox.showerror("Ошибка", "Выберите заказ")
            return
        form = OrderForm(self.app, self.selected)
        self.wait_window(form)
        if form.saved:
            self.load()

    def delete(self) -> None:
        if not self.app.can_edit():
            return
        if not self.selected:
            messagebox.showerror("Ошибка", "Выберите заказ")
            return
        if messagebox.askyesno("Подтверждение", f'Удалить заказ №{self.selected["id"]}?'):
            with get_connection() as connection:
                connection.execute("DELETE FROM orders WHERE id = ?", (self.selected["id"],))
            self.load()


class OrderForm(tk.Toplevel):
    def __init__(self, parent: ShoeShopApp, order: dict | None = None) -> None:
        super().__init__(parent)
        self.order = order
        self.saved = False
        self.users = rows("SELECT id, full_name FROM users ORDER BY full_name")
        self.points = rows("SELECT id, address FROM pickup_points ORDER BY address")
        self.user_by_label = {self.user_label(user): user for user in self.users}
        self.point_by_label = {"Без пункта выдачи": None} | {self.point_label(point): point for point in self.points}
        self.user_var = tk.StringVar()
        self.order_date_var = tk.StringVar()
        self.delivery_date_var = tk.StringVar()
        self.point_var = tk.StringVar(value="Без пункта выдачи")
        self.code_var = tk.StringVar()
        self.status_var = tk.StringVar(value=ORDER_STATUSES[0])
        self.error_var = tk.StringVar()
        self.title("Редактирование заказа" if order else "Добавление заказа")
        self.configure(bg=PRIMARY_BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self._fill()
        self._build()

    @staticmethod
    def user_label(user: dict) -> str:
        return f'{user["id"]} - {user["full_name"]}'

    @staticmethod
    def point_label(point: dict) -> str:
        return f'{point["id"]} - {point["address"]}'

    def _fill(self) -> None:
        if self.order:
            user_label = next((label for label, user in self.user_by_label.items() if user["id"] == self.order["user_id"]), "")
            point_label = next((label for label, point in self.point_by_label.items() if point and point["id"] == self.order["pickup_point_id"]), "Без пункта выдачи")
            self.user_var.set(user_label)
            self.order_date_var.set(self.order["order_date"][:10])
            self.delivery_date_var.set((self.order["delivery_date"] or "")[:10])
            self.point_var.set(point_label)
            self.code_var.set(self.order["receive_code"])
            self.status_var.set((self.order["status"] or "").strip())

    def _build(self) -> None:
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.title(), font=(FONT_FAMILY, 16, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        ttk.Label(frame, text="Клиент*").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Combobox(frame, textvariable=self.user_var, values=list(self.user_by_label), width=48, state="readonly").grid(row=1, column=1, sticky="ew", pady=4)
        ttk.Label(frame, text="Дата заказа*").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.order_date_var, width=51).grid(row=2, column=1, sticky="ew", pady=4)
        ttk.Label(frame, text="Дата доставки").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.delivery_date_var, width=51).grid(row=3, column=1, sticky="ew", pady=4)
        ttk.Label(frame, text="Пункт выдачи").grid(row=4, column=0, sticky="w", pady=4)
        ttk.Combobox(frame, textvariable=self.point_var, values=list(self.point_by_label), width=48, state="readonly").grid(row=4, column=1, sticky="ew", pady=4)
        ttk.Label(frame, text="Код получения").grid(row=5, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.code_var, width=51).grid(row=5, column=1, sticky="ew", pady=4)
        ttk.Label(frame, text="Статус*").grid(row=6, column=0, sticky="w", pady=4)
        ttk.Combobox(frame, textvariable=self.status_var, values=ORDER_STATUSES, width=48, state="readonly").grid(row=6, column=1, sticky="ew", pady=4)

        ttk.Label(frame, text="Товары*").grid(row=7, column=0, sticky="nw", pady=4)
        self.items = tk.Text(frame, width=48, height=8)
        self.items.configure(font=(FONT_FAMILY, 10), bg=PRIMARY_BG, fg=TEXT_COLOR, insertbackground=TEXT_COLOR)
        self.items.grid(row=7, column=1, sticky="ew", pady=4)
        self.items.insert("1.0", self.items_text())

        ttk.Label(frame, text="Формат: артикул, количество. Каждый товар с новой строки.").grid(row=8, column=1, sticky="w")
        ttk.Label(frame, textvariable=self.error_var, foreground=ERROR_COLOR).grid(row=9, column=0, columnspan=2, sticky="w", pady=(8, 10))

        buttons = ttk.Frame(frame)
        buttons.grid(row=10, column=0, columnspan=2, sticky="e")
        ttk.Button(buttons, text="Сохранить", style="Accent.TButton", command=self.save).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Отмена", command=self.destroy).pack(side="left")

    def items_text(self) -> str:
        if not self.order:
            return ""
        data = rows(
            """
            SELECT products.article, order_items.quantity
            FROM order_items
            JOIN products ON products.id = order_items.product_id
            WHERE order_items.order_id = ?
            ORDER BY order_items.id
            """,
            (self.order["id"],),
        )
        return "\n".join(f'{item["article"]}, {item["quantity"]}' for item in data)

    def parse_items(self) -> list[tuple[dict, int]]:
        result = []
        for line in self.items.get("1.0", "end").splitlines():
            line = line.strip()
            if not line:
                continue
            parts = [part.strip() for part in line.replace(";", ",").split(",")]
            if len(parts) != 2:
                raise ValueError("Укажите товары в формате: артикул, количество")
            product = one("SELECT * FROM products WHERE article = ?", (parts[0],))
            if not product:
                raise ValueError(f"Товар с артикулом {parts[0]} не найден")
            try:
                quantity = int(parts[1])
            except ValueError as error:
                raise ValueError("Количество должно быть целым числом") from error
            if quantity <= 0:
                raise ValueError("Количество товара должно быть больше 0")
            result.append((product, quantity))
        if not result:
            raise ValueError("Добавьте хотя бы один товар")
        return result

    def save(self) -> None:
        try:
            user = self.user_by_label.get(self.user_var.get())
            if not user:
                raise ValueError("Выберите клиента")
            if not self.order_date_var.get().strip():
                raise ValueError("Укажите дату заказа")
            status = self.status_var.get().strip()
            if status not in ORDER_STATUSES:
                raise ValueError("Выберите статус")

            point = self.point_by_label.get(self.point_var.get())
            items = self.parse_items()
            total = round(sum(product["price"] * (100 - product["discount"]) / 100 * quantity for product, quantity in items), 2)
            with get_connection() as connection:
                if self.order:
                    order_id = self.order["id"]
                    connection.execute(
                        """
                        UPDATE orders
                        SET user_id=?, order_date=?, delivery_date=?, pickup_point_id=?, receive_code=?, status=?, total_amount=?
                        WHERE id=?
                        """,
                        (
                            user["id"], self.order_date_var.get().strip(), self.delivery_date_var.get().strip() or None,
                            point["id"] if point else None, self.code_var.get().strip(), status, total, order_id,
                        ),
                    )
                    connection.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
                else:
                    cursor = connection.execute(
                        """
                        INSERT INTO orders (user_id, order_date, delivery_date, pickup_point_id, receive_code, status, total_amount)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            user["id"], self.order_date_var.get().strip(), self.delivery_date_var.get().strip() or None,
                            point["id"] if point else None, self.code_var.get().strip(), status, total,
                        ),
                    )
                    order_id = cursor.lastrowid

                for product, quantity in items:
                    price = round(product["price"] * (100 - product["discount"]) / 100, 2)
                    connection.execute(
                        "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                        (order_id, product["id"], quantity, price),
                    )
            self.saved = True
            self.destroy()
        except (ValueError, sqlite3.IntegrityError) as error:
            self.error_var.set(str(error))
