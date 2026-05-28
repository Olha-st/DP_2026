from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                             QTreeWidget, QTreeWidgetItem, QPushButton, 
                             QLabel, QDialog, QHeaderView, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from dialogs.subject_dialog import SubjectDialog

class SubjectsTab(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.current_subjects = []
        
        self.layout = QVBoxLayout(self)
        
        # Заголовок
        self.title_label = QLabel("Управління предметами (згруповано за кафедрами)")
        self.title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        
        self.layout.addWidget(self.title_label)
        
        # Кнопки
        self.button_layout = QHBoxLayout()
        self.btn_add = QPushButton("+ Додати предмет")
        self.btn_delete = QPushButton("- Видалити предмет")
        self.btn_delete.setObjectName("btnDelete")
        
        self.btn_add.clicked.connect(self.add_subject)
        self.btn_delete.clicked.connect(self.delete_subject)    
        
        self.button_layout.addWidget(self.btn_add)
        self.button_layout.addWidget(self.btn_delete)
        self.button_layout.addStretch()
        self.layout.addLayout(self.button_layout)
        
        # ДЕРЕВО замість таблиці
        self.tree = QTreeWidget()
        self.tree.setColumnCount(1)
        self.tree.setHeaderLabels(["Назва (Кафедра / Предмет)"])
        
        # Налаштовуємо ширину колонок
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        
        # Підключаємо подвійний клік для редагування
        self.tree.itemDoubleClicked.connect(self.edit_subject)
        self.layout.addWidget(self.tree)
        
        self.load_data()

    def load_data(self):
        """Отримує дані та будує дерево: Кафедри -> Предмети"""
        self.tree.clear() # Очищаємо дерево перед оновленням
        
        self.current_subjects = self.db_manager.get_all_subjects()
        departments = self.db_manager.get_all_departments()
        
        # Сортуємо кафедри за назвою (за алфавітом)
        departments.sort(key=lambda d: d.name.lower())
        
        # 1. Створюємо словник для зберігання "батьківських" вузлів (Кафедр)
        dept_nodes = {}
        
        # Створюємо вузли для кожної кафедри
        for dept in departments:
            # Створюємо рядок дерева (QTreeWidgetItem)
            node = QTreeWidgetItem([dept.name])
            
            # Робимо шрифт кафедри жирним для краси
            font = QFont()
            font.setBold(True)
            node.setFont(0, font)
            
            # Забороняємо виділяти саму кафедру (щоб не намагалися її "редагувати" кліком)
            node.setFlags(Qt.ItemIsEnabled) 
            
            self.tree.addTopLevelItem(node)
            node.setExpanded(True) # Одразу розгортаємо папку
            
            # Зберігаємо вузол за ID кафедри
            dept_nodes[dept.department_id] = node
            
        # Створюємо окрему папку для предметів без кафедри (якщо такі будуть)
        no_dept_node = QTreeWidgetItem(["--- Без кафедри ---"])
        font = QFont()
        font.setItalic(True)
        no_dept_node.setFont(0, font)
        no_dept_node.setFlags(Qt.ItemIsEnabled)
        self.tree.addTopLevelItem(no_dept_node)
        no_dept_node.setExpanded(True)

        # 2. Додаємо предмети у відповідні кафедри
        for subject in self.current_subjects:
            # Знаходимо потрібну папку-кафедру. Якщо department_id немає, кладемо в "Без кафедри"
            parent_node = dept_nodes.get(subject.department_id, no_dept_node)
            
            # Створюємо рядок для предмета
            child_node = QTreeWidgetItem([subject.name])
            
            # МАГІЯ: приховуємо в цей рядок сам об'єкт `subject`, щоб дістати його при редагуванні
            child_node.setData(0, Qt.UserRole, subject) 
            
            parent_node.addChild(child_node)

    def add_subject(self):
        departments = self.db_manager.get_all_departments()
        dialog = SubjectDialog(self, departments_list=departments)
        
        if dialog.exec_() == QDialog.Accepted:
            self.db_manager.add_subject(dialog.subject)
            self.load_data() # Після додавання дерево перемалюється, предмет стрибне у свою кафедру

    def edit_subject(self, item, column):
        """Викликається при подвійному кліку по предмету"""
        # Дістаємо наш захований об'єкт `subject`
        selected_subject = item.data(0, Qt.UserRole)
        
        # Якщо клікнули по самій кафедрі (а там об'єкта немає), просто ігноруємо
        if not selected_subject:
            return 
            
        departments = self.db_manager.get_all_departments()
        dialog = SubjectDialog(self, subject=selected_subject, departments_list=departments)
        
        if dialog.exec_() == QDialog.Accepted:
            # ВИПРАВЛЕНО: додано дужки та передано об'єкт діалогу, а також оновлено таблицю
            self.db_manager.update_subject(dialog.subject)
            self.load_data()

    def delete_subject(self):
        """Викликається при натисканні на кнопку видалення"""
        # Отримуємо виділений елемент у дереві
        selected_items = self.tree.selectedItems()

        # Якщо нічого не виділено
        if not selected_items:
            QMessageBox.warning(self, "Помилка", "Будь ласка, оберіть предмет для видалення.")
            return

        item = selected_items[0]
        # Дістаємо захований об'єкт предмета
        selected_subject = item.data(0, Qt.UserRole)

        # Якщо клікнули по самій кафедрі (батьківському вузлу)
        if not selected_subject:
            QMessageBox.warning(self, "Помилка", "Не можна видалити кафедру. Оберіть конкретний предмет!")
            return

        # Вікно підтвердження (захист від випадкового видалення)
        reply = QMessageBox.question(self, 'Підтвердження', 
                                    f"Ви дійсно хочете видалити предмет\n'{selected_subject.name}'?",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)

        if reply == QMessageBox.Yes:
            self.db_manager.delete_subject(selected_subject.subject_id)
            self.load_data() # Оновлюємо дерево