# app.py - Main Flask Application for Learner Management System
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import *
import re
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-super-secret-key-change-this-in-production-2026'

@app.route('/')
def home():
    """Redirect to login page"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page and authentication"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('login.html')
        
        user = authenticate_user(username, password)
        
        if user:
            session['user_id'] = user['user_id']
            session['learner_id'] = user['learner_id']
            session['full_name'] = user['full_name']
            session['student_number'] = user['student_number']
            session['programme'] = user['programme']
            session['email'] = user['email']
            session['year_of_study'] = user['year_of_study']
            
            flash(f'Welcome back, {user["full_name"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password. Please try again.', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registration page and new learner creation"""
    if request.method == 'POST':
        form_data = {
            'full_name': request.form.get('full_name', ''),
            'id_number': request.form.get('id_number', ''),
            'date_of_birth': request.form.get('dob', ''),
            'gender': request.form.get('gender', ''),
            'email': request.form.get('email', ''),
            'phone': request.form.get('phone', ''),
            'alternative_phone': request.form.get('alt_phone', ''),
            'address': request.form.get('address', ''),
            'city': request.form.get('city', ''),
            'postal_code': request.form.get('postal_code', ''),
            'emergency_contact_name': request.form.get('emergency_name', ''),
            'emergency_contact_phone': request.form.get('emergency_phone', ''),
            'programme': request.form.get('programme', ''),
            'year_of_study': request.form.get('year_of_study', ''),
            'campus': request.form.get('campus', ''),
            'study_mode': request.form.get('study_mode', ''),
            'username': request.form.get('username', ''),
            'password': request.form.get('password', ''),
            'confirm_password': request.form.get('confirm_password', ''),
            'recovery_email': request.form.get('recovery_email', ''),
            'security_question': request.form.get('security_question', ''),
            'security_answer': request.form.get('security_answer', '')
        }
        
        errors = []
        
        if not form_data['full_name']:
            errors.append("Full name is required.")
        
        if not validate_sa_id(form_data['id_number']):
            errors.append("Invalid South African ID number (must be 13 digits).")
        
        if not form_data['email'] or '@' not in form_data['email']:
            errors.append("Valid email address is required.")
        
        if not form_data['phone']:
            errors.append("Contact number is required.")
        
        if not form_data['address']:
            errors.append("Address is required.")
        
        if not form_data['city']:
            errors.append("City is required.")
        
        if not form_data['programme']:
            errors.append("Programme selection is required.")
        
        if not form_data['year_of_study']:
            errors.append("Year of study is required.")
        
        if len(form_data['username']) < 5:
            errors.append("Username must be at least 5 characters.")
        
        if len(form_data['password']) < 6:
            errors.append("Password must be at least 6 characters.")
        
        if form_data['password'] != form_data['confirm_password']:
            errors.append("Passwords do not match.")
        
        if check_username_exists(form_data['username']):
            errors.append("Username already taken. Please choose another.")
        
        if check_email_exists(form_data['email']):
            errors.append("Email already registered.")
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('register.html', form_data=form_data)
        
        result = register_learner(form_data)
        
        if result['success']:
            flash(f'Registration successful! Your student number is: {result["student_number"]}', 'success')
            return redirect(url_for('login'))
        else:
            flash(f'Registration failed: {result["error"]}', 'error')
            return render_template('register.html', form_data=form_data)
    
    return render_template('register.html', form_data={})

@app.route('/dashboard')
def dashboard():
    """Main dashboard page"""
    if 'user_id' not in session:
        flash('Please login to access the dashboard.', 'warning')
        return redirect(url_for('login'))
    
    enrolled_courses = get_learner_courses(session['learner_id'])
    course_count = get_enrolled_courses_count(session['learner_id'])
    
    deadlines = [
        {'date': 'Apr 15', 'title': 'Programming Assignment 1', 'weight': '15%', 'urgent': True},
        {'date': 'Apr 20', 'title': 'Database Design Quiz', 'weight': '10%', 'urgent': False},
        {'date': 'Apr 25', 'title': 'Web Development Project Proposal', 'weight': '5%', 'urgent': False},
        {'date': 'Apr 30', 'title': 'Mid-Semester Examinations Begin', 'weight': '', 'urgent': False}
    ]
    
    results = [
        {'course': 'PROG101 - Quiz 1', 'score': 85, 'grade': 'A-'},
        {'course': 'DB101 - Practical 1', 'score': 78, 'grade': 'B+'},
        {'course': 'WEB101 - HTML/CSS Test', 'score': 68, 'grade': 'C+'},
        {'course': 'SYS101 - Assignment 1', 'score': 82, 'grade': 'B+'}
    ]
    
    announcements = [
        {'title': 'Library Extended Hours', 'message': 'The library will be open until 10 PM during exam period.', 'time': '2 hours ago'},
        {'title': 'Guest Lecture: AI in Industry', 'message': 'Join us on April 18th for a special guest lecture.', 'time': 'Yesterday'},
        {'title': 'Career Fair 2026', 'message': 'Register now for the annual Career Fair on May 5th.', 'time': '2 days ago'}
    ]
    
    gpa = 3.8
    credits_earned = 45
    total_credits = 120
    attendance_rate = 92
    
    return render_template('dashboard.html',
                         full_name=session.get('full_name'),
                         student_number=session.get('student_number'),
                         programme=session.get('programme'),
                         enrolled_courses=enrolled_courses,
                         deadlines=deadlines,
                         results=results,
                         announcements=announcements,
                         course_count=course_count,
                         gpa=gpa,
                         credits_earned=credits_earned,
                         total_credits=total_credits,
                         attendance_rate=attendance_rate,
                         datetime=datetime)

@app.route('/logout')
def logout():
    """Logout user and clear session"""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/profile')
def profile():
    """View learner profile"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    learner = get_learner_by_id(session['learner_id'])
    
    if learner:
        return render_template('profile.html', learner=learner)
    
    flash('Learner not found.', 'error')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)