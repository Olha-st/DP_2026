import telebot
import sqlite3
from PyQt5.QtCore import QThread

# ВСТАВТЕ СВІЙ ТОКЕН ВІД BOTFATHER СЮДИ
BOT_TOKEN = "6729334645:AAF6GOIK0M_AsBAdkMGDRdVw-gND9TkE5gk"

class TelegramBotThread(QThread):
    def __init__(self, db_path="schedule_system.db"):
        super().__init__()
        self.db_path = db_path
        self.bot = telebot.TeleBot(BOT_TOKEN)

        # Реакція на команду /start
        @self.bot.message_handler(commands=['start'])
        def send_welcome(message):
            text = "👋 Привіт! Я бот коледжу.\nНадішліть мені ваш **секретний код**, щоб я міг надсилати вам розклад замін."
            self.bot.reply_to(message, text, parse_mode="Markdown")

        # Реакція на будь-який текст (перевірка коду)
        @self.bot.message_handler(func=lambda message: True)
        def check_code(message):
            code = message.text.strip()
            
            # Підключаємось до бази даних
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Шукаємо викладача з таким кодом
            cursor.execute("SELECT teacher_id, full_name FROM Teachers WHERE secret_code = ?", (code,))
            teacher = cursor.fetchone()

            if teacher:
                teacher_id, name = teacher
                # Записуємо ID чату цього викладача в базу
                cursor.execute("UPDATE Teachers SET telegram_chat_id = ? WHERE teacher_id = ?", (message.chat.id, teacher_id))
                conn.commit()
                self.bot.reply_to(message, f"✅ Успіх! Вітаю, {name}.\nВаш акаунт прив'язано. Тепер сюди будуть приходити сповіщення про заміни.")
            else:
                self.bot.reply_to(message, "❌ Невірний код. Перевірте правильність або зверніться до диспетчера.")
            
            conn.close()

    def run(self):
        """Ця функція запускається у фоновому потоці і постійно слухає Телеграм"""
        print("Телеграм бот успішно запущений у фоні!")
        self.bot.infinity_polling(timeout=10, long_polling_timeout=5)