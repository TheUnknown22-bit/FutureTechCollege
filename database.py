# database.py - SQL Server Database Operations with pyodbc
import pyodbc
from datetime import datetime
import hashlib

# Database connection configuration
def get_connection():
    """Create and return a database connection to SQL Server"""
    try:
        conn = pyodbc.connect(
            'DRIVER={ODBC Driver 17 for SQL Server};'
            'SERVER=localhost;'
            'DATABASE=FutureTechCollege;'
            'Trusted_Connection=yes;'
        )
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    """Initialize database tables if they don't exist"""
    conn = get_connection()
    if not conn:
        print("Failed to connect to database")
        return False
    
    cursor = conn.cursor()
    
    try:
        # Create learners table
        cursor.execute('''
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='learners' AND xtype='U')
            CREATE TABLE learners (
                learner_id INT IDENTITY(1,1) PRIMARY KEY,
                student_number CHAR(8) UNIQUE NOT NULL,
                full_name VARCHAR(100) NOT NULL,
                id_number VARCHAR(13) UNIQUE NOT NULL,
                date_of_birth DATE NOT NULL,
                gender VARCHAR(10) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                phone VARCHAR(15) NOT NULL,
                alternative_phone VARCHAR(15),
                address TEXT NOT NULL,
                city VARCHAR(50) NOT NULL,
                postal_code VARCHAR(10),
                emergency_contact_name VARCHAR(100),
                emergency_contact_phone VARCHAR(15),
                registration_date DATE NOT NULL,
                year_of_study INT NOT NULL,
                programme VARCHAR(100) NOT NULL,
                campus VARCHAR(50) NOT NULL,
                study_mode VARCHAR(50) NOT NULL,
                status VARCHAR(20) DEFAULT 'Active'
            )
        ''')
        
        # Create users table if it does not exist
        cursor.execute('''
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='users' AND xtype='U')
            CREATE TABLE users (
                user_id INT IDENTITY(1,1) PRIMARY KEY,
                learner_id INT UNIQUE NULL,
                username VARCHAR(50) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                security_question VARCHAR(200),
                security_answer VARCHAR(200),
                recovery_email VARCHAR(100),
                last_login DATETIME
            )
        ''')

        # Normalize existing users schema if the table was created under a previous version
        cursor.execute("SELECT name FROM sys.columns WHERE object_id = OBJECT_ID('dbo.users')")
        existing_columns = {row[0].lower() for row in cursor.fetchall()}

        # Rename old columns to current names if needed
        if 'id' in existing_columns and 'user_id' not in existing_columns:
            cursor.execute("EXEC sp_rename 'dbo.users.id', 'user_id', 'COLUMN'")
            existing_columns.add('user_id')
            existing_columns.discard('id')

        if 'password' in existing_columns and 'password_hash' not in existing_columns:
            cursor.execute("EXEC sp_rename 'dbo.users.password', 'password_hash', 'COLUMN'")
            existing_columns.add('password_hash')
            existing_columns.discard('password')

        # Add any missing columns expected by the current app
        if 'learner_id' not in existing_columns:
            cursor.execute('ALTER TABLE users ADD learner_id INT NULL')
            existing_columns.add('learner_id')

        if 'security_question' not in existing_columns:
            cursor.execute('ALTER TABLE users ADD security_question VARCHAR(200) NULL')
            existing_columns.add('security_question')

        if 'security_answer' not in existing_columns:
            cursor.execute('ALTER TABLE users ADD security_answer VARCHAR(200) NULL')
            existing_columns.add('security_answer')

        if 'recovery_email' not in existing_columns:
            cursor.execute('ALTER TABLE users ADD recovery_email VARCHAR(100) NULL')
            existing_columns.add('recovery_email')

        if 'last_login' not in existing_columns:
            cursor.execute('ALTER TABLE users ADD last_login DATETIME NULL')
            existing_columns.add('last_login')
        
        # Create courses table
        cursor.execute('''
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='courses' AND xtype='U')
            CREATE TABLE courses (
                course_id INT IDENTITY(1,1) PRIMARY KEY,
                course_code VARCHAR(10) UNIQUE NOT NULL,
                course_name VARCHAR(100) NOT NULL,
                credits INT NOT NULL,
                lecturer VARCHAR(100),
                schedule VARCHAR(100)
            )
        ''')
        
        # Create enrollments table
        cursor.execute('''
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='enrollments' AND xtype='U')
            CREATE TABLE enrollments (
                enrollment_id INT IDENTITY(1,1) PRIMARY KEY,
                learner_id INT NOT NULL,
                course_id INT NOT NULL,
                enrollment_date DATE NOT NULL,
                status VARCHAR(20) DEFAULT 'Enrolled',
                grade DECIMAL(5,2),
                FOREIGN KEY (learner_id) REFERENCES learners(learner_id) ON DELETE CASCADE,
                FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE,
                CONSTRAINT unique_enrollment UNIQUE (learner_id, course_id)
            )
        ''')
        
        # Insert sample courses if empty
        cursor.execute("SELECT COUNT(*) FROM courses")
        count = cursor.fetchone()[0]
        if count == 0:
            sample_courses = [
                ('PROG101', 'Programming Fundamentals', 15, 'Dr. S. Ndlovu', 'Mon/Wed 10:00 AM'),
                ('DB101', 'Database Design', 15, 'Prof. M. Patel', 'Tue/Thu 11:00 AM'),
                ('WEB101', 'Web Development', 15, 'Ms. T. Khumalo', 'Mon/Wed 2:00 PM'),
                ('SYS101', 'Systems Analysis', 15, 'Dr. R. Naidoo', 'Tue/Thu 1:00 PM'),
                ('NET101', 'Networking Basics', 15, 'Mr. J. Williams', 'Fri 9:00 AM')
            ]
            for course in sample_courses:
                cursor.execute('''
                    INSERT INTO courses (course_code, course_name, credits, lecturer, schedule)
                    VALUES (?, ?, ?, ?, ?)
                ''', course)
        
        conn.commit()
        print("Database initialized successfully!")
        return True
        
    except Exception as e:
        print(f"Database initialization error: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def generate_student_number():
    """Generate unique 8-digit student number"""
    conn = get_connection()
    if not conn:
        return '20240001'
    
    cursor = conn.cursor()
    cursor.execute("SELECT TOP 1 student_number FROM learners ORDER BY learner_id DESC")
    last = cursor.fetchone()
    conn.close()
    
    if last:
        try:
            last_num = int(last[0])
            new_num = last_num + 1
        except:
            new_num = 20240001
    else:
        new_num = 20240001
    
    return str(new_num)

def validate_sa_id(id_number):
    """Basic SA ID validation (13 digits)"""
    return id_number and len(id_number) == 13 and id_number.isdigit()

def register_learner(data):
    """Register a new learner in the database"""
    conn = get_connection()
    if not conn:
        return {'success': False, 'error': 'Database connection failed'}
    
    cursor = conn.cursor()
    
    try:
        # Generate student number
        student_number = generate_student_number()
        
        # Insert learner
        cursor.execute('''
            INSERT INTO learners (
                student_number, full_name, id_number, date_of_birth, gender,
                email, phone, alternative_phone, address, city, postal_code,
                emergency_contact_name, emergency_contact_phone, registration_date,
                year_of_study, programme, campus, study_mode, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            student_number,
            data['full_name'],
            data['id_number'],
            data['date_of_birth'],
            data['gender'],
            data['email'],
            data['phone'],
            data.get('alternative_phone', ''),
            data['address'],
            data['city'],
            data.get('postal_code', ''),
            data.get('emergency_contact_name', ''),
            data.get('emergency_contact_phone', ''),
            datetime.now().date(),
            int(data['year_of_study']),
            data['programme'],
            data['campus'],
            data['study_mode'],
            'Active'
        ))
        
        # Get the inserted learner_id
        cursor.execute("SELECT @@IDENTITY AS learner_id")
        identity_value = cursor.fetchone()[0]
        if identity_value is None:
            raise ValueError('Failed to retrieve learner_id after insert')
        learner_id = int(identity_value)
        
        # Insert user account
        password_hash = hash_password(data['password'])
        cursor.execute('''
            INSERT INTO users (learner_id, username, password_hash, recovery_email, security_question, security_answer)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            learner_id,
            data['username'],
            password_hash,
            data.get('recovery_email', data['email']),
            data.get('security_question', ''),
            data.get('security_answer', '')
        ))
        
        # Enroll in default courses (first 3 courses)
        cursor.execute("SELECT TOP 3 course_id FROM courses")
        courses = cursor.fetchall()
        for course in courses:
            cursor.execute('''
                INSERT INTO enrollments (learner_id, course_id, enrollment_date, status)
                VALUES (?, ?, ?, ?)
            ''', (learner_id, course[0], datetime.now().date(), 'Enrolled'))
        
        conn.commit()
        return {'success': True, 'student_number': student_number, 'learner_id': learner_id}
        
    except Exception as e:
        conn.rollback()
        return {'success': False, 'error': str(e)}
    finally:
        conn.close()

def authenticate_user(username, password):
    """Authenticate user and return learner info"""
    conn = get_connection()
    if not conn:
        return None
    
    cursor = conn.cursor()
    password_hash = hash_password(password)
    
    cursor.execute('''
        SELECT u.user_id, u.learner_id,
               l.student_number, l.full_name, l.email, l.year_of_study, l.programme
        FROM users u
        JOIN learners l ON u.learner_id = l.learner_id
        WHERE u.username = ? AND u.password_hash = ?
    ''', (username, password_hash))
    
    user = cursor.fetchone()
    
    if user:
        # Update last login
        cursor.execute('''
            UPDATE users SET last_login = ? WHERE user_id = ?
        ''', (datetime.now(), user[0]))
        conn.commit()
        
        result = {
            'user_id': user[0],
            'learner_id': user[1],
            'student_number': user[2],
            'full_name': user[3],
            'email': user[4],
            'year_of_study': user[5],
            'programme': user[6]
        }
        conn.close()
        return result
    
    conn.close()
    return None

def get_learner_courses(learner_id):
    """Get all courses for a learner"""
    conn = get_connection()
    if not conn:
        return []
    
    cursor = conn.cursor()
    cursor.execute('''
        SELECT c.course_code, c.course_name, c.credits, c.lecturer, c.schedule,
               e.status, e.grade, e.enrollment_id
        FROM enrollments e
        JOIN courses c ON e.course_id = c.course_id
        WHERE e.learner_id = ?
    ''', (learner_id,))
    
    courses = cursor.fetchall()
    conn.close()
    
    result = []
    for course in courses:
        result.append({
            'course_code': course[0],
            'course_name': course[1],
            'credits': course[2],
            'lecturer': course[3],
            'schedule': course[4],
            'status': course[5],
            'grade': course[6],
            'enrollment_id': course[7]
        })
    
    return result

def get_enrolled_courses_count(learner_id):
    """Get count of enrolled courses"""
    conn = get_connection()
    if not conn:
        return 0
    
    cursor = conn.cursor()
    cursor.execute('''
        SELECT COUNT(*) FROM enrollments 
        WHERE learner_id = ? AND status = 'Enrolled'
    ''', (learner_id,))
    
    count = cursor.fetchone()[0]
    conn.close()
    return count

def check_username_exists(username):
    """Check if username already exists"""
    conn = get_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM users WHERE username = ?", (username,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def check_email_exists(email):
    """Check if email already exists"""
    conn = get_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM learners WHERE email = ?", (email,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def get_learner_by_id(learner_id):
    """Get learner details by ID"""
    conn = get_connection()
    if not conn:
        return None
    
    cursor = conn.cursor()
    cursor.execute('''
        SELECT learner_id, student_number, full_name, id_number, date_of_birth, 
               gender, email, phone, alternative_phone, address, city, postal_code,
               emergency_contact_name, emergency_contact_phone, registration_date,
               year_of_study, programme, campus, study_mode, status
        FROM learners WHERE learner_id = ?
    ''', (learner_id,))
    
    learner = cursor.fetchone()
    conn.close()
    
    if learner:
        return {
            'learner_id': learner[0],
            'student_number': learner[1],
            'full_name': learner[2],
            'id_number': learner[3],
            'date_of_birth': learner[4],
            'gender': learner[5],
            'email': learner[6],
            'phone': learner[7],
            'alternative_phone': learner[8],
            'address': learner[9],
            'city': learner[10],
            'postal_code': learner[11],
            'emergency_contact_name': learner[12],
            'emergency_contact_phone': learner[13],
            'registration_date': learner[14],
            'year_of_study': learner[15],
            'programme': learner[16],
            'campus': learner[17],
            'study_mode': learner[18],
            'status': learner[19]
        }
    return None

# Initialize database when module loads
init_db()