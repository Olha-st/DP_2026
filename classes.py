class Department:
    def __init__(self, name: str, department_id: int = None):
        self.department_id = department_id
        self.name = name

    def __str__(self):
        return self.name


class Teacher:
    def __init__(self, full_name: str, department_id: int = None, 
                 department_name: str = None, secret_code: str = None, 
                 telegram_chat_id: int = None, teacher_id: int = None):
        self.teacher_id = teacher_id
        self.full_name = full_name
        self.department_id = department_id     
        self.department_name = department_name 
        self.secret_code = secret_code
        self.telegram_chat_id = telegram_chat_id


class Subject:
    def __init__(self, name: str, department_id: int = None, 
                 department_name: str = None, subject_id: int = None):
        self.subject_id = subject_id
        self.name = name
        self.department_id = department_id       
        self.department_name = department_name  

    def __str__(self):
        return self.name


class Group:
    def __init__(self, name: str, students_count: int = None, group_id: int = None):
        self.group_id = group_id
        self.name = name
        self.students_count = students_count

    def __str__(self):
        return self.name


class Room:
    def __init__(self, name: str, capacity: int = None, room_id: int = None):
        self.room_id = room_id
        self.name = name
        self.capacity = capacity

    def __str__(self):
        return self.name


class ScheduleItem:
    def __init__(self, day_of_week: int, lesson_number: int, group_id: int, 
                 subject_id: int, teacher_id: int, room_id: int, 
                 schedule_id: int = None):
        self.schedule_id = schedule_id
        self.day_of_week = day_of_week
        self.lesson_number = lesson_number
        self.group_id = group_id
        self.subject_id = subject_id
        self.teacher_id = teacher_id
        self.room_id = room_id


class Replacement:
    def __init__(self, schedule_id: int, date: str, absent_teacher_id: int, 
                 reason: str, status: str = 'Заплановано', 
                 substitute_teacher_id: int = None, new_room_id: int = None, 
                 replacement_id: int = None):
        self.replacement_id = replacement_id
        self.schedule_id = schedule_id
        self.date = date  # Формат 'YYYY-MM-DD'
        self.absent_teacher_id = absent_teacher_id
        self.reason = reason
        self.status = status
        self.substitute_teacher_id = substitute_teacher_id
        self.new_room_id = new_room_id

class ScheduleEntry:
    def __init__(self, schedule_id=None, week_number=None, day_of_week=None, lesson_number=None,
                 group_id=None, group_name="",
                 subject_id=None, subject_name="",
                 teacher_id=None, teacher_name="",
                 room_id=None, room_name=""):
        self.schedule_id = schedule_id
        self.week_number = week_number
        self.day_of_week = day_of_week
        self.lesson_number = lesson_number
        self.group_id = group_id
        self.group_name = group_name
        self.subject_id = subject_id
        self.subject_name = subject_name
        self.teacher_id = teacher_id
        self.teacher_name = teacher_name
        self.room_id = room_id
        self.room_name = room_name