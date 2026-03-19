from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'student-management-secret-key-2024-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///school.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='student')  # 'admin' or 'student'
    is_active = db.Column(db.Boolean, default=True)

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), unique=True, nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    grade = db.Column(db.String(10))
    department = db.Column(db.String(50))
    address = db.Column(db.Text)
    enrollment_date = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required!', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password) and user.is_active:
            login_user(user)
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('student_dashboard'))
        flash('Invalid credentials!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('login'))

# Admin Routes
@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    total_students = Student.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    return render_template('admin_dashboard.html', 
                         total_students=total_students, 
                         active_users=active_users)

@app.route('/admin/students')
@login_required
@admin_required
def admin_students():
    students = Student.query.order_by(Student.enrollment_date.desc()).all()
    return render_template('admin_students.html', students=students)

@app.route('/admin/add_student', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_add_student():
    if request.method == 'POST':
        student_id = request.form['student_id']
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        email = request.form['email']
        phone = request.form.get('phone', '')
        grade = request.form['grade']
        department = request.form['department']
        address = request.form.get('address', '')
        
        # Check for duplicates
        if Student.query.filter_by(student_id=student_id).first():
            flash('Student ID already exists!', 'danger')
            return render_template('admin_add_student.html')
        
        if Student.query.filter_by(email=email).first():
            flash('Email already registered!', 'danger')
            return render_template('admin_add_student.html')
        
        student = Student(
            student_id=student_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            grade=grade,
            department=department,
            address=address
        )
        db.session.add(student)
        db.session.commit()
        flash('Student added successfully! 🎉', 'success')
        return redirect(url_for('admin_students'))
    
    return render_template('admin_add_student.html')

@app.route('/admin/delete_student/<int:student_id>')
@login_required
@admin_required
def admin_delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    db.session.delete(student)
    db.session.commit()
    flash('Student deleted successfully! ✅', 'success')
    return redirect(url_for('admin_students'))

@app.route('/admin/edit_student/<int:student_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_student(student_id):
    student = Student.query.get_or_404(student_id)
    
    if request.method == 'POST':
        student.first_name = request.form['first_name']
        student.last_name = request.form['last_name']
        student.email = request.form['email']
        student.phone = request.form.get('phone', '')
        student.grade = request.form['grade']
        student.department = request.form['department']
        student.address = request.form.get('address', '')
        
        db.session.commit()
        flash('Student updated successfully! ✨', 'success')
        return redirect(url_for('admin_students'))
    
    return render_template('admin_edit_student.html', student=student)

# Student Routes
@app.route('/student/dashboard')
@login_required
def student_dashboard():
    if current_user.role != 'student':
        flash('Access denied! Admin only.', 'danger')
        return redirect(url_for('login'))
    
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        flash('No student profile found. Contact admin.', 'warning')
        return redirect(url_for('login'))
    
    return render_template('student_dashboard.html', student=student)

@app.route('/student/profile')
@login_required
def student_profile():
    if current_user.role != 'student':
        flash('Access denied! Student only.', 'danger')
        return redirect(url_for('login'))
    
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        flash('No student profile found.', 'warning')
        return redirect(url_for('login'))
    
    return render_template('student_profile.html', student=student)

@app.route('/api/students')
@login_required
@admin_required
def api_students():
    students = Student.query.all()
    return jsonify([{
        'id': s.id,
        'student_id': s.student_id,
        'name': f"{s.first_name} {s.last_name}",
        'email': s.email,
        'grade': s.grade,
        'department': s.department
    } for s in students])

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create default admin account
        if not User.query.filter_by(username='admin').first():
            admin_user = User(
                username='admin',
                password=generate_password_hash('admin123', method='pbkdf2:sha256'),
                role='admin'
            )
            db.session.add(admin_user)
            db.session.commit()
            print("✅ Default admin created: username='admin', password='admin123'")
    
    print("🚀 Starting Student Management System...")
    print("📱 Login: http://127.0.0.1:5000")
    print("👤 Admin: admin / admin123")
    app.run(debug=True, host='127.0.0.1', port=5000)