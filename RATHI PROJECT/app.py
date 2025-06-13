from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash, check_password_hash
import pymysql

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Digidara1000',
    'database': 'academic_tracker_db'
}

def init_db():
    conn = pymysql.connect(**db_config)
    c = conn.cursor()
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
    c.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(100) NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS register (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id VARCHAR(50) UNIQUE,
            full_name VARCHAR(100),
            email VARCHAR(100) UNIQUE,
            course VARCHAR(100),
            phone VARCHAR(15),
            password_hash VARCHAR(255)
        )
    ''')
    conn.commit()
    conn.close()

def get_db_connection():
    return pymysql.connect(**db_config)

@app.route('/')
def home_page():
    return render_template('home.html')

@app.route('/contact')
def contact_page():
    return render_template('contact.html')

@app.route('/feature')
def feature_page():
    return render_template("features.html")

@app.route('/about')
def about_page():
    return render_template('about.html')

@app.route('/home2')
def home():
    return redirect(url_for('register_form'))

@app.route('/explore')
def academic_login():
    return render_template('explore.html')

@app.route('/dashboard')
def dashboard():
    if 'student_email' not in session:
        return redirect(url_for('register_form'))

    user_details = None
    try:
        conn = get_db_connection()
        dictionary=True
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        cursor.execute("SELECT * FROM register WHERE email = %s", (session['student_email'],))
        user_details = cursor.fetchone()
        cursor.close()
        conn.close()
    except Exception as e:
        print("Error fetching user details:", e)

    return render_template('dashboard.html', user_details=user_details)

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

        return jsonify({
            'labels': subjects,
            'data': scores
        })
    except Exception as e:
        print("Error fetching progress data:", e)
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/register_form', methods=['GET', 'POST'])
def register_form():
    if 'student_email' not in session:
        return redirect(url_for('forms'))

    if request.method == 'POST':
        try:
            student_name = request.form['student_name']
            student_email = request.form['student_email']
            semester = request.form['semester']
            subject = request.form['subject']
            score = request.form['score']
            grade = request.form['grade']
            activity_type = request.form['activity_type']
            details = request.form['details']

            conn = get_db_connection()
            cursor = conn.cursor()
            insert = """
                INSERT INTO marks (student_name, student_email, subject, score, semester, activity_type, grade, details)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (student_name, student_email, subject, score, semester, activity_type, grade, details)
            cursor.execute(insert, values)
            conn.commit()
            cursor.close()
            conn.close()

            session['student_email'] = student_email
            return redirect(url_for('dashboard'))

        except Exception as e:
            print("Error inserting data:", e)
            flash('Failed to submit progress. Please try again.', 'error')
            return redirect(url_for('register_form'))
    
    return render_template('register.html')

@app.route('/academic-login', methods=['GET', 'POST'])
def forms():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        try:
            conn = get_db_connection()
            dictionary=True
            cursor = conn.cursor(pymysql.cursors.DictCursor)

            query = "SELECT * FROM register WHERE email = %s"
            cursor.execute(query, (email,))
            user = cursor.fetchone()
            cursor.close()
            conn.close()

            if user and check_password_hash(user['password_hash'], password):
                session['student_email'] = user['email']
                return redirect(url_for('register_form'))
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
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        course = request.form.get('course')
        phone = request.form.get('phone')
        password = request.form.get('password')

        password_hash = generate_password_hash(password)

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO register (student_id, full_name, email, course, phone, password_hash)
                VALUES (%s, %s, %s, %s, %s, %s)
            ''', (student_id, full_name, email, course, phone, password_hash))
            conn.commit()
            cursor.close()
            conn.close()
            flash('Registration successful! ')
            return redirect(url_for('register_form'))

        except pymysql.err.IntegrityError as dup:
            print("Duplicate entry:", dup)
            flash('Student ID or Email already exists.', 'error')
            return redirect(url_for('register_student'))
        except Exception as e:
            print("Registration error:", e)
            flash('Registration failed. Please try again.', 'error')
            return redirect(url_for('register_student'))

    return render_template('explore.html')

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
        print(f"Feedback submission error: {str(e)}")  # Detailed error logging
        flash(f'Error submitting feedback: {str(e)}', 'error')  # Show detailed error to user
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('about_page'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)