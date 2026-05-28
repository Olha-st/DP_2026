from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QComboBox, 
                             QPushButton, QMessageBox, QLabel, QLineEdit, QGroupBox)
import requests

def notify_teacher_telegram(chat_id, date, group_name, lesson_num, old_subject, new_subject, room):
    # ОБОВ'ЯЗКОВО вставте сюди той самий токен від BotFather
    bot_token = "6729334645:AAF6GOIK0M_AsBAdkMGDRdVw-gND9TkE5gk"
    
    # Формуємо красиве повідомлення
    message = (
        f"🔔 <b>Нова заміна!</b>\n\n"
        f"📅 Дата: <b>{date}</b>\n"
        f"👥 Група: {group_name}\n"
        f"⏰ Пара: {lesson_num}\n"
        f"📚 Предмет: <s>{old_subject}</s> ➔ <b>{new_subject}</b>\n"
        f"🚪 Аудиторія: {room}"
    )
    
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    data = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }
    
    try:
        # Відправляємо повідомлення
        requests.post(url, data=data, timeout=5)
    except Exception as e:
        print(f"Помилка відправки повідомлення в Telegram: {e}")

class ReplacementDialog(QDialog):
    def __init__(self, parent, db_manager, selected_date):
        super().__init__(parent)
        self.db_manager = db_manager
        self.selected_date = selected_date
        self.current_schedule_id = None
        self.absent_teacher_id = None
        
        self.setWindowTitle(f"Призначити заміну на {selected_date}")
        self.resize(450, 430) # Трохи збільшили висоту під нове поле
        self.layout = QVBoxLayout(self)
        
        # --- БЛОК 1: ПОШУК ПАРИ (Кого міняємо) ---
        search_group = QGroupBox("Крок 1: Оберіть пару, яку треба замінити")
        search_layout = QFormLayout()
        
        self.group_combo = QComboBox()
        for g in self.db_manager.get_all_groups():
            self.group_combo.addItem(g['name'], userData=g['group_id'])
            
        self.week_combo = QComboBox()
        self.week_combo.addItems(["1", "2", "3", "4"])
        
        self.day_combo = QComboBox()
        days = ["Понеділок", "Вівторок", "Середа", "Четвер", "П'ятниця"]
        for i, day in enumerate(days, 1):
            self.day_combo.addItem(day, userData=i)
            
        self.lesson_combo = QComboBox()
        for i in range(1, 8):
            self.lesson_combo.addItem(f"{i} пара", userData=i)
            
        search_layout.addRow("Група:", self.group_combo)
        search_layout.addRow("Тиждень за розкладом:", self.week_combo)
        search_layout.addRow("День тижня:", self.day_combo)
        search_layout.addRow("Номер пари:", self.lesson_combo)
        
        # Підключаємо оновлення: коли змінюємо групу/день, програма шукає пару
        self.group_combo.currentIndexChanged.connect(self.find_lesson)
        self.week_combo.currentIndexChanged.connect(self.find_lesson)
        self.day_combo.currentIndexChanged.connect(self.find_lesson)
        self.lesson_combo.currentIndexChanged.connect(self.find_lesson)
        
        # Текст, який покаже знайдену пару
        self.lesson_info_label = QLabel("Оберіть групу, день та пару...")
        self.lesson_info_label.setStyleSheet("color: blue; font-weight: bold; padding: 10px 0;")
        search_layout.addRow(self.lesson_info_label)
        
        search_group.setLayout(search_layout)
        self.layout.addWidget(search_group)
        
        # --- БЛОК 2: ПРИЗНАЧЕННЯ ЗАМІНИ (На кого міняємо і що) ---
        assign_group = QGroupBox("Крок 2: Хто буде проводити і що")
        self.assign_layout = QFormLayout()
        
        # НОВЕ: Список предметів
        self.subject_combo = QComboBox()
        for s in self.db_manager.get_all_subjects():
            try:
                self.subject_combo.addItem(s.name, userData=s.subject_id)
            except AttributeError:
                self.subject_combo.addItem(s['name'], userData=s['subject_id'])
        
        # Список викладачів (спочатку порожній)
        self.substitute_combo = QComboBox()
            
        self.room_combo = QComboBox()
        for r in self.db_manager.get_all_rooms():
            self.room_combo.addItem(r['name'], userData=r['room_id'])
            
        self.reason_input = QLineEdit()
        self.reason_input.setPlaceholderText("Наприклад: Хвороба, відрядження...")
        
        # Додаємо елементи у форму (з новим предметом)
        self.assign_layout.addRow("Предмет (*):", self.subject_combo)
        self.assign_layout.addRow("Хто замінює (*):", self.substitute_combo)
        self.assign_layout.addRow("Аудиторія (*):", self.room_combo)
        self.assign_layout.addRow("Причина:", self.reason_input)
        
        assign_group.setLayout(self.assign_layout)
        self.layout.addWidget(assign_group)
        
        # --- Кнопки збереження ---
        self.btn_save = QPushButton("Зберегти заміну")
        self.btn_save.setStyleSheet("background-color: #d4edda; height: 30px;")
        self.btn_save.clicked.connect(self.save_replacement)
        self.layout.addWidget(self.btn_save)
        
        # Запускаємо перший пошук при відкритті
        self.find_lesson()

    def find_lesson(self):
        """Шукає пару в розкладі за обраними параметрами і підбирає вільних викладачів"""
        group_id = self.group_combo.currentData()
        week = int(self.week_combo.currentText())
        day = self.day_combo.currentData()
        lesson = self.lesson_combo.currentData()
        
        schedule_data = self.db_manager.get_specific_schedule(group_id, week, day, lesson)
        
        if schedule_data:
            self.current_schedule_id = schedule_data['schedule_id']
            self.absent_teacher_id = schedule_data['teacher_id']

            self.old_subject_name = schedule_data['subject_name']
            
            # Ставимо аудиторію за замовчуванням ту, яка була в розкладі
            idx = self.room_combo.findData(schedule_data['room_id'])
            if idx >= 0: self.room_combo.setCurrentIndex(idx)

            idx_sub = self.subject_combo.findText(schedule_data['subject_name'])
            if idx_sub >= 0: self.subject_combo.setCurrentIndex(idx_sub)
                
            self.lesson_info_label.setText(
                f"Предмет: {schedule_data['subject_name']}\n"
                f"Відсутній викладач: {schedule_data['teacher_name']}"
            )
            self.lesson_info_label.setStyleSheet("color: green; font-weight: bold;")
            self.btn_save.setEnabled(True)
            
            # ==========================================
            # ФІЛЬТРУЄМО ВІЛЬНИХ ВИКЛАДАЧІВ
            # ==========================================
            self.substitute_combo.clear() # Очищаємо попередній список
            available_teachers = self.db_manager.get_available_teachers(week, day, lesson)
            
            if not available_teachers:
                self.substitute_combo.addItem("Немає вільних викладачів!", userData=None)
            else:
                for t in available_teachers:
                    # Додаємо тільки вільних (звертаємось через словник)
                    self.substitute_combo.addItem(t['full_name'], userData=t['teacher_id'])
            # ==========================================
            
        else:
            self.current_schedule_id = None
            self.absent_teacher_id = None
            self.lesson_info_label.setText("У цієї групи немає пари в цей час ❌")
            self.lesson_info_label.setStyleSheet("color: red; font-weight: bold;")
            self.btn_save.setEnabled(False) # Вимикаємо кнопку збереження
            
            self.substitute_combo.clear() # Очищаємо список, бо замінювати нічого

    # def save_replacement(self):
    #     new_subject_id = self.subject_combo.currentData() # Отримуємо новий предмет
    #     substitute_id = self.substitute_combo.currentData()
    #     room_id = self.room_combo.currentData()
    #     reason = self.reason_input.text()
        
    #     if not self.current_schedule_id:
    #         return
            
    #     if substitute_id == self.absent_teacher_id:
    #         QMessageBox.warning(self, "Помилка", "Викладач не може замінити сам себе!")
    #         return
            
    #     # Зберігаємо (додали new_subject_id в кінець)
    #     self.db_manager.add_replacement(
    #         self.current_schedule_id, 
    #         self.selected_date, 
    #         self.absent_teacher_id, 
    #         substitute_id, 
    #         room_id, 
    #         reason,
    #         new_subject_id
    #     )
    #     self.accept()

    def save_replacement(self):
        new_subject_id = self.subject_combo.currentData() 
        substitute_id = self.substitute_combo.currentData()
        room_id = self.room_combo.currentData()
        reason = self.reason_input.text()
        
        if not self.current_schedule_id:
            return
            
        if substitute_id == self.absent_teacher_id:
            QMessageBox.warning(self, "Помилка", "Викладач не може замінити сам себе!")
            return
            
        # 1. Зберігаємо заміну в базу
        self.db_manager.add_replacement(
            self.current_schedule_id, 
            self.selected_date, 
            self.absent_teacher_id, 
            substitute_id, 
            room_id, 
            reason,
            new_subject_id
        )
        
        # --- 2. ВІДПРАВКА В ТЕЛЕГРАМ ---
        try:
            
            # Дістаємо chat_id викладача, ЯКОГО ПОСТАВИЛИ НА ЗАМІНУ
            chat_id = self.db_manager.get_teacher_chat_id(substitute_id)
            
            if chat_id: # Якщо викладач підключив бота
                # Збираємо всі потрібні тексти:
                group_text = self.group_combo.currentText()
                lesson_text = self.lesson_combo.currentText()
                new_subject_name = self.subject_combo.currentText()
                room_name = self.room_combo.currentText()
                
                # Відправляємо повідомлення!
                notify_teacher_telegram(
                    chat_id=chat_id,
                    date=self.selected_date,
                    group_name=group_text,           # <--- Беремо з комбобокса
                    lesson_num=lesson_text,          # <--- Беремо з комбобокса (напр. "1 пара")
                    old_subject=self.old_subject_name, # <--- Беремо збережений старий предмет
                    new_subject=new_subject_name,
                    room=room_name
                )
        except Exception as e:
            print(f"Помилка відправки в Телеграм: {e}")
        # -------------------------------
        
        self.accept()