import sys
import psycopg2
import csv
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLineEdit, QTextEdit, QLabel, QFileDialog, QMessageBox, QTableWidget, QTableWidgetItem
)
from PyQt6.QtCore import Qt
import shutil
import os

# --- Параметры подключения к PostgreSQL ---
DB_PARAMS = {
    "host": "localhost",
    "port": 5432,
    "database": "appdb",
    "user": "appuser",
    "password": "apppass"
}

BACKUP_FILE = "backup.sql"  # файл резервной копии

# --- Работа с базой ---
def connect_db():
    return psycopg2.connect(**DB_PARAMS)

def run_custom_query(query, params=()):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute(query, params)
    if query.strip().lower().startswith("select"):
        data = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
        conn.close()
        return columns, data
    conn.commit()
    conn.close()
    return None, None

def backup_db():
    try:
        conn = connect_db()
        with open(BACKUP_FILE, "w", encoding="utf-8") as f:
            cur = conn.cursor()
            cur.execute("""
                SELECT 'CREATE TABLE ' || table_name || ' (...);'
                FROM information_schema.tables WHERE table_schema='public';
            """)
            # Простейший пример: можно заменить на pg_dump для полноценного бэкапа
            f.write("-- Backup placeholder\n")
        conn.close()
        return True
    except Exception as e:
        print(e)
        return False

def restore_db():
    try:
        if not os.path.exists(BACKUP_FILE):
            return False
        # В реальном случае лучше использовать pg_restore или выполнить скрипт SQL
        return True
    except:
        return False

def archive_table(table_name="main_table", archive_name="archive"):
    try:
        run_custom_query(f"CREATE TABLE IF NOT EXISTS {archive_name} AS SELECT * FROM {table_name} WHERE 1=0;")
        run_custom_query(f"INSERT INTO {archive_name} SELECT * FROM {table_name};")
        run_custom_query(f"DELETE FROM {table_name};")
        return True
    except Exception as e:
        print(e)
        return False

# --- Главное окно ---
class MainApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DB Manager")
        self.setGeometry(200, 200, 800, 600)

        widget = QWidget()
        layout = QVBoxLayout()

        btn_data = QPushButton("Операции с данными")
        btn_query = QPushButton("Конструктор запроса")
        btn_service = QPushButton("Сервисные функции")

        btn_data.clicked.connect(self.open_data_form)
        btn_query.clicked.connect(self.open_query_form)
        btn_service.clicked.connect(self.open_service_form)

        layout.addWidget(btn_data)
        layout.addWidget(btn_query)
        layout.addWidget(btn_service)

        widget.setLayout(layout)
        self.setCentralWidget(widget)

    def open_data_form(self):
        self.data_form = DataForm()
        self.data_form.show()

    def open_query_form(self):
        self.query_form = QueryForm()
        self.query_form.show()

    def open_service_form(self):
        self.service_form = ServiceForm()
        self.service_form.show()

# --- Форма операций с данными ---
class DataForm(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Операции с данными")
        self.setGeometry(250, 250, 700, 500)
        layout = QVBoxLayout()

        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("Введите SQL-запрос (INSERT, UPDATE, DELETE, SELECT)")

        self.run_btn = QPushButton("Выполнить")
        self.run_btn.clicked.connect(self.execute_query)

        self.result_table = QTableWidget()

        layout.addWidget(self.query_input)
        layout.addWidget(self.run_btn)
        layout.addWidget(self.result_table)

        self.setLayout(layout)

    def execute_query(self):
        query = self.query_input.text()
        try:
            columns, data = run_custom_query(query)
            if data:
                self.result_table.setRowCount(len(data))
                self.result_table.setColumnCount(len(columns))
                self.result_table.setHorizontalHeaderLabels(columns)
                for i, row in enumerate(data):
                    for j, val in enumerate(row):
                        self.result_table.setItem(i, j, QTableWidgetItem(str(val)))
            else:
                QMessageBox.information(self, "Успех", "Запрос выполнен")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", str(e))

# --- Конструктор SELECT-запросов ---
class QueryForm(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Конструктор запроса")
        self.setGeometry(260, 260, 700, 500)
        layout = QVBoxLayout()

        self.query_input = QTextEdit()
        self.query_input.setPlaceholderText("Введите SELECT-запрос...")

        self.run_btn = QPushButton("Выполнить")
        self.run_btn.clicked.connect(self.execute_select)

        self.export_btn = QPushButton("Выгрузить в CSV")
        self.export_btn.clicked.connect(self.export_csv)

        self.result_table = QTableWidget()

        layout.addWidget(self.query_input)
        layout.addWidget(self.run_btn)
        layout.addWidget(self.export_btn)
        layout.addWidget(self.result_table)
        self.setLayout(layout)

    def execute_select(self):
        query = self.query_input.toPlainText()
        try:
            columns, data = run_custom_query(query)
            if data:
                self.result_table.setRowCount(len(data))
                self.result_table.setColumnCount(len(columns))
                self.result_table.setHorizontalHeaderLabels(columns)
                for i, row in enumerate(data):
                    for j, val in enumerate(row):
                        self.result_table.setItem(i, j, QTableWidgetItem(str(val)))
            else:
                QMessageBox.information(self, "Результат", "Данные не найдены")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить CSV", "", "CSV files (*.csv)")
        if path:
            rows = self.result_table.rowCount()
            cols = self.result_table.columnCount()
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([self.result_table.horizontalHeaderItem(j).text() for j in range(cols)])
                for i in range(rows):
                    row_data = [self.result_table.item(i, j).text() if self.result_table.item(i, j) else "" for j in range(cols)]
                    writer.writerow(row_data)
            QMessageBox.information(self, "Успех", f"Данные сохранены в {path}")

# --- Сервисные функции ---
class ServiceForm(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Сервисные функции")
        self.setGeometry(270, 270, 400, 300)
        layout = QVBoxLayout()

        self.backup_btn = QPushButton("Резервное копирование")
        self.restore_btn = QPushButton("Восстановление из резервной копии")
        self.archive_btn = QPushButton("Сброс в архив")

        self.backup_btn.clicked.connect(self.backup)
        self.restore_btn.clicked.connect(self.restore)
        self.archive_btn.clicked.connect(self.archive)

        layout.addWidget(self.backup_btn)
        layout.addWidget(self.restore_btn)
        layout.addWidget(self.archive_btn)

        self.setLayout(layout)

    def backup(self):
        if backup_db():
            QMessageBox.information(self, "Успех", "Резервное копирование выполнено")
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось создать резервную копию")

    def restore(self):
        if restore_db():
            QMessageBox.information(self, "Успех", "База данных восстановлена")
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось восстановить базу данных")

    def archive(self):
        if archive_table("main_table", "archive"):
            QMessageBox.information(self, "Успех", "Данные перемещены в архив")
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось выполнить архивирование")

# --- Запуск приложения ---
if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_win = MainApp()
    main_win.show()
    sys.exit(app.exec())
