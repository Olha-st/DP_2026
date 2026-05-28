from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QComboBox, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QPushButton,
                             QDateEdit, QMessageBox)
from PyQt5.QtCore import Qt, QDate

from dialogs.replacement_dialog import ReplacementDialog

class TeacherScheduleTab(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.setup_ui()
        self.load_teachers()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # --- Верхня панель (Фільтри) ---
        control_layout = QHBoxLayout()
        
        self.teacher_combo = QComboBox()
        self.teacher_combo.currentIndexChanged.connect(self.load_schedule)
        
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        
        self.week_combo = QComboBox()
        self.week_combo.addItems(["1", "2", "3", "4"])
        self.week_combo.currentIndexChanged.connect(self.load_schedule)
        
        self.day_combo = QComboBox()
        days = ["Понеділок", "Вівторок", "Середа", "Четвер", "П'ятниця"]
        for i, day in enumerate(days, 1):
            self.day_combo.addItem(day, userData=i)
        self.day_combo.currentIndexChanged.connect(self.load_schedule)

        # НОВЕ: Фільтр періоду (Один день або Весь тиждень)
        self.period_combo = QComboBox()
        self.period_combo.addItems(["Тільки обраний день", "Весь тиждень"])
        self.period_combo.currentIndexChanged.connect(self.load_schedule)
        
        self.date_edit.dateChanged.connect(self.sync_date_filters)
        self.sync_date_filters(QDate.currentDate())
        
        control_layout.addWidget(QLabel("Викладач:"))
        control_layout.addWidget(self.teacher_combo, stretch=2)
        control_layout.addWidget(QLabel("Дата:"))
        control_layout.addWidget(self.date_edit)
        control_layout.addWidget(QLabel("Тиждень:"))
        control_layout.addWidget(self.week_combo)
        control_layout.addWidget(QLabel("Період:"))
        control_layout.addWidget(self.period_combo)
        control_layout.addWidget(QLabel("День:"))
        control_layout.addWidget(self.day_combo)
        
        layout.addLayout(control_layout)
        
        # --- Таблиця розкладу (НОВЕ: додано колонку "День") ---
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["День", "Пара", "Група", "Предмет", "Аудиторія"])
        
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        
        self.table.setSelectionBehavior(QTableWidget.SelectRows) 
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

        # --- Кнопка призначення заміни ---
        self.btn_assign = QPushButton("Призначити заміну для обраної пари")
        self.btn_assign.setStyleSheet("background-color: #ffeeba; font-weight: bold; height: 35px;")
        self.btn_assign.clicked.connect(self.open_replacement_dialog)
        layout.addWidget(self.btn_assign)

    def sync_date_filters(self, qdate):
        day_index = qdate.dayOfWeek()
        if 1 <= day_index <= 5:
            self.day_combo.setCurrentIndex(day_index - 1)

        start_date = QDate(2026, 1, 12)
        days_diff = start_date.daysTo(qdate)
        
        if days_diff < 0:
            current_week = 1
        else:
            weeks_diff = days_diff // 7
            current_week = (weeks_diff % 4) + 1

        idx_week = self.week_combo.findText(str(current_week))
        if idx_week >= 0:
            self.week_combo.setCurrentIndex(idx_week)

    def load_teachers(self):
        self.teacher_combo.blockSignals(True)
        self.teacher_combo.clear()
        
        teachers = self.db_manager.get_all_teachers()
        for t in teachers:
            try:
                self.teacher_combo.addItem(t.full_name, userData=t.teacher_id)
            except AttributeError:
                self.teacher_combo.addItem(t['full_name'], userData=t['teacher_id'])
                
        self.teacher_combo.blockSignals(False)
        self.load_schedule()

    def load_schedule(self):
        teacher_id = self.teacher_combo.currentData()
        week = int(self.week_combo.currentText())
        
        # Перевіряємо обраний період
        if self.period_combo.currentIndex() == 0:
            # Тільки один день
            day = self.day_combo.currentData()
            self.day_combo.setEnabled(True) # Вмикаємо вибір дня
        else:
            # Весь тиждень
            day = None
            self.day_combo.setEnabled(False) # Блокуємо, бо показуємо всі дні
        
        if not teacher_id:
            return
            
        schedule_data = self.db_manager.get_teacher_schedule(teacher_id, week, day)
        
        self.table.setRowCount(0)
        day_names = {1: "Понеділок", 2: "Вівторок", 3: "Середа", 4: "Четвер", 5: "П'ятниця"}
        
        for row_idx, row_data in enumerate(schedule_data):
            self.table.insertRow(row_idx)
            
            # Визначаємо день (з бази, або той що обрали в фільтрі)
            current_day_idx = row_data.get('day_of_week', day)
            day_str = day_names.get(current_day_idx, str(current_day_idx))
            
            self.table.setItem(row_idx, 0, QTableWidgetItem(day_str))
            
            item_lesson = QTableWidgetItem(f"{row_data['lesson_number']} пара")
            item_lesson.setData(Qt.UserRole, row_data['lesson_number'])
            # Зберігаємо точний індекс дня для цієї конкретної пари
            item_lesson.setData(Qt.UserRole + 1, current_day_idx) 
            self.table.setItem(row_idx, 1, item_lesson)
            
            item_group = QTableWidgetItem(row_data['group_name'])
            item_group.setData(Qt.UserRole, row_data['group_id'])
            self.table.setItem(row_idx, 2, item_group)
            
            self.table.setItem(row_idx, 3, QTableWidgetItem(row_data['subject_name']))
            self.table.setItem(row_idx, 4, QTableWidgetItem(row_data['room_name']))
            
            for col in range(5):
                if self.table.item(row_idx, col):
                    self.table.item(row_idx, col).setTextAlignment(Qt.AlignCenter)

    def open_replacement_dialog(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Увага", "Спочатку оберіть пару з таблиці (клікніть на рядок).")
            return

        lesson_item = self.table.item(selected_row, 1)
        lesson_num = lesson_item.data(Qt.UserRole)
        day_index = lesson_item.data(Qt.UserRole + 1) # Дістаємо день саме цієї пари!
        
        group_id = self.table.item(selected_row, 2).data(Qt.UserRole)
        week_text = self.week_combo.currentText()
        
        # Вираховуємо точну дату для обраної пари (навіть якщо ми в режимі "Весь тиждень")
        qdate = self.date_edit.date()
        current_day_of_week = qdate.dayOfWeek()
        days_to_add = day_index - current_day_of_week
        exact_date = qdate.addDays(days_to_add).toString("yyyy-MM-dd")

        dialog = ReplacementDialog(self, self.db_manager, exact_date)

        idx_group = dialog.group_combo.findData(group_id)
        if idx_group >= 0: dialog.group_combo.setCurrentIndex(idx_group)

        idx_week = dialog.week_combo.findText(week_text)
        if idx_week >= 0: dialog.week_combo.setCurrentIndex(idx_week)

        idx_day = dialog.day_combo.findData(day_index)
        if idx_day >= 0: dialog.day_combo.setCurrentIndex(idx_day)

        idx_lesson = dialog.lesson_combo.findData(lesson_num)
        if idx_lesson >= 0: dialog.lesson_combo.setCurrentIndex(idx_lesson)

        from PyQt5.QtWidgets import QDialog
        if dialog.exec_() == QDialog.Accepted:
            QMessageBox.information(self, "Успіх", "Заміну успішно призначено!\nВи можете побачити її у відповідній вкладці.")