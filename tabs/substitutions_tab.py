from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                             QTableWidget, QTableWidgetItem, QPushButton, 
                             QLabel, QDateEdit, QHeaderView, QMessageBox, 
                             QComboBox, QFileDialog, QLineEdit, QDialog)
from PyQt5.QtCore import QDate, Qt
from PyQt5.QtGui import QColor, QPixmap
from dialogs.replacement_dialog import ReplacementDialog
import requests
import io # Для роботи з пам'яттю
try:
    import qrcode # Імпортуємо бібліотеку для QR
except ImportError:
    qrcode = None

class SubstitutionsTab(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        
        self.layout = QVBoxLayout(self)
        
        # 1. Верхня панель: Фільтри та кнопки
        self.top_panel = QHBoxLayout()
        
        self.top_panel.addWidget(QLabel("📅 Починаючи з дати:"))
        
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.dateChanged.connect(self.load_substitutions)
        self.top_panel.addWidget(self.date_edit)
        
        self.top_panel.addWidget(QLabel("Період:"))
        self.period_combo = QComboBox()
        self.period_combo.addItems(["Тільки обраний день", "Наступні 7 днів", "Всі майбутні заміни"])
        self.period_combo.currentIndexChanged.connect(self.load_substitutions)
        self.top_panel.addWidget(self.period_combo)
        
        self.btn_add = QPushButton("+ Призначити заміну")
        self.btn_add.setObjectName("btnAdd") # Зв'язок з CSS
        self.btn_add.clicked.connect(self.open_add_dialog) 
        self.top_panel.addWidget(self.btn_add)

        self.btn_delete = QPushButton("- Скасувати заміну")
        self.btn_delete.setObjectName("btnDelete") # Зв'язок з CSS
        self.btn_delete.clicked.connect(self.delete_selected_replacement)
        self.top_panel.addWidget(self.btn_delete)

        self.btn_export = QPushButton("📥 Експорт в Excel")
        self.btn_export.setObjectName("btnExport") # Зв'язок з CSS
        self.btn_export.clicked.connect(self.export_to_excel)
        self.top_panel.addWidget(self.btn_export)

        # --- НОВА КНОПКА: QR-КОД ---
        self.btn_qr = QPushButton("📱 QR-код бота")
        self.btn_qr.setObjectName("btnQR") # Можна додати стиль у CSS
        self.btn_qr.clicked.connect(self.show_qr_code)
        self.top_panel.addWidget(self.btn_qr)
        # ---------------------------
        
        self.top_panel.addStretch()
        self.layout.addLayout(self.top_panel)
        
        self.search_panel = QHBoxLayout()
        self.search_panel.addWidget(QLabel("🔍 Швидкий пошук:"))
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Почніть вводити групу, прізвище викладача, предмет або аудиторію...")
        # ОНОВЛЕНО: Прибрали setStyleSheet, бо тепер це є в style.qss
        self.search_edit.textChanged.connect(self.filter_table)
        self.search_panel.addWidget(self.search_edit)

        
        self.layout.addLayout(self.search_panel)
        # ==========================================

        



        

        # 2. Таблиця замін
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Дата", "Пара", "Група", "Предмет", "Відсутній викладач", "Хто замінює", "Аудиторія"
        ])
        
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.layout.addWidget(self.table)
        
        self.load_substitutions()

    def load_substitutions(self):
        selected_date = self.date_edit.date()
        mode = self.period_combo.currentIndex()
        
        start_date_str = selected_date.toString("yyyy-MM-dd")
        
        if mode == 0:
            end_date_str = start_date_str
        elif mode == 1:
            end_date_str = selected_date.addDays(7).toString("yyyy-MM-dd")
        else:
            end_date_str = "2099-12-31" 
        
        replacements = self.db_manager.get_replacements_by_period(start_date_str, end_date_str)
        
        self.table.setRowCount(len(replacements))
        
        current_date = QDate.currentDate()
        past_color = QColor("#f0f0f0")
        
        for row_idx, rep in enumerate(replacements):
            
            date_text = rep.get('replacement_date', '') 
            date_item = QTableWidgetItem(date_text)
            date_item.setData(Qt.UserRole, rep['replacement_id'])
            
            lesson_item = QTableWidgetItem(f"{rep['lesson_number']} пара")
            group_item = QTableWidgetItem(rep['group_name'])
            
            orig_subject = rep.get('subject_name', '')
            new_subject = rep.get('new_subject_name')
            
            if new_subject and new_subject != orig_subject:
                subject_text = f"{orig_subject} ➔ {new_subject}"
            else:
                subject_text = orig_subject
                
            subject_item = QTableWidgetItem(subject_text)
            
            absent_item = QTableWidgetItem(rep['absent_teacher'])
            absent_item.setForeground(Qt.red)
            
            substitute_item = QTableWidgetItem(rep['substitute_teacher'])
            substitute_item.setForeground(Qt.darkGreen)
            
            room_item = QTableWidgetItem(rep['room_name'])
            
            rep_date = QDate.fromString(date_text, "yyyy-MM-dd")
            is_past = rep_date < current_date
            
            for item in (date_item, lesson_item, group_item, subject_item, absent_item, substitute_item, room_item):
                item.setTextAlignment(Qt.AlignCenter)
                if is_past:
                    item.setBackground(past_color)
            
            self.table.setItem(row_idx, 0, date_item)
            self.table.setItem(row_idx, 1, lesson_item)
            self.table.setItem(row_idx, 2, group_item)
            self.table.setItem(row_idx, 3, subject_item)
            self.table.setItem(row_idx, 4, absent_item)
            self.table.setItem(row_idx, 5, substitute_item)
            self.table.setItem(row_idx, 6, room_item)
            
        self.table.resizeRowsToContents()
        
        # НОВЕ: Застосовуємо поточний текст пошуку, якщо таблиця оновилася
        self.filter_table(self.search_edit.text())

    # ==========================================
    # НОВЕ: Функція миттєвої фільтрації
    # ==========================================
    def filter_table(self, text):
        """Ховає рядки таблиці, які не відповідають пошуковому запиту"""
        search_text = text.lower() # Переводимо пошук у нижній регістр
        
        for row in range(self.table.rowCount()):
            row_matches = False # Поки вважаємо, що рядок не підходить
            
            # Перевіряємо кожну клітинку в поточному рядку
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                if item and search_text in item.text().lower():
                    row_matches = True
                    break # Далі цей рядок перевіряти не треба
                    
            # Якщо збігу немає - ховаємо рядок. Якщо є - показуємо.
            self.table.setRowHidden(row, not row_matches)

    def open_add_dialog(self):
        selected_date = self.date_edit.date().toString("yyyy-MM-dd")
        dialog = ReplacementDialog(self, self.db_manager, selected_date)

        from PyQt5.QtWidgets import QDialog
        if dialog.exec_() == QDialog.Accepted:
            self.load_substitutions()

    # def delete_selected_replacement(self):
    #     selected_row = self.table.currentRow()
        
    #     if selected_row < 0:
    #         QMessageBox.warning(self, "Увага", "Спочатку оберіть заміну з таблиці (клікніть на рядок).")
    #         return
            
    #     # Отримуємо ID заміни з прихованих даних
    #     replacement_id = self.table.item(selected_row, 0).data(Qt.UserRole)
        
    #     # Дані для сповіщення
    #     date_rep = self.table.item(selected_row, 0).text()
    #     lesson = self.table.item(selected_row, 1).text()
    #     group = self.table.item(selected_row, 2).text()
    #     subject = self.table.item(selected_row, 3).text()
        
    #     reply = QMessageBox.question(
    #         self, 
    #         "Підтвердження", 
    #         f"Ви дійсно хочете скасувати цю заміну?\n\n📅 {date_rep} | {group} | {lesson}\n📚 {subject}",
    #         QMessageBox.Yes | QMessageBox.No, 
    #         QMessageBox.No
    #     )
        
    #     if reply == QMessageBox.Yes:
    #         try:
    #             # --- ЛОГІКА ТЕЛЕГРАМ ---
    #             # Отримуємо chat_id викладача-замінника, поки запис ще є в базі
    #             sub_info = self.db_manager.get_substitute_info_by_replacement(replacement_id)
                
    #             # Видаляємо заміну з бази даних
    #             self.db_manager.delete_replacement(replacement_id)
                
    #             # Відправляємо сповіщення, якщо у викладача є chat_id
    #             if sub_info and sub_info.get('chat_id'):
    #                 notify_cancellation_telegram(
    #                     chat_id=sub_info['chat_id'],
    #                     date=date_rep,
    #                     group_name=group,
    #                     lesson_num=lesson,
    #                     subject=subject
    #                 )
    #             # -----------------------

    #             self.load_substitutions()
    #             QMessageBox.information(self, "Успіх", "Заміну успішно скасовано.")
                
    #         except Exception as e:
    #             QMessageBox.critical(self, "Помилка", f"Не вдалося скасувати заміну: {e}")

    def delete_selected_replacement(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Увага", "Спочатку оберіть заміну.")
            return
            
        replacement_id = self.table.item(selected_row, 0).data(Qt.UserRole)
        
        # Беремо дані з колонок таблиці для тексту сповіщення
        date_rep = self.table.item(selected_row, 0).text()
        lesson = self.table.item(selected_row, 1).text()
        group = self.table.item(selected_row, 2).text()
        subject = self.table.item(selected_row, 3).text()
        
        reply = QMessageBox.question(self, "Підтвердження", "Скасувати заміну?", QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                # 1. Отримуємо chat_id ПЕРЕД видаленням
                sub_info = self.db_manager.get_substitute_info_by_replacement(replacement_id)
                
                # 2. Видаляємо запис
                self.db_manager.delete_replacement(replacement_id)
                
                # 3. Якщо chat_id є — шлемо сповіщення
                if sub_info and sub_info.get('chat_id'):
                    from .substitutions_tab import notify_cancellation_telegram # якщо функція там
                    notify_cancellation_telegram(
                        chat_id=sub_info['chat_id'],
                        date=date_rep,
                        group_name=group,
                        lesson_num=lesson,
                        subject=subject
                    )
                
                self.load_substitutions()
                QMessageBox.information(self, "Успіх", "Заміну скасовано!")
            except Exception as e:
                QMessageBox.critical(self, "Помилка", f"Сталася помилка: {e}")

    def export_to_excel(self):
        if self.table.rowCount() == 0:
            QMessageBox.warning(self, "Увага", "Немає даних для експорту!")
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Зберегти звіт у Excel", "Заміни.xlsx", "Excel Files (*.xlsx)"
        )
        
        if not file_path:
            return 
            
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, PatternFill
            
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Заміни"
            
            headers = []
            for col in range(self.table.columnCount()):
                headers.append(self.table.horizontalHeaderItem(col).text())
            ws.append(headers)
            
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
            for cell in ws[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # ВАЖЛИВА ЗМІНА: Експортуємо ТІЛЬКИ видимі (відфільтровані) рядки
            for row in range(self.table.rowCount()):
                if not self.table.isRowHidden(row):
                    row_data = []
                    for col in range(self.table.columnCount()):
                        item = self.table.item(row, col)
                        row_data.append(item.text() if item else "")
                    ws.append(row_data)
                
            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    
            for col in ws.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(cell.value)
                    except:
                        pass
                adjusted_width = (max_length + 2)
                ws.column_dimensions[column].width = adjusted_width

            wb.save(file_path)
            QMessageBox.information(self, "Успіх", f"Дані успішно експортовано у файл:\n{file_path}")
            
        except ImportError:
            QMessageBox.critical(self, "Помилка", "Бібліотека 'openpyxl' не встановлена!\nВиконайте в терміналі команду: pip install openpyxl")
        except Exception as e:
            QMessageBox.critical(self, "Помилка", f"Не вдалося зберегти файл.\nПомилка: {str(e)}")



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
            requests.post(url, data=data)
        except Exception as e:
            print(f"Помилка відправки повідомлення в Telegram: {e}")


    

    # ==========================================
    # НОВИЙ МЕТОД: ВІДОБРАЖЕННЯ QR-КОДУ
    # ==========================================
    def show_qr_code(self):
        if not qrcode:
            QMessageBox.critical(self, "Помилка", "Бібліотека 'qrcode' не встановлена!\nВиконайте: pip install qrcode[pil]")
            return

        # 1. ТУТ ВПИШІТЬ USERNAME ВАШОГО БОТА (без @)
        # bot_username = "MyCollegeBot" # <--- ЗАМІНІТЬ НА СВІЙ!
        bot_username = "friday15_12_bot"
        bot_link = f"https://t.me/{bot_username}"
        
        try:
            # 2. Генеруємо QR-код
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(bot_link)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            
            # 3. Конвертуємо в формат, який розуміє PyQt5
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            qr_pixmap = QPixmap()
            qr_pixmap.loadFromData(buffer.getvalue())
            
            # 4. Створюємо віконце для показу
            dialog = QDialog(self)
            dialog.setWindowTitle("Підключення до Телеграм-бота")
            dialog.setFixedSize(400, 450)
            
            d_layout = QVBoxLayout(dialog)
            
            info_label = QLabel(f"<b>Відскануйте код</b>, щоб почати роботу з ботом:<br>@{bot_username}")
            info_label.setAlignment(Qt.AlignCenter)
            info_label.setStyleSheet("font-size: 14px;")
            d_layout.addWidget(info_label)
            
            qr_label = QLabel()
            qr_label.setPixmap(qr_pixmap.scaled(300, 300, Qt.KeepAspectRatio))
            qr_label.setAlignment(Qt.AlignCenter)
            d_layout.addWidget(qr_label)
            
            close_btn = QPushButton("Закрити")
            close_btn.clicked.connect(dialog.accept)
            d_layout.addWidget(close_btn)
            
            dialog.exec_()
            
        except Exception as e:
            QMessageBox.critical(self, "Помилка", f"Не вдалося згенерувати QR-код: {e}")

def notify_cancellation_telegram(chat_id, date, group_name, lesson_num, subject):
        # Той самий токен, що і раніше
        bot_token = "6729334645:AAF6GOIK0M_AsBAdkMGDRdVw-gND9TkE5gk"
        
        message = (
            f"❌ <b>ЗАМІНУ СКАСОВАНО</b>\n\n"
            f"📅 Дата: <b>{date}</b>\n"
            f"👥 Група: {group_name}\n"
            f"⏰ Пара: {lesson_num}\n"
            f"📚 Предмет: {subject}\n\n"
            f"<i>Ви вільні в цей час. Гарного дня!</i>"
        )
        
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        data = {"chat_id": chat_id, "text": message, "parse_mode": "HTML"}
        
        try:
            requests.post(url, data=data, timeout=5)
        except Exception as e:
            print(f"Помилка відправки скасування: {e}")