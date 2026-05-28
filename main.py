import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QVBoxLayout, QWidget, QMessageBox
from PyQt5.QtCore import Qt

# Імпортуємо менеджер бази даних та інші необхідні компоненти
from database_manager import DatabaseManager
from tabs.subjects_tab import SubjectsTab
from tabs.schedule_tab import ScheduleTab
from tabs.teachers_tab import TeachersTab
from tabs.substitutions_tab import SubstitutionsTab
from tabs.teacher_schedule_tab import TeacherScheduleTab
from telegram_bot import TelegramBotThread

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Система управління замінами навчальних занять")
        self.resize(1200, 900) 

        # 1. Ініціалізуємо підключення до БД один раз для всієї програми
        self.db_manager = DatabaseManager('schedule_system.db')

        # 2. Запускаємо Telegram-бота в окремому потоці
        try:
            self.bot_thread = TelegramBotThread(db_path="schedule_system.db")
            self.bot_thread.start()
        except Exception as e:
            print(f"Не вдалося запустити бота: {e}")

        # 3. Створюємо інтерфейс
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        
        self.tabs = QTabWidget()
        self.layout.addWidget(self.tabs)

        # 4. Створюємо вкладки
        self.setup_tabs()

        # 5. Підключаємо сигнал автоматичного оновлення при перемиканні вкладок
        self.tabs.currentChanged.connect(self.on_tab_changed)

    def setup_tabs(self):
        """Створення та додавання всіх вкладок у QTabWidget"""
        
        # Основний розклад
        self.schedule_tab = ScheduleTab(self.db_manager)
        self.tabs.addTab(self.schedule_tab, "Основний розклад")

        # Розклад викладачів
        self.teacher_schedule_tab = TeacherScheduleTab(self.db_manager)
        self.tabs.addTab(self.teacher_schedule_tab, "Розклад викладачів")

        # Заміни (саме тут реалізовано логіку сповіщень)
        self.substitutions_tab = SubstitutionsTab(self.db_manager)
        self.tabs.addTab(self.substitutions_tab, "Заміни")

        # Викладачі
        self.teachers_tab = TeachersTab(self.db_manager)
        self.tabs.addTab(self.teachers_tab, "Викладачі")

        # Предмети
        self.subjects_tab = SubjectsTab(self.db_manager)
        self.tabs.addTab(self.subjects_tab, "Предмети")

    def on_tab_changed(self, index):
        """Метод, який викликається щоразу, коли користувач натискає на іншу вкладку"""
        current_tab = self.tabs.widget(index)
        
        # Якщо вкладка має метод load_substitutions (як вкладка Заміни) — викликаємо його
        if hasattr(current_tab, 'load_substitutions'):
            current_tab.load_substitutions()
            print("Дані на вкладці 'Заміни' оновлено")
        
        # Якщо вкладка має метод load_schedule (як вкладки розкладів) — оновлюємо їх також
        elif hasattr(current_tab, 'load_schedule'):
            current_tab.load_schedule()
            print("Дані розкладу оновлено")

    def closeEvent(self, event):
        """Дії при закритті програми"""
        reply = QMessageBox.question(
            self, 'Вихід', "Ви впевнені, що хочете закрити програму?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            # Закриваємо з'єднання з БД (викличеться __del__ у DatabaseManager)
            del self.db_manager
            event.accept()
        else:
            event.ignore()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    
    # Спроба завантажити файл стилів
    try:
        with open("style.qss", "r", encoding="utf-8") as style_file:
            app.setStyleSheet(style_file.read())
    except Exception as e:
        print(f"Файл стилів не знайдено, використовується стандартний вигляд: {e}")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())