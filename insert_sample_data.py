import pymysql
from werkzeug.security import generate_password_hash

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'rathi@05',
    'database': 'academic_tracker_db'
}

def get_marks_insert_columns(cursor):
    cursor.execute('SHOW COLUMNS FROM marks')
    columns = [row[0].lower() for row in cursor.fetchall()]
    if 'student_id' not in columns:
        return None, None, None

    if 'marks' in columns:
        mark_column = 'marks'
    elif 'mark' in columns:
        mark_column = 'mark'
    elif 'score' in columns:
        mark_column = 'score'
    else:
        return None, None, None

    insert_columns = ['student_id']
    if 'subject_id' in columns:
        insert_columns.append('subject_id')
    elif 'subject_name' in columns:
        insert_columns.append('subject_name')
    else:
        return None, None, None

    insert_columns.append(mark_column)
    if 'department_id' in columns:
        insert_columns.append('department_id')
    if 'year' in columns:
        insert_columns.append('year')
    if 'semester' in columns:
        insert_columns.append('semester')

    return insert_columns, mark_column, columns

def build_student_rows(dept_dict):
    dept_codes = {
        'BSc Computer Science': 'CS',
        'BSc Maths': 'MA',
        'BSc Physics': 'PH',
        'BSc Chemistry': 'CH',
        'Botany': 'BT',
        'Zoology': 'ZO',
        'Geology': 'GE',
        'BA English': 'EN',
        'BA Tamil': 'TA',
        'BA Economics': 'EC',
        'BBA': 'BB',
        'BCom': 'BC'
    }

    first_names = [
        'Aarav', 'Ananya', 'Arjun', 'Bhavya', 'Devesh', 'Esha',
        'Faizan', 'Gitanjali', 'Harinath', 'Isha', 'Javed', 'Kavita',
        'Lavanya', 'Manoj', 'Nidhi', 'Ojaswini', 'Praveen', 'Qurat',
        'Rohit', 'Sneha', 'Tejaswini', 'Usha', 'Vivek', 'Wafa',
        'Xavier', 'Yalini', 'Zara', 'Aditya', 'Binita', 'Chinmay',
        'Diksha', 'Eeshan', 'Firoz', 'Gauri', 'Harsha', 'Ishaan',
        'Pallavi', 'Quentin', 'Ritika', 'Sahil', 'Raghav', 'Sana',
        'Tarun', 'Uma', 'Varun', 'Wamiqa', 'Xena', 'Yash', 'Bhumi',
        'Chitra', 'Aadhya', 'Bharat', 'Charu', 'Devi', 'Eesha',
        'Faiz', 'Harish', 'Geetika', 'Harini', 'Ishanita', 'Jayant',
        'Jaya', 'Kunal', 'Manish'
    ]

    last_names = [
        'Kumar', 'Sen', 'Nair', 'Reddy', 'Iyer', 'Khan',
        'Das', 'Rao', 'Patel', 'Ali', 'Joshi', 'Menon',
        'Sharma', 'Singh', 'Fatima', 'Mehta', 'Pillai', 'Verma',
        'Kulkarni', 'Desai', 'Gupta', 'Varma', 'Prasad', 'Nadar',
        'Kapoor', 'Bhargava', 'Balan', 'Chauhan', 'Raj', 'Joseph',
        'Prakash', 'Iyer', 'Naidu', 'Nayak', 'Bhattacharya', 'Khan',
        'Shah', 'Rajan', 'Senapati', 'Mishra', 'Saxena', 'Nayak'
    ]

    students = []
    phone_number = 9000000001
    name_counter = 0

    for department in dept_dict:
        code = dept_codes[department]
        for year in (1, 2, 3):
            for seq in range(1, 6):
                student_id = f"{code}{year}{seq:02d}"
                first = first_names[name_counter % len(first_names)]
                last = last_names[name_counter % len(last_names)]
                full_name = f"{first} {last}"
                email = f"{first.lower()}.{last.lower()}.{student_id.lower()}@student.com"
                students.append((
                    student_id,
                    full_name,
                    email,
                    department,
                    str(phone_number),
                    dept_dict[department],
                    year
                ))
                phone_number += 1
                name_counter += 1

    return students

def insert_sample_data():
    conn = pymysql.connect(**db_config)
    cursor = conn.cursor()

    print("🗑️ Clearing existing data...")
    try:
        cursor.execute('DELETE FROM marks')
        cursor.execute('DELETE FROM register')
        cursor.execute('DELETE FROM subjects')
        cursor.execute('DELETE FROM departments')
        conn.commit()
        print("✅ Data cleared!")
    except Exception as e:
        print(f"Note: {e}")

    departments = [
        'BSc Computer Science',
        'BSc Maths',
        'BSc Physics',
        'BSc Chemistry',
        'Botany',
        'Zoology',
        'Geology',
        'BA English',
        'BA Tamil',
        'BA Economics',
        'BBA',
        'BCom'
    ]

    print("\n📚 Inserting departments...")
    for dept in departments:
        cursor.execute('INSERT INTO departments (name) VALUES (%s)', (dept,))
    conn.commit()

    cursor.execute('SELECT id, name FROM departments')
    dept_dict = {name: id_ for (id_, name) in cursor.fetchall()}

    department_subjects = {
        'BSc Computer Science': {
            1: {
                1: [
                    ('Programming Fundamentals', 4),
                    ('Discrete Mathematics', 4),
                    ('English', 2),
                    ('Introduction to Computing', 4),
                    ('Physics for CS', 3),
                    ('Lab: Computer Systems', 4)
                ],
                2: [
                    ('Data Structures', 4),
                    ('Digital Systems', 4),
                    ('Hindi', 2),
                    ('Statistics', 3),
                    ('Environmental Science', 3),
                    ('Lab: Data Structures', 4)
                ]
            },
            2: {
                1: [
                    ('Database Systems', 4),
                    ('Operating Systems', 4),
                    ('Communication Skills', 2),
                    ('Discrete Mathematics II', 4),
                    ('Computer Networks', 3),
                    ('Lab: DBMS', 4)
                ],
                2: [
                    ('Software Engineering', 4),
                    ('Web Technologies', 4),
                    ('Professional Ethics', 2),
                    ('Data Science', 3),
                    ('Cyber Security', 3),
                    ('Lab: Web Development', 4)
                ]
            },
            3: {
                1: [
                    ('Artificial Intelligence', 4),
                    ('Cloud Computing', 4),
                    ('Project Management', 2),
                    ('Advanced Algorithms', 4),
                    ('Mobile Computing', 3),
                    ('Lab: AI', 4)
                ],
                2: [
                    ('Machine Learning', 4),
                    ('Distributed Systems', 4),
                    ('Research Methodology', 2),
                    ('Blockchain Technology', 3),
                    ('DevOps', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'BSc Maths': {
            1: {
                1: [
                    ('Calculus', 4),
                    ('Linear Algebra', 4),
                    ('Reasoning & English', 2),
                    ('Probability', 3),
                    ('Statistics', 3),
                    ('Lab: Mathematics Software', 4)
                ],
                2: [
                    ('Differential Equations', 4),
                    ('Vector Calculus', 4),
                    ('Tamil', 2),
                    ('Mathematical Modelling', 3),
                    ('Numerical Methods', 3),
                    ('Lab: Mathematical Computing', 4)
                ]
            },
            2: {
                1: [
                    ('Abstract Algebra', 4),
                    ('Real Analysis', 4),
                    ('Communication Skills', 2),
                    ('Complex Analysis', 4),
                    ('Partial Differential Equations', 3),
                    ('Lab: Math Tools', 4)
                ],
                2: [
                    ('Topology', 4),
                    ('Statistics II', 4),
                    ('Professional Ethics', 2),
                    ('Operations Research', 3),
                    ('Mathematical Modelling II', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('Measure Theory', 4),
                    ('Numerical Analysis', 4),
                    ('Research Methodology', 2),
                    ('Graph Theory', 4),
                    ('Cryptography', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Functional Analysis', 4),
                    ('Statistical Inference', 4),
                    ('Advanced Communication', 2),
                    ('Optimization', 3),
                    ('Financial Mathematics', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'BSc Physics': {
            1: {
                1: [
                    ('Mechanics', 4),
                    ('Waves & Optics', 4),
                    ('English', 2),
                    ('Mathematics for Physics', 4),
                    ('Environmental Science', 3),
                    ('Physics Lab', 4)
                ],
                2: [
                    ('Electromagnetism', 4),
                    ('Thermodynamics', 4),
                    ('Hindi', 2),
                    ('Materials Science', 3),
                    ('Digital Electronics', 4),
                    ('Lab: Physics Experiments', 4)
                ]
            },
            2: {
                1: [
                    ('Quantum Mechanics', 4),
                    ('Statistical Mechanics', 4),
                    ('Communication Skills', 2),
                    ('Solid State Physics', 4),
                    ('Nuclear Physics', 3),
                    ('Lab: Modern Physics', 4)
                ],
                2: [
                    ('Optical Physics', 4),
                    ('Computational Physics', 4),
                    ('Professional Ethics', 2),
                    ('Semiconductor Physics', 3),
                    ('Energy Physics', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('Particle Physics', 4),
                    ('Condensed Matter Physics', 4),
                    ('Research Methodology', 2),
                    ('Astrophysics', 4),
                    ('Medical Physics', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Nanotechnology', 4),
                    ('Laser Physics', 4),
                    ('Advanced Communication', 2),
                    ('Plasma Physics', 3),
                    ('Material Characterization', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'BSc Chemistry': {
            1: {
                1: [
                    ('Inorganic Chemistry', 4),
                    ('Organic Chemistry', 4),
                    ('English', 2),
                    ('Physical Chemistry', 4),
                    ('Environmental Science', 3),
                    ('Chemistry Lab', 4)
                ],
                2: [
                    ('Analytical Chemistry', 4),
                    ('Biochemistry', 4),
                    ('Tamil', 2),
                    ('Medicinal Chemistry', 3),
                    ('Chemical Process Principles', 3),
                    ('Lab: Organic Chemistry', 4)
                ]
            },
            2: {
                1: [
                    ('Polymer Chemistry', 4),
                    ('Electrochemistry', 4),
                    ('Communication Skills', 2),
                    ('Surface Chemistry', 4),
                    ('Nanochemistry', 3),
                    ('Lab: Inorganic Chemistry', 4)
                ],
                2: [
                    ('Industrial Chemistry', 4),
                    ('Green Chemistry', 4),
                    ('Professional Ethics', 2),
                    ('Pharmaceutical Chemistry', 3),
                    ('Spectroscopy', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('Analytical Techniques', 4),
                    ('Environmental Chemistry', 4),
                    ('Research Methodology', 2),
                    ('Computational Chemistry', 4),
                    ('Biotechnology', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Advanced Organic Chemistry', 4),
                    ('Advanced Inorganic Chemistry', 4),
                    ('Advanced Communication', 2),
                    ('Chemical Safety', 3),
                    ('Project Management', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'Botany': {
            1: {
                1: [
                    ('Plant Biology', 4),
                    ('Plant Anatomy', 4),
                    ('English', 2),
                    ('Ecology', 3),
                    ('Genetics', 3),
                    ('Botany Lab', 4)
                ],
                2: [
                    ('Plant Physiology', 4),
                    ('Plant Taxonomy', 4),
                    ('Tamil', 2),
                    ('Microbiology', 3),
                    ('Environmental Biology', 3),
                    ('Lab: Plant Studies', 4)
                ]
            },
            2: {
                1: [
                    ('Plant Biotechnology', 4),
                    ('Plant Ecology', 4),
                    ('Communication Skills', 2),
                    ('Plant Pathology', 4),
                    ('Ethnobotany', 3),
                    ('Lab: Tissue Culture', 4)
                ],
                2: [
                    ('Medicinal Botany', 4),
                    ('Plant Genetics', 4),
                    ('Professional Ethics', 2),
                    ('Floriculture', 3),
                    ('Plant Conservation', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('Plant Breeding', 4),
                    ('Plant Biotechnology II', 4),
                    ('Research Methodology', 2),
                    ('Plant Biochemistry', 4),
                    ('Plant Physiology II', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Advanced Ecology', 4),
                    ('Plant Tissue Culture', 4),
                    ('Advanced Communication', 2),
                    ('Agroforestry', 3),
                    ('Project Management', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'Zoology': {
            1: {
                1: [
                    ('Animal Biology', 4),
                    ('Cell Biology', 4),
                    ('English', 2),
                    ('Ecology', 3),
                    ('Genetics', 3),
                    ('Zoology Lab', 4)
                ],
                2: [
                    ('Animal Physiology', 4),
                    ('Evolution', 4),
                    ('Tamil', 2),
                    ('Biochemistry', 3),
                    ('Biodiversity', 3),
                    ('Lab: Animal Studies', 4)
                ]
            },
            2: {
                1: [
                    ('Entomology', 4),
                    ('Animal Behaviour', 4),
                    ('Communication Skills', 2),
                    ('Wildlife Biology', 4),
                    ('Parasitology', 3),
                    ('Lab: Zoology', 4)
                ],
                2: [
                    ('Aquaculture', 4),
                    ('Fisheries Science', 4),
                    ('Professional Ethics', 2),
                    ('Molecular Biology', 3),
                    ('Biostatistics', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('Endocrinology', 4),
                    ('Neurobiology', 4),
                    ('Research Methodology', 2),
                    ('Reproductive Biology', 4),
                    ('Conservation Biology', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Immunology', 4),
                    ('Animal Biotechnology', 4),
                    ('Advanced Communication', 2),
                    ('Genomics', 3),
                    ('Project Management', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'Geology': {
            1: {
                1: [
                    ('Earth Science', 4),
                    ('Mineralogy', 4),
                    ('English', 2),
                    ('Geomorphology', 3),
                    ('Mineral Physics', 3),
                    ('Geology Lab', 4)
                ],
                2: [
                    ('Structural Geology', 4),
                    ('Paleontology', 4),
                    ('Tamil', 2),
                    ('Environmental Geology', 3),
                    ('Economic Geology', 3),
                    ('Lab: Geology', 4)
                ]
            },
            2: {
                1: [
                    ('Sedimentology', 4),
                    ('Petrology', 4),
                    ('Communication Skills', 2),
                    ('Geochemistry', 4),
                    ('Hydrogeology', 3),
                    ('Lab: Rock Studies', 4)
                ],
                2: [
                    ('Remote Sensing', 4),
                    ('Engineering Geology', 4),
                    ('Professional Ethics', 2),
                    ('Structural Analysis', 3),
                    ('Mineral Exploration', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('Environmental Geology II', 4),
                    ('Geophysical Methods', 4),
                    ('Research Methodology', 2),
                    ('Paleoclimatology', 4),
                    ('Petroleum Geology', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Engineering Surveys', 4),
                    ('Applied Geology', 4),
                    ('Advanced Communication', 2),
                    ('Field Methods', 3),
                    ('Project Management', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'BA English': {
            1: {
                1: [
                    ('English Literature', 4),
                    ('Writing Skills', 4),
                    ('English Grammar', 2),
                    ('Communication Skills', 3),
                    ('Basic Linguistics', 3),
                    ('Language Lab', 4)
                ],
                2: [
                    ('Modern Literature', 4),
                    ('Drama', 4),
                    ('Tamil', 2),
                    ('Creative Writing', 3),
                    ('Public Speaking', 3),
                    ('Language Lab', 4)
                ]
            },
            2: {
                1: [
                    ('Indian Writing in English', 4),
                    ('World Novel', 4),
                    ('Research Methodology', 2),
                    ('Literary Theory', 4),
                    ('Translation Studies', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Postcolonial Literature', 4),
                    ('Media Studies', 4),
                    ('Professional Ethics', 2),
                    ('Comparative Literature', 3),
                    ('Drama Workshop', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('Contemporary English Literature', 4),
                    ('Creative Writing II', 4),
                    ('Advanced Communication', 2),
                    ('Gender Studies', 4),
                    ('Cultural Studies', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Research Project', 4),
                    ('Literary Criticism', 4),
                    ('Advanced Grammar', 2),
                    ('Professional Writing', 3),
                    ('Public Speaking II', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'BA Tamil': {
            1: {
                1: [
                    ('Tamil Literature', 4),
                    ('Tamil Grammar', 4),
                    ('Tamil Composition', 2),
                    ('Communication Skills', 3),
                    ('Culture Studies', 3),
                    ('Language Lab', 4)
                ],
                2: [
                    ('Tamil Poetry', 4),
                    ('Tamil Prose', 4),
                    ('English', 2),
                    ('Translation Studies', 3),
                    ('Public Speaking', 3),
                    ('Language Lab', 4)
                ]
            },
            2: {
                1: [
                    ('Tamil Literary Theory', 4),
                    ('Folklore Studies', 4),
                    ('Research Methodology', 2),
                    ('Comparative Literature', 4),
                    ('Tamil Drama', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Modern Tamil Prose', 4),
                    ('Classical Tamil Poetry', 4),
                    ('Professional Ethics', 2),
                    ('Tamil Linguistics', 3),
                    ('Translation Workshop', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('Advanced Tamil Literature', 4),
                    ('Tamil Criticism', 4),
                    ('Advanced Communication', 2),
                    ('Cultural History', 4),
                    ('Media Studies', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Research Project', 4),
                    ('Tamil Language Pedagogy', 4),
                    ('Professional Writing', 2),
                    ('Literary Translation', 3),
                    ('Project Management', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'BA Economics': {
            1: {
                1: [
                    ('Microeconomics', 4),
                    ('Macroeconomics', 4),
                    ('English', 2),
                    ('Statistics', 3),
                    ('Business Mathematics', 3),
                    ('Economic History', 4)
                ],
                2: [
                    ('Indian Economy', 4),
                    ('International Trade', 4),
                    ('Tamil', 2),
                    ('Public Finance', 3),
                    ('Business Environment', 3),
                    ('Research Project', 4)
                ]
            },
            2: {
                1: [
                    ('Labour Economics', 4),
                    ('Monetary Economics', 4),
                    ('Communication Skills', 2),
                    ('Development Economics', 4),
                    ('Banking Theory', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Econometrics', 4),
                    ('Public Policy', 4),
                    ('Professional Ethics', 2),
                    ('Environmental Economics', 3),
                    ('Agricultural Economics', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('International Finance', 4),
                    ('Research Methodology', 4),
                    ('Advanced Communication', 2),
                    ('Project Appraisal', 4),
                    ('Marketing Economics', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Economic Planning', 4),
                    ('Financial Markets', 4),
                    ('Policy Analysis', 2),
                    ('Public Sector Economics', 3),
                    ('Project Management', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'BBA': {
            1: {
                1: [
                    ('Principles of Management', 4),
                    ('Financial Accounting', 4),
                    ('Business English', 2),
                    ('Business Mathematics', 3),
                    ('Organisational Behaviour', 3),
                    ('Computer Applications', 4)
                ],
                2: [
                    ('Marketing Management', 4),
                    ('Business Law', 4),
                    ('Tamil', 2),
                    ('Human Resource Management', 3),
                    ('Managerial Economics', 3),
                    ('Lab: Office Tools', 4)
                ]
            },
            2: {
                1: [
                    ('Business Research', 4),
                    ('Corporate Finance', 4),
                    ('Communication Skills', 2),
                    ('Operations Management', 4),
                    ('Business Ethics', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Strategic Management', 4),
                    ('Entrepreneurship', 4),
                    ('Professional Ethics', 2),
                    ('Retail Management', 3),
                    ('Business Analytics', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('International Business', 4),
                    ('Leadership Skills', 4),
                    ('Advanced Communication', 2),
                    ('Supply Chain Management', 4),
                    ('Project Appraisal', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Digital Marketing', 4),
                    ('Business Strategy', 4),
                    ('Research Project', 2),
                    ('Financial Markets', 3),
                    ('Project Management', 3),
                    ('Project Work', 4)
                ]
            }
        },
        'BCom': {
            1: {
                1: [
                    ('Financial Accounting', 4),
                    ('Business Law', 4),
                    ('English', 2),
                    ('Business Mathematics', 3),
                    ('Business Economics', 3),
                    ('Commercial Geography', 4)
                ],
                2: [
                    ('Corporate Accounting', 4),
                    ('Business Economics II', 4),
                    ('Tamil', 2),
                    ('Taxation', 3),
                    ('Auditing', 3),
                    ('Computerised Accounting', 4)
                ]
            },
            2: {
                1: [
                    ('Cost Accounting', 4),
                    ('Corporate Law', 4),
                    ('Communication Skills', 2),
                    ('Income Tax', 4),
                    ('Business Statistics', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Management Accounting', 4),
                    ('Financial Management', 4),
                    ('Professional Ethics', 2),
                    ('Business Environment', 3),
                    ('E-Commerce', 3),
                    ('Project Work', 4)
                ]
            },
            3: {
                1: [
                    ('Investment Analysis', 4),
                    ('International Business', 4),
                    ('Advanced Communication', 2),
                    ('Auditing Standards', 4),
                    ('Business Research', 3),
                    ('Seminar', 4)
                ],
                2: [
                    ('Corporate Taxation', 4),
                    ('Financial Markets', 4),
                    ('Research Project', 2),
                    ('Risk Management', 3),
                    ('Project Management', 3),
                    ('Project Work', 4)
                ]
            }
        }
    }

    subjects_data = []
    for department, years in department_subjects.items():
        dept_id = dept_dict[department]
        for year, semesters in years.items():
            for semester, subjects in semesters.items():
                for subject_name, credits in subjects:
                    subjects_data.append((dept_id, year, semester, subject_name, credits))

    print("\n📚 Inserting subjects...")
    subject_count = 0
    for subject in subjects_data:
        cursor.execute(
            'INSERT INTO subjects (department_id, year, semester, subject_name, credits) VALUES (%s, %s, %s, %s, %s)',
            subject
        )
        subject_count += 1
    conn.commit()
    print(f"✅ {subject_count} subjects inserted!")

    students_data = build_student_rows(dept_dict)

    print("\n👥 Inserting students...")
    student_count = 0
    for student in students_data:
        student_id, full_name, email, course, phone, department_id, year = student
        password_hash = generate_password_hash('student123')
        cursor.execute(
            'INSERT INTO register (student_id, full_name, email, course, phone, password_hash, department_id, year) '
            'VALUES (%s, %s, %s, %s, %s, %s, %s, %s)',
            (student_id, full_name, email, course, phone, password_hash, department_id, year)
        )
        student_count += 1
    conn.commit()
    print(f"✅ {student_count} students inserted!")

    cursor.execute('SELECT id, department_id, year, semester, subject_name FROM subjects')
    subjects = cursor.fetchall()
    subjects_by_dept_year = {}
    for subject_id, dept_id, year, semester, subject_name in subjects:
        subjects_by_dept_year.setdefault(dept_id, {}).setdefault(year, []).append(
            (subject_id, semester, subject_name)
        )

    insert_columns, mark_column, marks_columns = get_marks_insert_columns(cursor)
    if insert_columns is None:
        print("⚠️ Could not insert marks: marks table schema not recognized.")
    else:
        print("\n📝 Inserting marks...")
        marks_count = 0
        placeholder = ', '.join(['%s'] * len(insert_columns))
        query = f"INSERT INTO marks ({', '.join(insert_columns)}) VALUES ({placeholder})"

        for student_index, student in enumerate(students_data):
            student_id, _, _, _, _, department_id, year = student
            subjects_for_student = subjects_by_dept_year.get(department_id, {}).get(year, [])
            for subject_index, (subject_id, semester, subject_name) in enumerate(subjects_for_student):
                mark_value = 55 + ((student_index * 5 + subject_index * 3) % 41)
                row = [student_id]
                if 'subject_id' in insert_columns:
                    row.append(subject_id)
                else:
                    row.append(subject_name)
                row.append(mark_value)
                if 'department_id' in insert_columns:
                    row.append(department_id)
                if 'year' in insert_columns:
                    row.append(year)
                if 'semester' in insert_columns:
                    row.append(semester)
                cursor.execute(query, tuple(row))
                marks_count += 1
        conn.commit()
        print(f"✅ {marks_count} marks inserted!")

    print("\n✅ Sample data inserted successfully")
    print(f"Departments: {len(dept_dict)}")
    print(f"Subjects: {subject_count}")
    print(f"Students: {student_count}")
    print("Admin login: admin / admin123")
    print("Student password for all sample students: student123")

    cursor.close()
    conn.close()

if __name__ == '__main__':
    insert_sample_data()