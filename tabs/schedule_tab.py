from PyQt5.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout, 
                             QTableWidget, QTableWidgetItem, QPushButton, 
                             QLabel, QHeaderView, QComboBox, QButtonGroup, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont
import datetime
from dialogs.schedule_dialog import ScheduleDialog

class ScheduleTab(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        
        self.layout = QVBoxLayout(self)
        
        # 1. Верхня панель: Вибір групи
        self.top_panel = QHBoxLayout()
        self.group_combo = QComboBox()
        self.group_combo.setMinimumWidth(200)
        self.group_combo.currentIndexChanged.connect(self.load_schedule_matrix)
        
        self.top_panel.addWidget(QLabel("Оберіть групу:"))
        self.top_panel.addWidget(self.group_combo)

        # ОНОВЛЕНО: Використовуємо ObjectName замість setStyleSheet
        self.btn_delete = QPushButton("- Видалити заняття")
        self.btn_delete.setObjectName("btnDelete") 
        self.btn_delete.clicked.connect(self.delete_selected_lesson)
        self.top_panel.addWidget(self.btn_delete)

        self.top_panel.addStretch()

        # ==========================================
        # НОВЕ: Інформаційна плашка про поточний тиждень
        # ==========================================
        self.current_week_label = QLabel("Поточний тиждень: ?")
        # Даємо їй красивий зелений стиль "бейджика", щоб вона виділялась, але не виглядала як кнопка
        self.current_week_label.setStyleSheet("""
            background-color: #d4edda; 
            color: #155724; 
            border: 1px solid #c3e6cb; 
            border-radius: 5px; 
            padding: 6px 12px; 
            font-weight: bold;
        """)
        self.top_panel.addWidget(self.current_week_label)
        # ==========================================



        self.layout.addLayout(self.top_panel)
        
        # 2. Панель вибору тижня
        self.week_panel = QHBoxLayout()
        self.week_panel.addWidget(QLabel("📅 Оберіть тиждень:"))
        
        self.week_group = QButtonGroup(self)
        self.week_buttons = []
        
        for i in range(1, 5):
            btn = QPushButton(f"{i} тиждень")
            btn.setCheckable(True) # Робить кнопку перемикачем (для підсвічування активної)
            btn.clicked.connect(self.load_schedule_matrix)
            self.week_group.addButton(btn, i)
            self.week_buttons.append(btn)
            self.week_panel.addWidget(btn)
            
        self.week_panel.addStretch()
        self.layout.addLayout(self.week_panel)
        
        # 3. Заголовок розкладу
        self.title_label = QLabel("Розклад групи")
        self.title_label.setStyleSheet("font-size: 18px; font-weight: bold; margin: 10px 0px; color: #1a3b5c;")
        self.layout.addWidget(self.title_label)
        
        # 4. Матриця розкладу
        self.table = QTableWidget()
        self.table.setColumnCount(5) # Пн - Пт
        self.table.setHorizontalHeaderLabels(["Понеділок", "Вівторок", "Середа", "Четвер", "П'ятниця"])
        
        # Встановлюємо 7 пар і їх час
        self.table.setRowCount(7)
        self.lesson_times = [
            "1\n8:00 - 9:20", 
            "2\n9:30 - 10:50", 
            "3\n11:10 - 12:30", 
            "4\n12:40 - 14:00", 
            "5\n14:10 - 15:30", 
            "6\n15:40 - 17:00",
            "7\n17:10 - 18:30"
        ]
        self.table.setVerticalHeaderLabels(self.lesson_times)
        
        # Налаштування вигляду таблиці
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.setWordWrap(True)
        
        # ОНОВЛЕНО: Вмикаємо чергування кольорів рядків (зебру)
        self.table.setAlternatingRowColors(True) 
        
        self.layout.addWidget(self.table)
        
        # Завантажуємо початкові дані
        self.set_current_week()
        self.load_groups()
        self.load_schedule_matrix()
        
        # Підключаємо подвійний клік по клітинці таблиці
        self.table.cellDoubleClicked.connect(self.on_cell_double_clicked)

    def set_current_week(self):
        """Вираховує поточний тиждень від 12 січня 2026 року"""
               
        start_date = datetime.date(2026, 1, 12)
        today = datetime.date.today()
        
        if today < start_date:
            current_week = 1
        else:
            days_diff = (today - start_date).days
            weeks_diff = days_diff // 7
            current_week = (weeks_diff % 4) + 1
            
        self.current_week_label.setText(f"🟢 Поточний тиждень: {current_week}")
            
        # Натискаємо кнопку поточного тижня
        self.week_buttons[current_week - 1].setChecked(True)

    def load_groups(self):
        """Заповнює випадаючий список групами"""
        self.group_combo.blockSignals(True) # Тимчасово блокуємо сигнали, щоб не спамити оновлення таблиці
        self.group_combo.clear()
        
        groups = self.db_manager.get_all_groups()
        for group in groups:
            self.group_combo.addItem(group['name'], userData=group['group_id'])
            
        self.group_combo.blockSignals(False)
        self.load_schedule_matrix()

    
    def load_schedule_matrix(self):
        """Малює саму сітку розкладу для обраної групи та тижня"""
        group_id = self.group_combo.currentData()
        group_name = self.group_combo.currentText()
        active_week = self.week_group.checkedId()
        
        # Перевіряємо, чи обрана група і чи обраний тиждень
        if not group_id or active_week == -1:
            return
            
        self.title_label.setText(f"Розклад групи: {group_name} ({active_week} тиждень)")
        
        # 1. Очищаємо таблицю (ставимо прочерки скрізь)
        for row in range(7):
            for col in range(5):
                empty_item = QTableWidgetItem("—")
                empty_item.setTextAlignment(Qt.AlignCenter)
                empty_item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                self.table.setItem(row, col, empty_item)
                
        # 2. Отримуємо розклад з бази (ПЕРЕДАЄМО group_id ТА active_week)
        schedule_data = self.db_manager.get_schedule_for_group(group_id, active_week)
        
        # 3. Заповнюємо клітинки даними
        for entry in schedule_data:
            # Рядок = номер пари (мінус 1, бо масиви з 0), Стовпець = день тижня (мінус 1)
            row = entry.lesson_number - 1
            col = entry.day_of_week - 1
            
            # Якщо пара потрапляє в понеділок-п'ятницю і з 1 по 7 пару
            if 0 <= row < 7 and 0 <= col < 5:
                # Формуємо текст з переносами рядків
                text = f"{entry.subject_name}\n{entry.teacher_name}\n{entry.room_name}"
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignCenter)
                
                # Робимо клітинки з парами трохи синіми для краси
                from PyQt5.QtGui import QColor # Якщо раніше не імпортували
                item.setBackground(QColor("#f0f4f8"))
                
                # Забороняємо редагувати клітинку напряму
                item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                
                # ХОВАЄМО об'єкт розкладу в клітинку (знадобиться для замін)
                item.setData(Qt.UserRole, entry)
                
                self.table.setItem(row, col, item)
                
        # Підганяємо висоту рядків під текст
        self.table.resizeRowsToContents()

    def on_cell_double_clicked(self, row, col):
        """Викликається при подвійному кліку на клітинку розкладу"""
        group_id = self.group_combo.currentData()
        active_week = self.week_group.checkedId()

        if not group_id or active_week == -1:
            return

        # Вираховуємо день і пару з координат таблиці
        lesson_number = row + 1
        day_of_week = col + 1

        # Перевіряємо, чи є в цій клітинці вже збережене заняття
        item = self.table.item(row, col)
        existing_entry = item.data(Qt.UserRole) if item else None

        # Відкриваємо діалог
        dialog = ScheduleDialog(
            parent=self, 
            db_manager=self.db_manager,
            group_id=group_id,
            week_number=active_week,
            day_of_week=day_of_week,
            lesson_number=lesson_number,
            entry=existing_entry
        )

        if dialog.exec_() == QDialog.Accepted:
            # Якщо користувач зберіг дані — перемальовуємо матрицю
            self.load_schedule_matrix()

    def delete_selected_lesson(self):
        """Видаляє заняття, яке зараз виділене в таблиці"""
        # Отримуємо всі виділені клітинки
        selected_items = self.table.selectedItems()
        
        # Якщо користувач нічого не виділив
        if not selected_items:
            QMessageBox.warning(self, "Помилка", "Будь ласка, оберіть заняття в таблиці для видалення.")
            return
            
        item = selected_items[0]
        # Дістаємо захований об'єкт заняття (якщо він там є)
        entry = item.data(Qt.UserRole)
        
        # Якщо клітинка порожня (там просто "—")
        if not entry:
            QMessageBox.warning(self, "Помилка", "У цій клітинці немає заняття для видалення!")
            return
            
        # Запитуємо підтвердження
        reply = QMessageBox.question(self, 'Підтвердження', 
                                     f"Ви дійсно хочете видалити заняття:\n'{entry.subject_name}'?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                                     
        if reply == QMessageBox.Yes:
            # Пробуємо видалити
            success = self.db_manager.delete_schedule(entry.schedule_id)
            
            if success:
                self.load_schedule_matrix() # Оновлюємо таблицю, якщо все ок
            else:
                QMessageBox.warning(
                    self, 
                    "Помилка видалення", 
                    "Не вдалося видалити це заняття!\n\n"
                    "Для нього вже існують зв'язані записи (наприклад, призначена Заміна). "
                    "Спочатку видаліть заміни для цієї пари, а потім видаляйте її з розкладу."
                )