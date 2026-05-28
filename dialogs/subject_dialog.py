# Файл: dialogs/subject_dialog.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                             QLineEdit, QPushButton, QMessageBox, QComboBox)
from classes import Subject

class SubjectDialog(QDialog):
    # Додали departments_list у параметри ініціалізації
    def __init__(self, parent=None, subject: Subject = None, departments_list: list = None):
        super().__init__(parent)
        self.subject = subject 
        self.departments_list = departments_list or []
        
        self.setWindowTitle("Додати предмет" if not subject else "Редагувати предмет")
        self.resize(350, 120)
        
        self.layout = QVBoxLayout(self)
        self.form_layout = QFormLayout()
        
        self.name_input = QLineEdit()
        
        # Створюємо випадаючий список для вибору кафедри
        self.dept_combo = QComboBox()
        self.dept_combo.addItem("--- Оберіть кафедру ---", userData=None)
        
        # Заповнюємо список кафедрами з бази
        for dept in self.departments_list:
            self.dept_combo.addItem(dept.name, userData=dept.department_id)
            
        self.form_layout.addRow("Назва предмета (*):", self.name_input)
        self.form_layout.addRow("Кафедра:", self.dept_combo) # Додаємо список у вікно
        self.layout.addLayout(self.form_layout)
        
        # Кнопки
        self.button_layout = QHBoxLayout()
        self.btn_save = QPushButton("Зберегти")
        self.btn_cancel = QPushButton("Скасувати")
        
        self.btn_save.clicked.connect(self.save_data)
        self.btn_cancel.clicked.connect(self.reject)
        
        self.button_layout.addWidget(self.btn_save)
        self.button_layout.addWidget(self.btn_cancel)
        self.layout.addLayout(self.button_layout)
        
        # Якщо редагуємо предмет – заповнюємо дані
        if self.subject:
            self.name_input.setText(self.subject.name)
            
            # Шукаємо кафедру у списку за її ID і робимо активною
            if self.subject.department_id:
                index = self.dept_combo.findData(self.subject.department_id)
                if index >= 0:
                    self.dept_combo.setCurrentIndex(index)

    def save_data(self):
        name = self.name_input.text().strip()
        
        # Отримуємо ID обраної кафедри з випадаючого списку
        dept_id = self.dept_combo.currentData()
        
        if not name:
            QMessageBox.warning(self, "Помилка", "Назва предмета не може бути порожньою!")
            return
            
        if self.subject is None:
            # Створюємо новий предмет з прив'язкою до кафедри
            self.subject = Subject(name=name, department_id=dept_id)
        else:
            # Оновлюємо існуючий предмет
            self.subject.name = name
            self.subject.department_id = dept_id
            
        self.accept()