# Файл: dialogs/schedule_dialog.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                             QComboBox, QPushButton, QMessageBox)
from classes import ScheduleEntry

class ScheduleDialog(QDialog):
    def __init__(self, parent, db_manager, group_id, week_number, day_of_week, lesson_number, entry=None):
        super().__init__(parent)
        self.db_manager = db_manager
        
        # Фіксовані дані (куди саме ми додаємо пару)
        self.group_id = group_id
        self.week_number = week_number
        self.day_of_week = day_of_week
        self.lesson_number = lesson_number
        
        # Об'єкт для редагування (якщо клікнули по вже існуючій парі)
        self.entry = entry 
        
        self.setWindowTitle("Призначити заняття" if not entry else "Редагувати заняття")
        self.resize(400, 200)
        
        self.layout = QVBoxLayout(self)
        self.form_layout = QFormLayout()
        
        # --- Створюємо випадаючі списки ---
        self.subject_combo = QComboBox()
        self.teacher_combo = QComboBox()
        self.room_combo = QComboBox()
        
        # Заповнюємо предмети
        self.subject_combo.addItem("--- Оберіть предмет ---", userData=None)
        for sub in self.db_manager.get_all_subjects():
            self.subject_combo.addItem(sub.name, userData=sub.subject_id)
            
        # Заповнюємо викладачів
        self.teacher_combo.addItem("--- Оберіть викладача ---", userData=None)
        for t in self.db_manager.get_all_teachers():
            self.teacher_combo.addItem(t.full_name, userData=t.teacher_id)
            
        # Заповнюємо аудиторії
        self.room_combo.addItem("--- Оберіть аудиторію ---", userData=None)
        for r in self.db_manager.get_all_rooms():
            self.room_combo.addItem(r['name'], userData=r['room_id'])
            
        self.form_layout.addRow("Предмет (*):", self.subject_combo)
        self.form_layout.addRow("Викладач (*):", self.teacher_combo)
        self.form_layout.addRow("Аудиторія (*):", self.room_combo)
        self.layout.addLayout(self.form_layout)
        
        # --- Кнопки ---
        self.button_layout = QHBoxLayout()
        self.btn_save = QPushButton("Зберегти")
        self.btn_cancel = QPushButton("Скасувати")
        
        self.btn_save.clicked.connect(self.save_data)
        self.btn_cancel.clicked.connect(self.reject)
        
        self.button_layout.addWidget(self.btn_save)
        self.button_layout.addWidget(self.btn_cancel)
        
        # Якщо редагуємо – додаємо кнопку "Видалити"
        if self.entry:
            self.btn_delete = QPushButton("Видалити пару")
            self.btn_delete.setStyleSheet("background-color: #ffcccc;")
            self.btn_delete.clicked.connect(self.delete_entry)
            self.button_layout.insertWidget(0, self.btn_delete)
            
            # Встановлюємо активні значення у списках
            self.set_combo_index(self.subject_combo, self.entry.subject_id)
            self.set_combo_index(self.teacher_combo, self.entry.teacher_id)
            self.set_combo_index(self.room_combo, self.entry.room_id)
            
        self.layout.addLayout(self.button_layout)

    def set_combo_index(self, combo, target_data):
        """Допоміжна функція для вибору правильного рядка у списку"""
        if target_data:
            index = combo.findData(target_data)
            if index >= 0:
                combo.setCurrentIndex(index)

    def save_data(self):
        sub_id = self.subject_combo.currentData()
        teacher_id = self.teacher_combo.currentData()
        room_id = self.room_combo.currentData()
        
        if not sub_id or not teacher_id or not room_id:
            QMessageBox.warning(self, "Помилка", "Будь ласка, заповніть усі поля!")
            return
        
        # ==========================================
        # НОВА ПЕРЕВІРКА НА НАКЛАДКИ
        # ==========================================
        # Якщо ми редагуємо існуючу пару, передаємо її ID, щоб не порівнювати пару саму з собою
        exclude_id = self.entry.schedule_id if self.entry else None
        
        has_conflict, error_msg = self.db_manager.check_schedule_conflict(
            self.week_number, self.day_of_week, self.lesson_number, 
            teacher_id, room_id, exclude_id
        )
        
        if has_conflict:
            QMessageBox.warning(self, "Накладка в розкладі!", error_msg)
            return # ЗУПИНЯЄМО ЗБЕРЕЖЕННЯ
        # ==========================================
            
        if self.entry is None:
            # Створюємо нове заняття
            self.entry = ScheduleEntry(
                week_number=self.week_number,
                day_of_week=self.day_of_week,
                lesson_number=self.lesson_number,
                group_id=self.group_id,
                subject_id=sub_id,
                teacher_id=teacher_id,
                room_id=room_id
            )
            self.db_manager.add_schedule(self.entry)
        else:
            # Оновлюємо існуюче
            self.entry.subject_id = sub_id
            self.entry.teacher_id = teacher_id
            self.entry.room_id = room_id
            self.db_manager.update_schedule(self.entry)
            
        self.accept()

    def delete_entry(self):
        reply = QMessageBox.question(self, 'Підтвердження', 
                                     "Ви дійсно хочете видалити це заняття з розкладу?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.db_manager.delete_schedule(self.entry.schedule_id)
            self.reject() # Закриваємо вікно (сигнал скасування, але пару видалено)
            self.parent().load_schedule_matrix() # Оновлюємо таблицю