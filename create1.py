import sqlite3

def create_and_populate_db():
    conn = sqlite3.connect('schedule_system.db')
    cursor = conn.cursor()

    # Вмикаємо підтримку зовнішніх ключів
    cursor.execute("PRAGMA foreign_keys = ON;")
    print("Створення таблиць...")

    # 1. Таблиця Departments
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Departments (
        department_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    )
    ''')

    # 2. Таблиця Teachers 
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Teachers (
        teacher_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        department_id INTEGER,
        secret_code TEXT,
        telegram_chat_id INTEGER,
        FOREIGN KEY (department_id) REFERENCES Departments(department_id)
    )
    ''')

    # 3. Таблиця Subjects (ТУТ МИ ДОДАЛИ department_id)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Subjects (
        subject_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        department_id INTEGER,
        FOREIGN KEY (department_id) REFERENCES Departments(department_id)
    )
    ''')

    # 4. Таблиця Groups
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Groups (
        group_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        students_count INTEGER
    )
    ''')

    # 5. Таблиця Rooms
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Rooms (
        room_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        capacity INTEGER
    )
    ''')

    # 6. Таблиця Schedule
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Schedule (
        schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
        day_of_week INTEGER,
        lesson_number INTEGER,
        group_id INTEGER,
        subject_id INTEGER,
        teacher_id INTEGER,
        room_id INTEGER,
        FOREIGN KEY (group_id) REFERENCES Groups(group_id),
        FOREIGN KEY (subject_id) REFERENCES Subjects(subject_id),
        FOREIGN KEY (teacher_id) REFERENCES Teachers(teacher_id),
        FOREIGN KEY (room_id) REFERENCES Rooms(room_id)
    )
    ''')

    # 7. Таблиця Replacements
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Replacements (
        replacement_id INTEGER PRIMARY KEY AUTOINCREMENT,
        schedule_id INTEGER,
        date TEXT,
        absent_teacher_id INTEGER,
        substitute_teacher_id INTEGER,
        new_room_id INTEGER,
        reason TEXT,
        status TEXT,
        FOREIGN KEY (schedule_id) REFERENCES Schedule(schedule_id),
        FOREIGN KEY (absent_teacher_id) REFERENCES Teachers(teacher_id),
        FOREIGN KEY (substitute_teacher_id) REFERENCES Teachers(teacher_id),
        FOREIGN KEY (new_room_id) REFERENCES Rooms(room_id)
    )
    ''')

    print("Таблиці успішно створені! Додаємо тестові дані...")

    # Очищаємо таблиці перед вставкою
    tables = ['Replacements', 'Schedule', 'Rooms', 'Groups', 'Subjects', 'Teachers', 'Departments']
    for table in tables:
        cursor.execute(f'DELETE FROM {table}')
        cursor.execute(f'DELETE FROM sqlite_sequence WHERE name="{table}"')

    # Тестові дані
    departments_data = [('Кафедра вищої математики',), ('Кафедра програмування',)]
    cursor.executemany('INSERT INTO Departments (name) VALUES (?)', departments_data)

    teachers_data = [
        ('Іваненко Іван Іванович', 1, '1111', None),
        ('Петренко Петро Петрович', 2, '2222', None),
        ('Сидоренко Світлана Сергіївна', 1, '3333', None)
    ]
    cursor.executemany('INSERT INTO Teachers (full_name, department_id, secret_code, telegram_chat_id) VALUES (?, ?, ?, ?)', teachers_data)

    subjects_data = [
        ('Вища математика', 1),
        ('Бази даних', 2),
        ('Алгоритми та структури даних', 2)
    ]
    cursor.executemany('INSERT INTO Subjects (name, department_id) VALUES (?, ?)', subjects_data)

    groups_data = [('КН-21', 25), ('КН-22', 28), ('ПЗ-11', 30)]
    cursor.executemany('INSERT INTO Groups (name, students_count) VALUES (?, ?)', groups_data)

    rooms_data = [('Ауд. 104', 35), ('Комп. клас 1', 15), ('Ауд. 201', 60)]
    cursor.executemany('INSERT INTO Rooms (name, capacity) VALUES (?, ?)', rooms_data)

    schedule_data = [
        (1, 1, 1, 1, 1, 1),
        (1, 2, 1, 2, 2, 2),
        (1, 1, 2, 1, 3, 3)
    ]
    cursor.executemany('''
    INSERT INTO Schedule (day_of_week, lesson_number, group_id, subject_id, teacher_id, room_id) 
    VALUES (?, ?, ?, ?, ?, ?)''', schedule_data)

    replacements_data = [
        (1, '2026-03-23', 1, 3, 1, 'Лікарняний', 'Заплановано') 
    ]
    cursor.executemany('''
    INSERT INTO Replacements (schedule_id, date, absent_teacher_id, substitute_teacher_id, new_room_id, reason, status) 
    VALUES (?, ?, ?, ?, ?, ?, ?)''', replacements_data)

    conn.commit()
    conn.close()
    print("Тестові дані успішно додані! База даних готова до роботи.")

if __name__ == '__main__':
    create_and_populate_db()