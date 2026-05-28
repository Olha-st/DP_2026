from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                             QTableWidget, QTableWidgetItem, QPushButton, 
                             QHeaderView, QLabel, QDialog, QMessageBox)
from PyQt5.QtCore import Qt
from dialogs.teacher_dialog import TeacherDialog
import random
import string

class TeachersTab(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        
        self.layout = QVBoxLayout(self)
        
        # 1. Заголовок
        self.title_label = QLabel("Управління списком викладачів")
        self.title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        self.layout.addWidget(self.title_label)
        
        # 2. Панель з кнопками
        self.button_layout = QHBoxLayout()
        
        self.btn_add = QPushButton("+ Додати викладача")
        self.btn_add.clicked.connect(self.add_teacher)
        self.btn_add.setObjectName("btnAdd")
        
        self.btn_delete = QPushButton("- Видалити викладача")
        self.btn_delete.setObjectName("btnDelete")
        self.btn_delete.clicked.connect(self.delete_teacher)
        
        self.button_layout.addWidget(self.btn_add)
        self.button_layout.addWidget(self.btn_delete)
        self.button_layout.addStretch()
        
        self.layout.addLayout(self.button_layout)
        
        # 3. Таблиця для відображення даних
        self.table = QTableWidget()
        self.table.setColumnCount(4) # Залишили 4 колонки (без ID)
        self.table.setHorizontalHeaderLabels([
            "ПІБ викладача", "Кафедра", "Секретний код (TG)", "Telegram Chat ID"
        ])
        
        # Розтягуємо колонки
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch) # ПІБ розтягується
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents) # Кафедра по ширині тексту
        
        # Виділяти цілий рядок при кліку (зручно для видалення)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers) # Забороняємо ручне редагування тексту клітинок
        
        self.layout.addWidget(self.table)
        
        self.table.itemDoubleClicked.connect(self.edit_teacher)

        self.current_teachers = []
        self.load_data()

    def load_data(self):
        # Отримуємо список викладачів
        teachers = self.db_manager.get_all_teachers()
        
        # Сортуємо їх за назвою кафедри за алфавітом
        # Якщо department_name порожнє (None), використовуємо порожній рядок "", щоб уникнути помилок
        self.current_teachers = sorted(teachers, key=lambda t: (t.department_name or "").lower())
        
        self.table.setRowCount(len(self.current_teachers))

        for row_index, teacher in enumerate(self.current_teachers):
            
            item_name = QTableWidgetItem(teacher.full_name)
            # Ховаємо об'єкт викладача всередині клітинки з іменем (на випадок, якщо знадобиться)
            item_name.setData(Qt.UserRole, teacher)
            
            item_dept = QTableWidgetItem(teacher.department_name if teacher.department_name else "--- Без кафедри ---")
            
            item_code = QTableWidgetItem(teacher.secret_code if teacher.secret_code else "")
            
            tg_status = "Підключено" if teacher.telegram_chat_id else "Немає"
            item_tg = QTableWidgetItem(tg_status)
            
            # Вставляємо клітинки (індекси змістилися, бо немає ID)
            self.table.setItem(row_index, 0, item_name)
            self.table.setItem(row_index, 1, item_dept)
            self.table.setItem(row_index, 2, item_code)
            self.table.setItem(row_index, 3, item_tg)

    def add_teacher(self):
        departments = self.db_manager.get_all_departments()
        dialog = TeacherDialog(self, departments_list=departments)
        
        if dialog.exec_() == QDialog.Accepted:
            # Отримуємо об'єкт Teacher з діалогу
            teacher_obj = dialog.teacher
            
            # Генеруємо секретний код (6 символів)
            secret_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            
            # Просто записуємо цей код як атрибут об'єкта
            teacher_obj.secret_code = secret_code
            
            # Зберігаємо в базу
            self.db_manager.add_teacher(teacher_obj)
            
            # Оновлюємо таблицю на екрані
            self.load_data()

    def edit_teacher(self, item):
        row = item.row()
        selected_teacher = self.current_teachers[row]

        departments = self.db_manager.get_all_departments()
        dialog = TeacherDialog(self, teacher=selected_teacher, departments_list=departments)
        
        if dialog.exec_() == QDialog.Accepted:
            self.db_manager.update_teacher(dialog.teacher)
            self.load_data()

    def delete_teacher(self):
        """Видаляє обраного викладача після підтвердження"""
        selected_row = self.table.currentRow()
        
        if selected_row < 0:
            QMessageBox.warning(self, "Увага", "Спочатку оберіть викладача з таблиці (клікніть на рядок).")
            return
            
        selected_teacher = self.current_teachers[selected_row]
        
        reply = QMessageBox.question(
            self, 
            "Підтвердження", 
            f"Ви дійсно хочете видалити викладача\n'{selected_teacher.full_name}'?\n\nУВАГА: Це також може видалити його розклад!",
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.db_manager.delete_teacher(selected_teacher.teacher_id)
            self.load_data()