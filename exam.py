import sqlite3
import os
import shutil
from datetime import datetime

from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PIL import Image

# ======================== НАСТРОЙКИ ========================
DB_NAME = "store.db"
IMG_FOLDER = "product_images"
PLACEHOLDER_IMG = "picture.png"
DEFAULT_IMG = "default.png"


# ======================== ИНИЦИАЛИЗАЦИЯ БД ========================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.executescript('''
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS Category (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Manufacturer (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Supplier (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Product (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            description TEXT,
            manufacturer_id INTEGER NOT NULL,
            supplier_id INTEGER NOT NULL,
            price REAL NOT NULL CHECK(price >= 0),
            unit TEXT,
            quantity INTEGER NOT NULL CHECK(quantity >= 0),
            discount REAL DEFAULT 0 CHECK(discount >= 0 AND discount <= 100),
            image_path TEXT,
            FOREIGN KEY (category_id) REFERENCES Category(id),
            FOREIGN KEY (manufacturer_id) REFERENCES Manufacturer(id),
            FOREIGN KEY (supplier_id) REFERENCES Supplier(id)
        );

        CREATE TABLE IF NOT EXISTS User (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT CHECK(role IN ('client', 'manager', 'admin'))
        );

        CREATE TABLE IF NOT EXISTS "Order" (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            status TEXT CHECK(status IN ('new', 'processed', 'issued')),
            pickup_point TEXT,
            order_date TEXT NOT NULL,
            issue_date TEXT,
            FOREIGN KEY (product_id) REFERENCES Product(id) ON DELETE RESTRICT
        );
    ''')

    # начальные данные
    cur.execute("SELECT COUNT(*) FROM Category")
    if cur.fetchone()[0] == 0:
        cur.executemany("INSERT INTO Category (name) VALUES (?)", [("Кроссовки",), ("Ботинки",), ("Сандалии",)])
        cur.executemany("INSERT INTO Manufacturer (name) VALUES (?)", [("Nike",), ("Adidas",), ("Reebok",)])
        cur.executemany("INSERT INTO Supplier (name) VALUES (?)", [("ООО СпортТовары",), ("ИП ОбувьОпт",)])
        cur.execute("INSERT INTO User (login, password, full_name, role) VALUES (?,?,?,?)",
                    ("admin", "admin123", "Иванов Иван Иванович", "admin"))
        cur.execute("INSERT INTO User (login, password, full_name, role) VALUES (?,?,?,?)",
                    ("manager", "manager", "Петрова Анна Сергеевна", "manager"))
        cur.execute("INSERT INTO User (login, password, full_name, role) VALUES (?,?,?,?)",
                    ("client", "client", "Сидоров Алексей", "client"))

        cur.execute('''
            INSERT INTO Product (name, category_id, description, manufacturer_id, supplier_id,
                                 price, unit, quantity, discount, image_path)
            VALUES (?,1,?,1,1,5000.0,"пара",100,10,NULL)
        ''', ("Кроссовки Air", "Спортивные кроссовки"))
    conn.commit()
    conn.close()


def ensure_folders():
    if not os.path.exists(IMG_FOLDER):
        os.makedirs(IMG_FOLDER)
    if not os.path.exists(PLACEHOLDER_IMG):
        img = Image.new('RGB', (300, 200), color='lightgray')
        img.save(PLACEHOLDER_IMG)
    if not os.path.exists(DEFAULT_IMG):
        img = Image.new('RGB', (300, 200), color='gray')
        img.save(DEFAULT_IMG)


def resize_image_for_qt(path, size=(100, 100)):
    try:
        if not path or not os.path.exists(path):
            path = PLACEHOLDER_IMG
        img = Image.open(path)
        img = img.resize(size, Image.Resampling.LANCZOS)
        img = img.convert("RGBA")
        data = img.tobytes("raw", "RGBA")
        qimage = QImage(data, img.width, img.height, QImage.Format.Format_RGBA8888)
        return QPixmap.fromImage(qimage)
    except:
        return QPixmap(PLACEHOLDER_IMG).scaled(*size)


# ======================== ГЛАВНОЕ ОКНО ========================
class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Авторизация")
        self.setFixedSize(300, 200)
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Логин:"))
        self.login_edit = QLineEdit()
        layout.addWidget(self.login_edit)

        layout.addWidget(QLabel("Пароль:"))
        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.pass_edit)

        btn_login = QPushButton("Войти")
        btn_login.clicked.connect(self.login)
        layout.addWidget(btn_login)

        btn_guest = QPushButton("Войти как гость")
        btn_guest.clicked.connect(self.guest_login)
        layout.addWidget(btn_guest)

        self.setLayout(layout)

    def login(self):
        login = self.login_edit.text()
        pwd = self.pass_edit.text()
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("SELECT id, full_name, role FROM User WHERE login=? AND password=?", (login, pwd))
        user = cur.fetchone()
        conn.close()
        if user:
            self.main_app = MainWindow(user[0], user[1], user[2])
            self.main_app.show()
            self.close()
        else:
            QMessageBox.critical(self, "Ошибка", "Неверный логин или пароль")

    def guest_login(self):
        self.main_app = MainWindow(None, "Гость", "guest")
        self.main_app.show()
        self.close()


class MainWindow(QMainWindow):
    def __init__(self, user_id, full_name, role):
        super().__init__()
        self.user_id = user_id
        self.full_name = full_name
        self.role = role
        self.setWindowTitle("Обувной магазин")
        self.resize(1200, 700)

        # центральный виджет
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # верхняя панель
        top = QHBoxLayout()
        top.addWidget(QLabel(f"Пользователь: {self.full_name}"))
        top.addStretch()
        logout_btn = QPushButton("Выйти")
        logout_btn.clicked.connect(self.logout)
        top.addWidget(logout_btn)
        main_layout.addLayout(top)

        # вкладки
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # вкладка Товары
        self.products_tab = QWidget()
        self.tabs.addTab(self.products_tab, "Товары")
        self.setup_products_tab()

        # вкладка Заказы (для manager/admin)
        if self.role in ("manager", "admin"):
            self.orders_tab = QWidget()
            self.tabs.addTab(self.orders_tab, "Заказы")
            self.setup_orders_tab()

    def logout(self):
        self.login_win = LoginWindow()
        self.login_win.show()
        self.close()

    # -------------------- ТОВАРЫ --------------------
    def setup_products_tab(self):
        layout = QVBoxLayout(self.products_tab)

        # фильтры
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Поиск:"))
        self.search_edit = QLineEdit()
        self.search_edit.textChanged.connect(self.load_products)
        filter_layout.addWidget(self.search_edit)

        filter_layout.addWidget(QLabel("Поставщик:"))
        self.supplier_combo = QComboBox()
        self.supplier_combo.currentTextChanged.connect(self.load_products)
        filter_layout.addWidget(self.supplier_combo)

        filter_layout.addWidget(QLabel("Сортировка по кол-ву:"))
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Нет", "Возрастание", "Убывание"])
        self.sort_combo.currentTextChanged.connect(self.load_products)
        filter_layout.addWidget(self.sort_combo)

        layout.addLayout(filter_layout)

        # таблица товаров
        self.product_table = QTableWidget()
        self.product_table.setColumnCount(10)
        self.product_table.setHorizontalHeaderLabels(
            ["ID", "Фото", "Название", "Категория", "Производитель", "Поставщик", "Цена", "Кол-во", "Скидка", "Итого"])
        self.product_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.product_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.product_table.doubleClicked.connect(self.on_product_double_click)
        layout.addWidget(self.product_table)

        # кнопки для админа
        if self.role == "admin":
            btn_layout = QHBoxLayout()
            add_btn = QPushButton("Добавить товар")
            add_btn.clicked.connect(lambda: self.add_edit_product())
            del_btn = QPushButton("Удалить товар")
            del_btn.clicked.connect(self.delete_product)
            btn_layout.addWidget(add_btn)
            btn_layout.addWidget(del_btn)
            layout.addLayout(btn_layout)

        self.load_suppliers()
        self.load_products()

    def load_suppliers(self):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("SELECT name FROM Supplier")
        suppliers = ["Все поставщики"] + [row[0] for row in cur.fetchall()]
        conn.close()
        self.supplier_combo.clear()
        self.supplier_combo.addItems(suppliers)

    def load_products(self):
        self.product_table.setRowCount(0)
        query = '''
            SELECT p.id, p.name, c.name, m.name, s.name, p.price, p.quantity, p.discount,
                   p.image_path, p.description, p.unit
            FROM Product p
            JOIN Category c ON p.category_id=c.id
            JOIN Manufacturer m ON p.manufacturer_id=m.id
            JOIN Supplier s ON p.supplier_id=s.id
            WHERE 1=1
        '''
        params = []
        search = self.search_edit.text().strip()
        if search:
            query += " AND (p.name LIKE ? OR p.description LIKE ? OR c.name LIKE ? OR m.name LIKE ? OR s.name LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like, like, like, like])
        supplier = self.supplier_combo.currentText()
        if supplier != "Все поставщики":
            query += " AND s.name = ?"
            params.append(supplier)
        sort = self.sort_combo.currentText()
        if sort == "Возрастание":
            query += " ORDER BY p.quantity ASC"
        elif sort == "Убывание":
            query += " ORDER BY p.quantity DESC"
        else:
            query += " ORDER BY p.id"

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        conn.close()

        for row in rows:
            prod_id, name, cat, man, sup, price, qty, discount, img_path, desc, unit = row
            final_price = price * (100 - discount) / 100
            price_str = f"{price:.2f}"
            if discount > 0:
                price_str = f"~~{price:.2f}~~ {final_price:.2f}"

            row_idx = self.product_table.rowCount()
            self.product_table.insertRow(row_idx)
            self.product_table.setItem(row_idx, 0, QTableWidgetItem(str(prod_id)))
            # фото
            pix = resize_image_for_qt(img_path if img_path else PLACEHOLDER_IMG, (80, 80))
            label_pix = QLabel()
            label_pix.setPixmap(pix)
            label_pix.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.product_table.setCellWidget(row_idx, 1, label_pix)

            self.product_table.setItem(row_idx, 2, QTableWidgetItem(name))
            self.product_table.setItem(row_idx, 3, QTableWidgetItem(cat))
            self.product_table.setItem(row_idx, 4, QTableWidgetItem(man))
            self.product_table.setItem(row_idx, 5, QTableWidgetItem(sup))
            self.product_table.setItem(row_idx, 6, QTableWidgetItem(price_str))
            self.product_table.setItem(row_idx, 7, QTableWidgetItem(str(qty)))
            self.product_table.setItem(row_idx, 8, QTableWidgetItem(f"{discount}%"))
            self.product_table.setItem(row_idx, 9, QTableWidgetItem(f"{final_price:.2f}"))

            # подсветка строк
            color = None
            if qty == 0:
                color = QColor(173, 216, 230)  # голубой
            elif discount > 15:
                color = QColor(46, 139, 87)  # #2E8B57
            if color:
                for col in range(self.product_table.columnCount()):
                    item = self.product_table.item(row_idx, col)
                    if item:
                        item.setBackground(color)
                    else:
                        # для ячейки с фото
                        self.product_table.cellWidget(row_idx, col).setStyleSheet(f"background-color: {color.name()};")

    def on_product_double_click(self, index):
        if self.role == "admin":
            row = index.row()
            prod_id = int(self.product_table.item(row, 0).text())
            self.add_edit_product(prod_id)

    def add_edit_product(self, product_id=None):
        dialog = QDialog(self)
        dialog.setWindowTitle("Редактирование товара" if product_id else "Добавление товара")
        dialog.setModal(True)
        layout = QFormLayout(dialog)

        fields = {}
        fields["name"] = QLineEdit()
        layout.addRow("Название:", fields["name"])

        fields["category"] = QComboBox()
        fields["description"] = QTextEdit()
        fields["manufacturer"] = QComboBox()
        fields["supplier"] = QComboBox()
        fields["price"] = QLineEdit()
        fields["unit"] = QLineEdit()
        fields["quantity"] = QLineEdit()
        fields["discount"] = QLineEdit()

        layout.addRow("Категория:", fields["category"])
        layout.addRow("Описание:", fields["description"])
        layout.addRow("Производитель:", fields["manufacturer"])
        layout.addRow("Поставщик:", fields["supplier"])
        layout.addRow("Цена:", fields["price"])
        layout.addRow("Ед. изм.:", fields["unit"])
        layout.addRow("Количество:", fields["quantity"])
        layout.addRow("Скидка (%):", fields["discount"])

        fields["image_path"] = QLineEdit()
        btn_img = QPushButton("Выбрать фото")
        img_layout = QHBoxLayout()
        img_layout.addWidget(fields["image_path"])
        img_layout.addWidget(btn_img)
        layout.addRow("Фото:", img_layout)

        # загрузка справочников
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("SELECT id, name FROM Category")
        cats = cur.fetchall()
        cur.execute("SELECT id, name FROM Manufacturer")
        mans = cur.fetchall()
        cur.execute("SELECT id, name FROM Supplier")
        supps = cur.fetchall()
        conn.close()

        for combo, data in [(fields["category"], cats), (fields["manufacturer"], mans), (fields["supplier"], supps)]:
            for id_, name in data:
                combo.addItem(name, id_)

        if product_id:
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("SELECT * FROM Product WHERE id=?", (product_id,))
            prod = cur.fetchone()
            conn.close()
            if prod:
                fields["name"].setText(prod[1])
                fields["category"].setCurrentIndex(fields["category"].findData(prod[2]))
                fields["description"].setPlainText(prod[3] or "")
                fields["manufacturer"].setCurrentIndex(fields["manufacturer"].findData(prod[4]))
                fields["supplier"].setCurrentIndex(fields["supplier"].findData(prod[5]))
                fields["price"].setText(str(prod[6]))
                fields["unit"].setText(prod[7] or "")
                fields["quantity"].setText(str(prod[8]))
                fields["discount"].setText(str(prod[9]))
                fields["image_path"].setText(prod[10] or "")

        def select_image():
            fname, _ = QFileDialog.getOpenFileName(dialog, "Выбрать фото", "", "Images (*.png *.jpg *.jpeg)")
            if fname:
                fields["image_path"].setText(fname)

        btn_img.clicked.connect(select_image)

        def save():
            try:
                cat_id = fields["category"].currentData()
                man_id = fields["manufacturer"].currentData()
                sup_id = fields["supplier"].currentData()
                price = float(fields["price"].text())
                qty = int(fields["quantity"].text())
                discount = float(fields["discount"].text() or 0)
                img_path = fields["image_path"].text()
                if img_path and os.path.exists(img_path):
                    new_path = os.path.join(IMG_FOLDER, f"prod_{datetime.now().timestamp()}.png")
                    shutil.copyfile(img_path, new_path)
                    img_path = new_path
                conn = sqlite3.connect(DB_NAME)
                cur = conn.cursor()
                if product_id:
                    cur.execute('''UPDATE Product SET name=?, category_id=?, description=?, manufacturer_id=?,
                                   supplier_id=?, price=?, unit=?, quantity=?, discount=?, image_path=?
                                   WHERE id=?''',
                                (fields["name"].text(), cat_id, fields["description"].toPlainText(), man_id, sup_id,
                                 price, fields["unit"].text(), qty, discount, img_path, product_id))
                else:
                    cur.execute('''INSERT INTO Product (name, category_id, description, manufacturer_id, supplier_id,
                                   price, unit, quantity, discount, image_path)
                                   VALUES (?,?,?,?,?,?,?,?,?,?)''',
                                (fields["name"].text(), cat_id, fields["description"].toPlainText(), man_id, sup_id,
                                 price, fields["unit"].text(), qty, discount, img_path))
                conn.commit()
                conn.close()
                dialog.accept()
                self.load_products()
            except Exception as e:
                QMessageBox.critical(dialog, "Ошибка", str(e))

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(save)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        dialog.exec()

    def delete_product(self):
        row = self.product_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Предупреждение", "Выберите товар")
            return
        prod_id = int(self.product_table.item(row, 0).text())
        if QMessageBox.question(self, "Удаление", "Удалить товар?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            try:
                cur.execute("DELETE FROM Product WHERE id=?", (prod_id,))
                conn.commit()
            except sqlite3.IntegrityError:
                QMessageBox.critical(self, "Ошибка", "Товар присутствует в заказе, удаление невозможно")
            conn.close()
            self.load_products()

    # -------------------- ЗАКАЗЫ (МОДУЛЬ 4 - база) --------------------
    def setup_orders_tab(self):
        layout = QVBoxLayout(self.orders_tab)
        self.order_table = QTableWidget()
        self.order_table.setColumnCount(6)
        self.order_table.setHorizontalHeaderLabels(
            ["ID", "Товар", "Статус", "Пункт выдачи", "Дата заказа", "Дата выдачи"])
        layout.addWidget(self.order_table)
        self.load_orders()

        if self.role == "admin":
            btn_layout = QHBoxLayout()
            add_btn = QPushButton("Добавить заказ")
            add_btn.clicked.connect(self.add_order)
            del_btn = QPushButton("Удалить заказ")
            del_btn.clicked.connect(self.delete_order)
            btn_layout.addWidget(add_btn)
            btn_layout.addWidget(del_btn)
            layout.addLayout(btn_layout)

    def load_orders(self):
        self.order_table.setRowCount(0)
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute('''
            SELECT o.id, p.name, o.status, o.pickup_point, o.order_date, o.issue_date
            FROM "Order" o JOIN Product p ON o.product_id=p.id
        ''')
        rows = cur.fetchall()
        conn.close()
        for row in rows:
            r = self.order_table.rowCount()
            self.order_table.insertRow(r)
            for c, val in enumerate(row):
                self.order_table.setItem(r, c, QTableWidgetItem(str(val)))

    def add_order(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Новый заказ")
        layout = QFormLayout(dialog)

        product_combo = QComboBox()
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("SELECT id, name FROM Product")
        for pid, pname in cur.fetchall():
            product_combo.addItem(pname, pid)
        conn.close()
        layout.addRow("Товар:", product_combo)

        status_combo = QComboBox()
        status_combo.addItems(["new", "processed", "issued"])
        layout.addRow("Статус:", status_combo)

        pickup = QLineEdit()
        layout.addRow("Пункт выдачи:", pickup)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)

        def save():
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute('''
                INSERT INTO "Order" (product_id, status, pickup_point, order_date)
                VALUES (?,?,?,date('now'))
            ''', (product_combo.currentData(), status_combo.currentText(), pickup.text()))
            conn.commit()
            conn.close()
            dialog.accept()
            self.load_orders()

        buttons.accepted.connect(save)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        dialog.setLayout(layout)
        dialog.exec()

    def delete_order(self):
        row = self.order_table.currentRow()
        if row < 0:
            return
        order_id = int(self.order_table.item(row, 0).text())
        if QMessageBox.question(self, "Удаление", "Удалить заказ?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("DELETE FROM \"Order\" WHERE id=?", (order_id,))
            conn.commit()
            conn.close()
            self.load_orders()


# ======================== ЗАПУСК ========================
if __name__ == "__main__":
    ensure_folders()
    init_db()
    app = QApplication([])
    login = LoginWindow()
    login.show()
    app.exec()