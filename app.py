from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash, send_file
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
import traceback
import io
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'rathi@05',
    'database': 'academic_tracker_db'
}

def init_db():
    conn = pymysql.connect(**db_config)
    c = conn.cursor()
    
    # Departments table
    c.execute('''
        CREATE TABLE IF NOT EXISTS departments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) UNIQUE NOT NULL
        )
    ''')
    
    # Subjects table (linked to department, year, semester)
    c.execute('''
        CREATE TABLE IF NOT EXISTS subjects (
            id INT AUTO_INCREMENT PRIMARY KEY,
            department_id INT NOT NULL,
            year INT NOT NULL,
            semester INT NOT NULL,
            subject_name VARCHAR(100) NOT NULL,
            credits INT DEFAULT 4,
            FOREIGN KEY (department_id) REFERENCES departments(id)
        )
    ''')
    
    # Marks table (updated)
    c.execute('''
        CREATE TABLE IF NOT EXISTS marks (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_name VARCHAR(100),
            student_email VARCHAR(100),
            subject VARCHAR(100),
            score INT,
            grade VARCHAR(100),
            semester VARCHAR(100),
            details VARCHAR(100),
            activity_type VARCHAR(100),
            date_added DATE
        )
    ''')
    
    def ensure_column(table, column_name, column_type):
        c.execute('SHOW COLUMNS FROM %s LIKE %%s' % table, (column_name,))
        if not c.fetchone():
            c.execute('ALTER TABLE %s ADD COLUMN %s %s' % (table, column_name, column_type))

    ensure_column('marks', 'student_id', 'VARCHAR(50)')
    ensure_column('marks', 'subject_id', 'INT')
    ensure_column('marks', 'year', 'INT')
    ensure_column('marks', 'department_id', 'INT')

    try:
        c.execute('''
            UPDATE marks m
            JOIN register r ON m.student_email = r.email
            SET m.student_id = r.student_id,
                m.department_id = r.department_id,
                m.year = r.year
        ''')
    except Exception:
        pass
    
    # Feedback table
    c.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(100) NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Register table (updated with department, year)
    c.execute('''
        CREATE TABLE IF NOT EXISTS register (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id VARCHAR(50) UNIQUE,
            full_name VARCHAR(100),
            email VARCHAR(100) UNIQUE,
            course VARCHAR(100),
            phone VARCHAR(15),
            password_hash VARCHAR(255),
            department_id INT,
            year INT,
            FOREIGN KEY (department_id) REFERENCES departments(id)
        )
    ''')
    
    # Admin table
    c.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE,
            password_hash VARCHAR(255),
            email VARCHAR(100)
        )
    ''')
    
    conn.commit()
    conn.close()

def get_db_connection():
    return pymysql.connect(**db_config)


def get_grade_points(grade):
    return GRADE_POINTS.get((grade or '').upper(), 0)


# Helper: map letter grades to grade points (adjust as needed)
GRADE_POINTS = {
    'A': 10,
    'B': 8,
    'C': 6,
    'D': 4,
    'F': 0
}

def create_default_admin():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM admin WHERE username = %s", ('admin',))
        admin_exists = cursor.fetchone()
        
        if not admin_exists:
            password_hash = generate_password_hash('admin123')
            cursor.execute('''
                INSERT INTO admin (username, password_hash, email)
                VALUES (%s, %s, %s)
            ''', ('admin', password_hash, 'admin@academic.com'))
            conn.commit()
            print("✓ Admin user created: username='admin', password='admin123'")
        else:
            print("✓ Admin user already exists")
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error creating admin: {e}")
# HOME ROUTES
@app.route('/')
def home_page():
    return render_template('home.html')

@app.route('/home')
def home():
    return redirect(url_for('home_page'))

@app.route('/contact')
def contact_page():
    return render_template('contact.html')

@app.route('/feature')
def feature_page():
    return render_template("features.html")

@app.route('/about')
def about_page():
    return render_template('about.html')

@app.route('/explore')
def academic_login():
    return render_template('explore.html')

# STUDENT ROUTES
@app.route('/dashboard')
def dashboard():
    if 'student_email' not in session:
        return redirect(url_for('forms'))

    user_details = None
    rankings = []
    student_marks = []
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        # Get student details
        cursor.execute("SELECT * FROM register WHERE email = %s", (session['student_email'],))
        user_details = cursor.fetchone()
        
        if user_details:
            # Get this student's marks
            cursor.execute('''
                SELECT subject, score, grade, semester, year, date_added
                FROM marks
                WHERE student_email = %s
                ORDER BY year DESC, semester DESC, date_added DESC
            ''', (session['student_email'],))
            student_marks = cursor.fetchall()
            
            # Get rankings for same department and year
            if user_details['department_id'] and user_details['year']:
                cursor.execute('''
                    SELECT student_email, student_name, AVG(score) as avg_score, COUNT(*) as total_marks
                    FROM marks
                    WHERE department_id = %s AND year = %s
                    GROUP BY student_email, student_name
                    ORDER BY avg_score DESC
                ''', (user_details['department_id'], user_details['year']))
                rankings = cursor.fetchall()
        
        cursor.close()
        conn.close()
    except Exception as e:
        print("Error fetching user details:", e)
        traceback.print_exc()

    return render_template('dashboard.html', user_details=user_details, student_marks=student_marks, rankings=rankings)

@app.route('/api/progress-data')
def progress_data():
    email = session.get('student_email')
    if not email:
        return jsonify({'error': 'No student selected'}), 400

    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('SELECT subject, score FROM marks WHERE student_email = %s', (email,))
        rows = c.fetchall()
        c.close()
        conn.close()

        if not rows:
            return jsonify({'labels': [], 'data': []})

        subjects = [row[0] for row in rows]
        scores = [row[1] for row in rows]

        return jsonify({'labels': subjects, 'data': scores})
    except Exception as e:
        print("Error fetching progress data:", e)
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/academic-login', methods=['GET', 'POST'])
def forms():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        try:
            conn = get_db_connection()
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            query = "SELECT * FROM register WHERE email = %s"
            cursor.execute(query, (email,))
            user = cursor.fetchone()
            cursor.close()
            conn.close()

            if user and check_password_hash(user['password_hash'], password):
                session['student_email'] = user['email']
                flash('Login successful!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password', 'error')
                return redirect(url_for('forms'))
        except Exception as e:
            print(f"Login error: {e}")
            flash('Internal server error. Please try again.', 'error')
            return redirect(url_for('forms'))

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register_student():
    departments = []
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT id, name FROM departments ORDER BY name")
        departments = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error fetching departments: {e}")
    
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        course = request.form.get('course')
        phone = request.form.get('phone')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        department_id = request.form.get('department_id')
        year = request.form.get('year')

        # Validate passwords
        if password != confirm_password:
            flash('❌ Passwords do not match!', 'error')
            return redirect(url_for('register_student'))

        if len(password) < 6:
            flash('❌ Password must be at least 6 characters long!', 'error')
            return redirect(url_for('register_student'))

        # Validate all required fields
        if not all([student_id, full_name, email, course, phone, department_id, year]):
            flash('❌ Please fill all required fields!', 'error')
            return redirect(url_for('register_student'))

        password_hash = generate_password_hash(password)

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO register (student_id, full_name, email, course, phone, password_hash, department_id, year)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ''', (student_id, full_name, email, course, phone, password_hash, department_id, year))
            conn.commit()
            cursor.close()
            conn.close()
            flash('✅ Registration successful! Please login.', 'success')
            return redirect(url_for('forms'))

        except pymysql.err.IntegrityError as dup:
            print("Duplicate entry:", dup)
            flash('❌ Student ID or Email already exists. Please use different credentials.', 'error')
            return redirect(url_for('register_student'))
        except Exception as e:
            print("Registration error:", e)
            traceback.print_exc()
            flash('❌ Registration failed. Please try again.', 'error')
            return redirect(url_for('register_student'))

    return render_template('explore.html', departments=departments)

@app.route('/submit-feedback', methods=['POST'])
def submit_feedback():
    name = request.form.get('name')
    email = request.form.get('email')
    message = request.form.get('message')

    if not name or not email or not message:
        flash('All fields are required.', 'error')
        return redirect(url_for('about_page'))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''INSERT INTO feedback (name, email, message) VALUES (%s, %s, %s)''',
            (name, email, message)
        )
        conn.commit()
        flash('Feedback submitted successfully!', 'success')
    except Exception as e:
        print(f"Feedback submission error: {str(e)}")
        flash(f'Error submitting feedback: {str(e)}', 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('about_page'))

# ADMIN ROUTES
@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        try:
            conn = get_db_connection()
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute("SELECT * FROM admin WHERE username = %s", (username,))
            admin = cursor.fetchone()
            cursor.close()
            conn.close()

            if admin and check_password_hash(admin['password_hash'], password):
                session['admin_id'] = admin['id']
                session['admin_username'] = admin['username']
                return redirect(url_for('admin_dashboard'))
            else:
                flash('Invalid admin credentials', 'error')
        except Exception as e:
            print(f"Admin login error: {e}")
            flash('Login failed', 'error')

    return render_template('admin_login.html')

@app.route('/admin-dashboard')
def admin_dashboard():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    students = []
    rank_groups = []
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        cursor.execute('''
            SELECT r.id, r.student_id, r.full_name, r.email, r.course, r.phone, r.department_id, r.year,
                   d.name AS department_name
            FROM register r
            LEFT JOIN departments d ON r.department_id = d.id
            ORDER BY r.full_name
        ''')
        students = cursor.fetchall()
        
        cursor.execute('''
            SELECT r.email AS student_email,
                   r.student_id,
                   r.full_name,
                   r.department_id,
                   r.year,
                   d.name AS department_name,
                   AVG(m.score) AS avg_score,
                   COUNT(m.score) AS total_marks
            FROM register r
            LEFT JOIN marks m ON m.student_email = r.email
            LEFT JOIN departments d ON r.department_id = d.id
            GROUP BY r.email, r.student_id, r.full_name, r.department_id, r.year, d.name
            ORDER BY d.name, r.year, avg_score DESC
        ''')
        all_rankings = cursor.fetchall()
        
        current_group = None
        for row in all_rankings:
            group_key = (row['department_name'] or 'No Department', row['year'])
            if current_group is None or current_group['department'] != group_key[0] or current_group['year'] != group_key[1]:
                current_group = {
                    'department': group_key[0],
                    'year': group_key[1],
                    'students': []
                }
                rank_groups.append(current_group)
            if len(current_group['students']) < 3:
                current_group['students'].append(row)
        
        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Admin dashboard error: {e}")
        traceback.print_exc()
        flash(f'Error loading dashboard: {str(e)}', 'error')
        return redirect(url_for('admin_login'))

    return render_template('admin_dashboard.html', students=students, rank_groups=rank_groups)


@app.route('/admin/student/<student_email>')
def admin_view_student(student_email):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    student = None
    marks = []
    totals = {'total_score': 0, 'count': 0, 'grade_points_sum': 0}
    rank = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        cursor.execute('''
            SELECT r.*, d.name AS department_name
            FROM register r
            LEFT JOIN departments d ON r.department_id = d.id
            WHERE r.email = %s
        ''', (student_email,))
        student = cursor.fetchone()

        cursor.execute('''
            SELECT m.subject, m.score, m.grade, m.semester, m.details, m.activity_type, m.date_added
            FROM marks m
            WHERE m.student_email = %s
            ORDER BY m.date_added DESC
        ''', (student_email,))
        marks = cursor.fetchall()

        for m in marks:
            score = m.get('score') or 0
            grade = (m.get('grade') or '').upper()
            totals['total_score'] += score
            totals['count'] += 1
            totals['grade_points_sum'] += get_grade_points(grade)

        if student and student.get('department_id') and student.get('year'):
            cursor.execute('''
                SELECT r.email, AVG(m.score) AS avg_score
                FROM register r
                LEFT JOIN marks m ON m.student_email = r.email
                WHERE r.department_id = %s AND r.year = %s
                GROUP BY r.email
                ORDER BY avg_score DESC
            ''', (student['department_id'], student['year']))
            department_ranks = cursor.fetchall()
            for idx, row in enumerate(department_ranks, start=1):
                if row['email'] == student_email:
                    rank = idx
                    break

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error fetching student marks: {e}")
        traceback.print_exc()

    average = (totals['total_score'] / totals['count']) if totals['count'] else 0
    cgpa = (totals['grade_points_sum'] / totals['count']) if totals['count'] else 0

    return render_template('admin_student_detail.html', student=student, student_email=student_email, marks=marks, average=average, cgpa=cgpa, totals=totals, rank=rank)


@app.route('/admin-rankings')
def admin_rankings():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    department_id = request.args.get('department_id')
    year = request.args.get('year')
    rank_groups = []
    departments = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT id, name FROM departments ORDER BY name")
        departments = cursor.fetchall()

        if department_id and year:
            params = [department_id, year]
            cursor.execute('''
                SELECT r.email AS student_email,
                       r.student_id,
                       r.full_name,
                       r.department_id,
                       r.year,
                       d.name AS department_name,
                       AVG(m.score) AS avg_score,
                       COUNT(m.score) AS total_marks
                FROM register r
                LEFT JOIN marks m ON m.student_email = r.email
                LEFT JOIN departments d ON r.department_id = d.id
                WHERE r.department_id = %s AND r.year = %s
                GROUP BY r.email, r.student_id, r.full_name, r.department_id, r.year, d.name
                ORDER BY avg_score DESC
            ''', tuple(params))
            rows = cursor.fetchall()

            if rows:
                current_group = {
                    'department': rows[0]['department_name'] or 'No Department',
                    'year': rows[0]['year'],
                    'students': rows[:3]
                }
                rank_groups = [current_group]

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error fetching rankings: {e}")
        traceback.print_exc()

    return render_template('admin_rankings.html', rank_groups=rank_groups, departments=departments, selected_department=department_id, selected_year=year)


@app.route('/download-marks/<student_email>')
def download_marks(student_email):
    # Allow if admin or owner student
    if 'admin_id' not in session and session.get('student_email') != student_email:
        flash('You are not authorized to download this student\'s marks.', 'error')
        return redirect(url_for('home_page'))

    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute('SELECT r.student_id, r.full_name, r.email FROM register r WHERE r.email = %s', (student_email,))
        student = cursor.fetchone()

        cursor.execute('''
            SELECT m.subject, m.score, m.grade, m.semester, m.details, m.activity_type, m.date_added
            FROM marks m
            WHERE m.student_email = %s
            ORDER BY m.date_added DESC
        ''', (student_email,))
        marks = cursor.fetchall()
        cursor.close()
        conn.close()

        if not REPORTLAB_AVAILABLE:
            flash('PDF generation library (reportlab) not installed on server.', 'error')
            return redirect(request.referrer or url_for('admin_dashboard'))

        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter

        p.setFont('Helvetica-Bold', 16)
        p.drawString(50, height - 50, 'Mark Statement')
        p.setFont('Helvetica', 12)
        p.drawString(50, height - 75, f"Student ID: {student['student_id'] if student else 'Unknown'}")
        p.drawString(300, height - 75, f"Email: {student_email}")
        y = height - 110

        p.setFont('Helvetica-Bold', 11)
        p.drawString(50, y, 'Subject')
        p.drawString(280, y, 'Score')
        p.drawString(340, y, 'Grade')
        p.drawString(410, y, 'Semester')
        y -= 20

        p.setFont('Helvetica', 10)
        for m in marks:
            if y < 80:
                p.showPage()
                y = height - 50
            p.drawString(50, y, str(m.get('subject') or ''))
            p.drawString(280, y, str(m.get('score') or ''))
            p.drawString(340, y, str(m.get('grade') or ''))
            p.drawString(410, y, str(m.get('semester') or ''))
            y -= 18

        p.showPage()
        p.save()
        buffer.seek(0)

        filename = f"marks_{student_email.replace('@', '_')}.pdf"
        return send_file(buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')

    except Exception as e:
        print(f"Error generating PDF: {e}")
        traceback.print_exc()
        flash('Failed to generate PDF.', 'error')
        return redirect(request.referrer or url_for('admin_dashboard'))

@app.route('/admin-add-marks', methods=['GET', 'POST'])
def admin_add_marks():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    departments = []
    students = []
    subjects = []

    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT id, name FROM departments ORDER BY name")
        departments = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error fetching departments: {e}")

    if request.method == 'POST':
        try:
            student_email = request.form.get('student_email')
            student_name = request.form.get('student_name')
            student_id = request.form.get('student_id')
            subject_id = request.form.get('subject_id')
            subject = request.form.get('subject')
            score = request.form.get('score')
            grade = request.form.get('grade')
            semester = request.form.get('semester')
            year = request.form.get('year')
            department_id = request.form.get('department_id')

            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO marks (student_email, student_name, student_id, subject_id, subject, score, grade, semester, year, department_id, date_added)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (student_email, student_name, student_id, subject_id, subject, score, grade, semester, year, department_id, datetime.now().date()))
            conn.commit()
            cursor.close()
            conn.close()
            flash('✅ Marks added successfully!', 'success')
            return redirect(url_for('admin_add_marks'))
        except Exception as e:
            print(f"Error adding marks: {e}")
            flash('❌ Failed to add marks', 'error')

    return render_template('admin_add_marks.html', departments=departments, students=students, subjects=subjects)

# API endpoint to get students by department and year
@app.route('/api/get-students')
def get_students():
    department_id = request.args.get('department_id')
    year = request.args.get('year')
    
    if not department_id or not year:
        return jsonify([])
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute('''
            SELECT id, email, full_name, student_id FROM register
            WHERE department_id = %s AND year = %s
            ORDER BY full_name
        ''', (department_id, year))
        students = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(students)
    except Exception as e:
        print(f"Error fetching students: {e}")
        return jsonify([])

# API endpoint to get subjects by department, year, semester
@app.route('/api/get-subjects')
def get_subjects():
    department_id = request.args.get('department_id')
    year = request.args.get('year')
    semester = request.args.get('semester')
    
    if not department_id or not year or not semester:
        return jsonify([])
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute('''
            SELECT id, subject_name, credits FROM subjects
            WHERE department_id = %s AND year = %s AND semester = %s
            ORDER BY subject_name
        ''', (department_id, year, semester))
        subjects = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(subjects)
    except Exception as e:
        print(f"Error fetching subjects: {e}")
        return jsonify([])

@app.route('/admin-manage-subjects', methods=['GET', 'POST'])
def admin_manage_subjects():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    departments = []
    subjects = []

    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT id, name FROM departments ORDER BY name")
        departments = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error fetching departments: {e}")

    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add_department':
            dept_name = request.form.get('dept_name')
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute('INSERT INTO departments (name) VALUES (%s)', (dept_name,))
                conn.commit()
                cursor.close()
                conn.close()
                flash(f'✅ Department "{dept_name}" added successfully!', 'success')
            except pymysql.err.IntegrityError:
                flash('❌ Department already exists!', 'error')
            except Exception as e:
                flash(f'❌ Error: {str(e)}', 'error')
            return redirect(url_for('admin_manage_subjects'))
        
        elif action == 'add_subject':
            dept_id = request.form.get('department_id')
            year = request.form.get('year')
            semester = request.form.get('semester')
            subject_name = request.form.get('subject_name')
            credits = request.form.get('credits', 4)
            
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO subjects (department_id, year, semester, subject_name, credits)
                    VALUES (%s, %s, %s, %s, %s)
                ''', (dept_id, year, semester, subject_name, credits))
                conn.commit()
                cursor.close()
                conn.close()
                flash(f'✅ Subject "{subject_name}" added successfully!', 'success')
            except Exception as e:
                flash(f'❌ Error: {str(e)}', 'error')
            return redirect(url_for('admin_manage_subjects'))

    # Get all subjects
    try:
        conn = get_db_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute('''
            SELECT s.id, s.subject_name, s.year, s.semester, s.credits, d.name as department
            FROM subjects s
            JOIN departments d ON s.department_id = d.id
            ORDER BY d.name, s.year, s.semester, s.subject_name
        ''')
        subjects = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error fetching subjects: {e}")

    return render_template('admin_manage_subjects.html', departments=departments, subjects=subjects)

@app.route('/admin-logout')
def admin_logout():
    session.clear()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('home_page'))

@app.route('/student-logout')
def student_logout():
    session.clear()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('home_page'))

if __name__ == '__main__':
    init_db()
    create_default_admin()
    app.run(debug=True)