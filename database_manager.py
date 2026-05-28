import sqlite3
from typing import List

# Імпортуємо наші класи сутностей
from classes import Teacher, Subject, Group, Room, ScheduleItem, Replacement, Department, ScheduleEntry

class DatabaseManager:
    def __init__(self, db_path: str = 'schedule_system.db'):
        """Ініціалізація підключення до бази даних"""
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        # Дозволяємо звертатися до колонок за їхніми іменами
        self.conn.row_factory = sqlite3.Row 
        self.cursor = self.conn.cursor()
        self.cursor.execute("PRAGMA foreign_keys = ON;")

    def __del__(self):
        """Закриття підключення при завершенні роботи програми"""
        if self.conn:
            self.conn.close()

    # ==========================================
    # БАЗОВІ ДОВІДНИКИ (GET)
    # ==========================================
    # Викладачі
    # Додайте цей метод у DatabaseManager:
    def get_all_departments(self) -> list:
        self.cursor.execute("SELECT * FROM Departments")
        rows = self.cursor.fetchall()
        return [Department(row['name'], row['department_id']) for row in rows]

    # Оновіть метод get_all_teachers (тепер використовуємо JOIN):
    def get_all_teachers(self) -> list:
        query = """
            SELECT t.teacher_id, t.full_name, t.secret_code, t.telegram_chat_id, 
                   t.department_id, d.name AS department_name
            FROM Teachers t
            LEFT JOIN Departments d ON t.department_id = d.department_id
            ORDER BY t.full_name
        """
        self.cursor.execute(query)
        rows = self.cursor.fetchall()
        teachers = []
        for row in rows:
            teachers.append(Teacher(
                teacher_id=row['teacher_id'],
                full_name=row['full_name'],
                department_id=row['department_id'],
                department_name=row['department_name'],
                secret_code=row['secret_code'],
                telegram_chat_id=row['telegram_chat_id']
            ))
        return teachers

    # Оновіть методи додавання та редагування (тепер зберігаємо department_id):
    def add_teacher(self, teacher: Teacher):
        query = "INSERT INTO Teachers (full_name, department_id, secret_code) VALUES (?, ?, ?)"
        self.cursor.execute(query, (teacher.full_name, teacher.department_id, teacher.secret_code))
        self.conn.commit()

    def update_teacher(self, teacher: Teacher):
        query = """
            UPDATE Teachers 
            SET full_name = ?, department_id = ?, secret_code = ?
            WHERE teacher_id = ?
        """
        self.cursor.execute(query, (teacher.full_name, teacher.department_id, teacher.secret_code, teacher.teacher_id))
        self.conn.commit()

    def get_all_rooms(self) -> List[Room]:
        self.cursor.execute("SELECT * FROM Rooms")
        rows = self.cursor.fetchall()
        return [Room(row['name'], row['capacity'], row['room_id']) for row in rows]
    
    def delete_teacher(self, teacher_id: int):
        """Видаляє викладача з бази даних"""
        query = "DELETE FROM Teachers WHERE teacher_id = ?"
        self.cursor.execute(query, (teacher_id,))
        self.conn.commit()

    def get_teacher_chat_id(self, teacher_id):
        """Повертає telegram_chat_id викладача або None, якщо він ще не підключився"""
        query = "SELECT telegram_chat_id FROM Teachers WHERE teacher_id = ?"
        self.cursor.execute(query, (teacher_id,))
        result = self.cursor.fetchone()
        
        if result and result[0]:
            return result[0]
        return None


    # ==========================================
    # РОЗКЛАД ТА ЗАМІНИ
    # ==========================================
    def get_schedule_for_day(self, day_of_week: int) -> List[dict]:
        """
        Повертає розклад на певний день (1-5).
        Тут ми використовуємо JOIN, щоб повернути відразу імена, а не просто ID.
        Це дуже знадобиться для виводу в таблицю PyQt5!
        """
        query = """
            SELECT 
                s.schedule_id, s.lesson_number, 
                g.name AS group_name, sub.name AS subject_name, 
                t.full_name AS teacher_name, r.name AS room_name
            FROM Schedule s
            JOIN Groups g ON s.group_id = g.group_id
            JOIN Subjects sub ON s.subject_id = sub.subject_id
            JOIN Teachers t ON s.teacher_id = t.teacher_id
            JOIN Rooms r ON s.room_id = r.room_id
            WHERE s.day_of_week = ?
            ORDER BY s.lesson_number, g.name
        """
        self.cursor.execute(query, (day_of_week,))
        return [dict(row) for row in self.cursor.fetchall()]

    def add_replacement(self, schedule_id, date_str, absent_teacher_id, substitute_teacher_id, new_room_id, reason, new_subject_id):
        """Зберігає нову заміну в базу (з урахуванням можливої зміни предмета)"""
        query = """
            INSERT INTO Replacements 
            (schedule_id, date, absent_teacher_id, substitute_teacher_id, new_room_id, reason, status, new_subject_id)
            VALUES (?, ?, ?, ?, ?, ?, 'Призначено', ?)
        """
        self.cursor.execute(query, (schedule_id, date_str, absent_teacher_id, substitute_teacher_id, new_room_id, reason, new_subject_id))
        self.conn.commit()
    

    # ==========================================
    # РОЗКЛАД (SCHEDULE)
    # ==========================================
    def get_full_schedule(self) -> list:
        """Отримує весь розклад з підтягнутими назвами груп, предметів, викладачів та аудиторій"""
        query = """
            SELECT 
                s.schedule_id, s.day_of_week, s.lesson_number,
                s.group_id, g.name AS group_name,
                s.subject_id, sub.name AS subject_name,
                s.teacher_id, t.full_name AS teacher_name,
                s.room_id, r.name AS room_name
            FROM Schedule s
            LEFT JOIN Groups g ON s.group_id = g.group_id
            LEFT JOIN Subjects sub ON s.subject_id = sub.subject_id
            LEFT JOIN Teachers t ON s.teacher_id = t.teacher_id
            LEFT JOIN Rooms r ON s.room_id = r.room_id
            ORDER BY s.day_of_week, s.lesson_number, g.name
        """
        self.cursor.execute(query)
        rows = self.cursor.fetchall()
        
        schedule_list = []
        for row in rows:
            entry = ScheduleEntry(
                schedule_id=row['schedule_id'],
                day_of_week=row['day_of_week'],
                lesson_number=row['lesson_number'],
                group_id=row['group_id'],
                group_name=row['group_name'],
                subject_id=row['subject_id'],
                subject_name=row['subject_name'],
                teacher_id=row['teacher_id'],
                teacher_name=row['teacher_name'],
                room_id=row['room_id'],
                room_name=row['room_name']
            )
            schedule_list.append(entry)
            
        return schedule_list
    

    def get_schedule_for_group(self, group_id: int, week_number: int) -> list:
        """Отримує розклад тільки для обраної групи ТА обраного тижня"""
        query = """
            SELECT 
                s.schedule_id, s.week_number, s.day_of_week, s.lesson_number,
                s.group_id, g.name AS group_name,
                s.subject_id, sub.name AS subject_name,
                s.teacher_id, t.full_name AS teacher_name,
                s.room_id, r.name AS room_name
            FROM Schedule s
            LEFT JOIN Groups g ON s.group_id = g.group_id
            LEFT JOIN Subjects sub ON s.subject_id = sub.subject_id
            LEFT JOIN Teachers t ON s.teacher_id = t.teacher_id
            LEFT JOIN Rooms r ON s.room_id = r.room_id
            WHERE s.group_id = ? AND s.week_number = ?
            ORDER BY s.day_of_week, s.lesson_number
        """
        self.cursor.execute(query, (group_id, week_number))
        rows = self.cursor.fetchall()
        
        schedule_list = []
        for row in rows:
            entry = ScheduleEntry(
                schedule_id=row['schedule_id'],
                week_number=row['week_number'], # ДОДАНО
                day_of_week=row['day_of_week'],
                lesson_number=row['lesson_number'],
                group_id=row['group_id'],
                group_name=row['group_name'],
                subject_id=row['subject_id'],
                subject_name=row['subject_name'],
                teacher_id=row['teacher_id'],
                teacher_name=row['teacher_name'],
                room_id=row['room_id'],
                room_name=row['room_name']
            )
            schedule_list.append(entry)
            
        return schedule_list

    # ==========================================
    # СМАРТ-ФУНКЦІЇ ДЛЯ ДИПЛОМА
    # ==========================================
    def get_available_teachers(self, day_of_week: int, lesson_number: int, date: str) -> List[Teacher]:
        """
        Шукає викладачів, які ВІЛЬНІ в заданий день тижня та на заданій парі.
        Перевіряє як основний розклад, так і вже існуючі заміни на цю дату.
        """
        query = """
            SELECT * FROM Teachers 
            WHERE teacher_id NOT IN (
                -- 1. Викладачі, які мають пару за основним розкладом
                SELECT teacher_id FROM Schedule 
                WHERE day_of_week = ? AND lesson_number = ?
                
                UNION
                
                -- 2. Викладачі, які ВЖЕ призначені на заміну на цю дату і цю пару
                SELECT r.substitute_teacher_id FROM Replacements r
                JOIN Schedule s ON r.schedule_id = s.schedule_id
                WHERE r.date = ? AND s.lesson_number = ? AND r.substitute_teacher_id IS NOT NULL
            )
        """
        self.cursor.execute(query, (day_of_week, lesson_number, date, lesson_number))
        rows = self.cursor.fetchall()
        return [Teacher(
            teacher_id=row['teacher_id'], full_name=row['full_name'], department=row['department']
        ) for row in rows]
    

    # ==========================================
    # ПРЕДМЕТИ (SUBJECTS)
    # ==========================================
    def get_all_subjects(self) -> list:
        query = """
            SELECT s.subject_id, s.name, s.department_id, d.name AS department_name
            FROM Subjects s
            LEFT JOIN Departments d ON s.department_id = d.department_id
            ORDER BY s.name
        """
        self.cursor.execute(query)
        rows = self.cursor.fetchall()
        return [Subject(
            name=row['name'], 
            department_id=row['department_id'],
            department_name=row['department_name'],
            subject_id=row['subject_id']
        ) for row in rows]

    def add_subject(self, subject: Subject):
        query = "INSERT INTO Subjects (name, department_id) VALUES (?, ?)"
        self.cursor.execute(query, (subject.name, subject.department_id))
        self.conn.commit()

    def update_subject(self, subject: Subject):
        query = "UPDATE Subjects SET name = ?, department_id = ? WHERE subject_id = ?"
        self.cursor.execute(query, (subject.name, subject.department_id, subject.subject_id))
        self.conn.commit()

    def delete_subject(self, subject_id: int):
        """Видаляє предмет з бази даних за його ID"""
        query = "DELETE FROM Subjects WHERE subject_id = ?"
        self.cursor.execute(query, (subject_id,))
        self.conn.commit()


    # ==========================================
    # ГРУПИ (GROUPS)
    # ==========================================
    def get_all_groups(self) -> list:
        """Отримує список всіх груп для випадаючого списку"""
        self.cursor.execute("SELECT group_id, name FROM Groups ORDER BY name")
        rows = self.cursor.fetchall()
        # Повертаємо список словників
        return [{'group_id': row['group_id'], 'name': row['name']} for row in rows]
    

    # ==========================================
    # КЕРУВАННЯ РОЗКЛАДОМ ТА ДОВІДНИКАМИ
    # ==========================================
    def get_all_rooms(self) -> list:
        """Отримує всі аудиторії для випадаючого списку"""
        self.cursor.execute("SELECT room_id, name FROM Rooms ORDER BY name")
        return [{'room_id': row['room_id'], 'name': row['name']} for row in self.cursor.fetchall()]

    def add_schedule(self, entry) -> None:
        """Додає нове заняття в розклад"""
        query = """
            INSERT INTO Schedule 
            (week_number, day_of_week, lesson_number, group_id, subject_id, teacher_id, room_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        self.cursor.execute(query, (entry.week_number, entry.day_of_week, entry.lesson_number,
                                    entry.group_id, entry.subject_id, entry.teacher_id, entry.room_id))
        self.conn.commit()

    def check_schedule_conflict(self, week, day, lesson, teacher_id, room_id, exclude_schedule_id=None):
        """
        Перевіряє, чи немає накладок по викладачу або аудиторії.
        Повертає (True, "текст помилки"), якщо є конфлікт, або (False, "") якщо все ок.
        """
        # 1. Перевірка викладача
        params_teacher = [week, day, lesson, teacher_id]
        query_teacher = """
            SELECT g.name FROM Schedule s 
            LEFT JOIN Groups g ON s.group_id = g.group_id
            WHERE s.week_number = ? AND s.day_of_week = ? AND s.lesson_number = ? 
            AND s.teacher_id = ?
        """
        if exclude_schedule_id: # Якщо ми редагуємо пару, ігноруємо її саму
            query_teacher += " AND s.schedule_id != ?"
            params_teacher.append(exclude_schedule_id)
            
        self.cursor.execute(query_teacher, params_teacher)
        teacher_conflict = self.cursor.fetchone()
        
        if teacher_conflict:
            return True, f"Цей викладач вже проводить пару в цей час (Група: {teacher_conflict['name']})."
            
        # 2. Перевірка аудиторії
        params_room = [week, day, lesson, room_id]
        query_room = """
            SELECT g.name FROM Schedule s 
            LEFT JOIN Groups g ON s.group_id = g.group_id
            WHERE s.week_number = ? AND s.day_of_week = ? AND s.lesson_number = ? 
            AND s.room_id = ?
        """
        if exclude_schedule_id:
            query_room += " AND s.schedule_id != ?"
            params_room.append(exclude_schedule_id)
            
        self.cursor.execute(query_room, params_room)
        room_conflict = self.cursor.fetchone()
        
        if room_conflict:
            return True, f"Ця аудиторія вже зайнята в цей час (Група: {room_conflict['name']})."
            
        # Якщо конфліктів немає
        return False, ""


    def update_schedule(self, entry) -> None:
        """Оновлює існуюче заняття (якщо змінили викладача чи аудиторію)"""
        query = """
            UPDATE Schedule 
            SET subject_id = ?, teacher_id = ?, room_id = ?
            WHERE schedule_id = ?
        """
        self.cursor.execute(query, (entry.subject_id, entry.teacher_id, entry.room_id, entry.schedule_id))
        self.conn.commit()

    def delete_schedule(self, schedule_id: int) -> bool:
        """Видаляє заняття з розкладу. Повертає True, якщо успішно, і False, якщо є зв'язані дані."""
        try:
            self.cursor.execute("DELETE FROM Schedule WHERE schedule_id = ?", (schedule_id,))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            # Перехоплюємо помилку зовнішнього ключа
            self.conn.rollback()
            return False
        

    # ==========================================
    # КЕРУВАННЯ ЗАМІНАМИ (REPLACEMENTS)
    # ==========================================
    def get_replacements_by_date(self, date_str: str) -> list:
        """Отримує список замін на конкретну дату з відображенням зміни предмета"""
        query = """
            SELECT 
                r.replacement_id, r.date, r.reason, r.status,
                s.lesson_number, 
                g.name AS group_name, 
                CASE 
                    WHEN r.new_subject_id IS NOT NULL AND r.new_subject_id != s.subject_id 
                    THEN old_sub.name || ' ➔ ' || new_sub.name
                    ELSE old_sub.name
                END AS subject_name,
                t_absent.full_name AS absent_teacher,
                t_sub.full_name AS substitute_teacher,
                room.name AS room_name
            FROM Replacements r
            JOIN Schedule s ON r.schedule_id = s.schedule_id
            JOIN Groups g ON s.group_id = g.group_id
            JOIN Subjects old_sub ON s.subject_id = old_sub.subject_id
            LEFT JOIN Subjects new_sub ON r.new_subject_id = new_sub.subject_id
            JOIN Teachers t_absent ON r.absent_teacher_id = t_absent.teacher_id
            JOIN Teachers t_sub ON r.substitute_teacher_id = t_sub.teacher_id
            JOIN Rooms room ON r.new_room_id = room.room_id
            WHERE r.date = ?
            ORDER BY s.lesson_number, g.name
        """
        self.cursor.execute(query, (date_str,))
        return self.cursor.fetchall()
    

    def get_specific_schedule(self, group_id: int, week: int, day: int, lesson: int):
        """Шукає конкретну пару в розкладі, щоб знайти, кого треба замінити"""
        query = """
            SELECT s.schedule_id, s.teacher_id, s.room_id, 
                   sub.name AS subject_name, t.full_name AS teacher_name
            FROM Schedule s
            LEFT JOIN Subjects sub ON s.subject_id = sub.subject_id
            LEFT JOIN Teachers t ON s.teacher_id = t.teacher_id
            WHERE s.group_id = ? AND s.week_number = ? AND s.day_of_week = ? AND s.lesson_number = ?
        """
        self.cursor.execute(query, (group_id, week, day, lesson))
        return self.cursor.fetchone()

    def add_replacement(self, schedule_id, date_str, absent_teacher_id, substitute_teacher_id, new_room_id, reason, new_subject_id):
        """Зберігає нову заміну в базу (з урахуванням можливої зміни предмета)"""
        query = """
            INSERT INTO Replacements 
            (schedule_id, date, absent_teacher_id, substitute_teacher_id, new_room_id, reason, status, new_subject_id)
            VALUES (?, ?, ?, ?, ?, ?, 'Призначено', ?)
        """
        self.cursor.execute(query, (schedule_id, date_str, absent_teacher_id, substitute_teacher_id, new_room_id, reason, new_subject_id))
        self.conn.commit()

    def get_available_teachers(self, week: int, day: int, lesson: int):
        """Повертає список викладачів, які НЕ проводять пари в зазначений час"""
        query = """
            SELECT teacher_id, full_name 
            FROM Teachers 
            WHERE teacher_id NOT IN (
                SELECT teacher_id FROM Schedule 
                WHERE week_number = ? AND day_of_week = ? AND lesson_number = ?
            )
            ORDER BY full_name
        """
        self.cursor.execute(query, (week, day, lesson))
        return self.cursor.fetchall()


    def get_teacher_schedule(self, teacher_id: int, week_number: int, day_of_week: int = None):
        """Отримує розклад викладача. Якщо day_of_week = None, повертає розклад на весь тиждень."""
        query = """
        SELECT s.lesson_number, s.day_of_week, g.name as group_name, g.group_id,
               sub.name as subject_name, r.name as room_name
        FROM Schedule s
        JOIN Groups g ON s.group_id = g.group_id
        JOIN Subjects sub ON s.subject_id = sub.subject_id
        JOIN Rooms r ON s.room_id = r.room_id
        WHERE s.teacher_id = ? AND s.week_number = ?
        """
        params = [teacher_id, week_number]
        
        # Якщо передали конкретний день — фільтруємо по ньому
        if day_of_week is not None:
            query += " AND s.day_of_week = ?"
            params.append(day_of_week)
            
        # Сортуємо спочатку по днях тижня, а потім по парах
        query += " ORDER BY s.day_of_week ASC, s.lesson_number ASC"
        
        self.cursor.execute(query, tuple(params))
        rows = self.cursor.fetchall()
        
        columns = [column[0] for column in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    

    def delete_replacement(self, replacement_id: int):
        """Видаляє призначену заміну з бази даних"""
        query = "DELETE FROM Replacements WHERE replacement_id = ?"
        self.cursor.execute(query, (replacement_id,))
        self.conn.commit()

    def get_replacements_by_period(self, start_date: str, end_date: str):
        """Отримує список замін у вказаному діапазоні дат (включно)"""
        query = """
        SELECT r.replacement_id, 
               r.date as replacement_date, 
               sch.lesson_number,
               g.name as group_name, 
               s.name as subject_name,
               s2.name as new_subject_name,
               t1.full_name as absent_teacher, 
               t2.full_name as substitute_teacher,
               rm.name as room_name
        FROM Replacements r
        JOIN Schedule sch ON r.schedule_id = sch.schedule_id
        JOIN Groups g ON sch.group_id = g.group_id
        JOIN Subjects s ON sch.subject_id = s.subject_id
        LEFT JOIN Subjects s2 ON r.new_subject_id = s2.subject_id 
        JOIN Teachers t1 ON r.absent_teacher_id = t1.teacher_id
        JOIN Teachers t2 ON r.substitute_teacher_id = t2.teacher_id
        JOIN Rooms rm ON r.new_room_id = rm.room_id
        WHERE r.date BETWEEN ? AND ?
        -- ЗМІНА: r.date DESC (від нових до старих), а пари в межах одного дня ASC (від 1 до 5)
        ORDER BY r.date DESC, sch.lesson_number ASC 
        """
        
        self.cursor.execute(query, (start_date, end_date))
        rows = self.cursor.fetchall()
        
        columns = [column[0] for column in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    
    def get_substitute_info_by_replacement(self, replacement_id):
        """Повертає telegram_chat_id викладача, який був призначений на заміну"""
        query = """
            SELECT t.telegram_chat_id 
            FROM Replacements r
            JOIN Teachers t ON r.substitute_teacher_id = t.teacher_id
            WHERE r.replacement_id = ?
        """
        try:
            # Використовуємо self.cursor, який вже створений в __init__
            self.cursor.execute(query, (replacement_id,))
            result = self.cursor.fetchone()
            
            # Оскільки ми використовуємо row_factory = sqlite3.Row, 
            # звертаємося за ім'ям колонки
            if result and result['telegram_chat_id']:
                return {'chat_id': result['telegram_chat_id']}
            return None
        except Exception as e:
            print(f"Помилка в get_substitute_info_by_replacement: {e}")
            return None