from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                             QLineEdit, QPushButton, QMessageBox, QComboBox)
from classes import Teacher, Department

class TeacherDialog(QDialog):
    # Додаємо departments_list у параметри, щоб вкладка передала нам список кафедр
    def __init__(self, parent=None, teacher: Teacher = None, departments_list: list = None):
        super().__init__(parent)
        self.teacher = teacher 
        self.departments_list = departments_list or []
        
        self.setWindowTitle("Додати викладача" if not teacher else "Редагувати викладача")
        self.resize(350, 120) # Трохи зменшили висоту, бо забрали поле
        
        self.layout = QVBoxLayout(self)
        self.form_layout = QFormLayout()
        
        self.name_input = QLineEdit()
        
        # Створюємо випадаючий список
        self.dept_combo = QComboBox()
        self.dept_combo.addItem("--- Оберіть кафедру ---", userData=None) # Пустий пункт
        
        # Заповнюємо список кафедрами з бази
        for dept in self.departments_list:
            # Видимий текст - dept.name, Приховані дані - dept.department_id
            self.dept_combo.addItem(dept.name, userData=dept.department_id)
        
        self.form_layout.addRow("ПІБ викладача (*):", self.name_input)
        self.form_layout.addRow("Кафедра:", self.dept_combo)
        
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
        
        # Якщо редагуємо, заповнюємо дані
        if self.teacher:
            self.name_input.setText(self.teacher.full_name)
            
            # Шукаємо потрібну кафедру у списку і робимо її активною
            if self.teacher.department_id:
                # findData шукає пункт за прихованими даними (userData)
                index = self.dept_combo.findData(self.teacher.department_id)
                if index >= 0:
                    self.dept_combo.setCurrentIndex(index)

    def save_data(self):
        name = self.name_input.text().strip()
        
        # Отримуємо ID обраної кафедри (приховані дані)
        dept_id = self.dept_combo.currentData() 
        
        if not name:
            QMessageBox.warning(self, "Помилка", "Поле 'ПІБ викладача' є обов'язковим!")
            return
            
        if self.teacher is None:
            # Передаємо secret_code=None (або "", залежно від вашого класу Teacher)
            # Реальний код згенерується пізніше у методі add_teacher вашої вкладки
            self.teacher = Teacher(full_name=name, department_id=dept_id, secret_code=None)
        else:
            self.teacher.full_name = name
            self.teacher.department_id = dept_id
            # Зверніть увагу: ми НЕ перезаписуємо self.teacher.secret_code
            # Таким чином, при редагуванні код викладача зберігається.
            
        self.accept()