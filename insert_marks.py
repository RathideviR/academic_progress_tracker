import pymysql
from datetime import datetime
import random

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'rathi@05',
    'database': 'academic_tracker_db'
}

def insert_marks_for_all_students():
    conn = pymysql.connect(**db_config)
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    print("📝 Fetching all students...")
    cursor.execute('SELECT id, student_id, email, full_name, department_id, year FROM register')
    students = cursor.fetchall()
    print(f"✅ Found {len(students)} students")

    print("\n📚 Fetching all subjects...")
    cursor.execute('''
        SELECT id, department_id, year, semester, subject_name 
        FROM subjects 
        ORDER BY department_id, year, semester
    ''')
    subjects = cursor.fetchall()
    print(f"✅ Found {len(subjects)} subjects")

    print("\n📊 Inserting marks for all students...")
    marks_count = 0
    
    for student in students:
        full_name = student['full_name']
        email = student['email']
        dept_id = student['department_id']
        year = student['year']
        
        for subject in subjects:
            if subject['department_id'] == dept_id and subject['year'] == year:
                subject_name = subject['subject_name']
                semester = subject['semester']
                
                score = random.randint(55, 100)
                
                if score >= 90:
                    grade = 'A+'
                elif score >= 80:
                    grade = 'A'
                elif score >= 70:
                    grade = 'B'
                elif score >= 60:
                    grade = 'C'
                else:
                    grade = 'D'
                
                try:
                    cursor.execute('''
                        INSERT INTO marks 
                        (student_name, student_email, subject, score, grade, semester, date_added)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ''', (full_name, email, subject_name, score, grade, semester, datetime.now().date()))
                    marks_count += 1
                except Exception as e:
                    pass
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print(f"\n✅ Successfully inserted {marks_count} marks!")
    print(f"📊 All registered students now have marks for their subjects")

if __name__ == '__main__':
    insert_marks_for_all_students()