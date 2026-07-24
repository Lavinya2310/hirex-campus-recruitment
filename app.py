from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, StudentProfile, CompanyProfile, PlacementDrive, Application
from config import Config
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from collections import defaultdict

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ----------------------- INITIAL SETUP --------------------------
basedir = os.path.abspath(os.path.dirname(__file__))

with app.app_context():
    
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(basedir, 'instance'), exist_ok=True)
    
    db.create_all()
    
    if not User.query.filter_by(role='admin').first():
        admin = User(username='Lavinya', email='lavinya@hirex.com', role='admin', approved=True, active=True)
        admin.set_password('Lavinya123')
        db.session.add(admin)
        db.session.commit()
        print("Default Admin created → Username: Lavinya | Password: Lavinya123")

# ___________________________ ROUTES ___________________________
@app.route('/')
def index():
    return render_template('index.html')

# --------------------- AUTHORIZATION ---------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.check_password(request.form['password']) and user.approved and user.is_active:
            login_user(user)
            flash('Login successful!', 'success')
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'company':
                return redirect(url_for('company_dashboard'))
            elif user.role == 'student':
                return redirect(url_for('student_dashboard'))
        flash('Invalid credentials or account not approved/blacklisted.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/register/student', methods=['GET', 'POST'])
def register_student():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        roll_number = request.form['roll_number']

        # Check for existing username or email
        if User.query.filter_by(username=username).first():
            flash('Username already exists. Please choose a different username.', 'danger')
            return redirect(url_for('register_student'))

        if User.query.filter_by(email=email).first():
            flash('Email already exists. Please use a different email.', 'danger')
            return redirect(url_for('register_student'))

        # Check for duplicate roll number (Most Important Fix)
        if StudentProfile.query.filter_by(roll_number=roll_number).first():
            flash('A student with this Roll Number already exists. Please use a different Roll Number.', 'danger')
            return redirect(url_for('register_student'))

        # Create User
        user = User(
            username=username,
            email=email,
            role='student',
            approved=True,
            active=True
        )
        user.set_password(request.form['password'])
        db.session.add(user)
        db.session.commit()

        # Create Student Profile
        try:
            profile = StudentProfile(
                user_id=user.id,
                full_name=request.form['full_name'],
                roll_number=roll_number,
                branch=request.form.get('branch'),
                cgpa=float(request.form.get('cgpa')) if request.form.get('cgpa') else None,
                contact_number=request.form.get('contact_number')
            )
            db.session.add(profile)
            db.session.commit()

            flash('Student registered successfully!', 'success')
            return redirect(url_for('login'))

        except Exception as e:
            db.session.rollback()
            flash('An error occurred during registration. Please try again.', 'danger')
            return redirect(url_for('register_student'))

    return render_template('register_student.html')

@app.route('/register/company', methods=['GET', 'POST'])
def register_company():
    if request.method == 'POST':
        if User.query.filter_by(username=request.form['username']).first() or \
           User.query.filter_by(email=request.form['email']).first():
            flash('Username or email already exists.', 'danger')
            return redirect(url_for('register_company'))

        user = User(username=request.form['username'], email=request.form['email'],
                    role='company', approved=False, active=True)
        user.set_password(request.form['password'])
        db.session.add(user)
        db.session.commit()

        profile = CompanyProfile(
            user_id=user.id,
            company_name=request.form['company_name'],
            hr_name=request.form.get('hr_name'),
            hr_contact=request.form.get('hr_contact'),
            website=request.form.get('website')
        )
        db.session.add(profile)
        db.session.commit()
        flash('Company registration submitted. Waiting for admin approval.', 'info')
        return redirect(url_for('login'))
    return render_template('register_company.html')

# --------------------- ADMIN ROUTES ---------------------
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin': return redirect(url_for('index'))
    total_students = StudentProfile.query.count()
    total_companies = CompanyProfile.query.join(User).filter(User.approved == True).count()
    total_drives = PlacementDrive.query.count()
    total_applications = Application.query.count()

    # Add these lines for charts
    from collections import defaultdict
    status_count = defaultdict(int)
    for app in Application.query.all():
        status_count[app.status] += 1

    company_drives = defaultdict(int)
    company_names = []
    for drive in PlacementDrive.query.all():
        company_drives[drive.company.company_name] += 1

    company_names = list(company_drives.keys())
    drive_counts = list(company_drives.values())

    return render_template('admin_dashboard.html',
                           total_students=total_students,
                           total_companies=total_companies,
                           total_drives=total_drives,
                           total_applications=total_applications,
                           applied_count=status_count['Applied'],
                           shortlisted_count=status_count['Shortlisted'],
                           selected_count=status_count['Selected'],
                           rejected_count=status_count['Rejected'],
                           company_names=company_names,
                           drive_counts=drive_counts)

@app.route('/admin/companies')
@login_required
def admin_companies():
    if current_user.role != 'admin': return redirect(url_for('index'))
    pending = CompanyProfile.query.join(User).filter(User.approved == False).all()
    approved = CompanyProfile.query.join(User).filter(User.approved == True).all()
    return render_template('admin_companies.html', pending=pending, approved=approved)

@app.route('/admin/approve_company/<int:company_id>', methods=['POST'])
@login_required
def approve_company(company_id):
    if current_user.role != 'admin':
        return redirect(url_for('index'))
    
    comp = CompanyProfile.query.get_or_404(company_id)
    user = comp.user
    
    user.approved = True
    user.active = True          # ← Important: Restore active status
    user.blacklisted = False    # Also remove blacklist if any
    
    db.session.commit()
    flash(f'Company "{comp.company_name}" has been approved successfully.', 'success')
    return redirect(url_for('admin_companies'))


@app.route('/admin/reject_company/<int:company_id>', methods=['POST'])
@login_required
def reject_company(company_id):
    if current_user.role != 'admin':
        return redirect(url_for('index'))
    
    comp = CompanyProfile.query.get_or_404(company_id)
    user = comp.user
    
    user.approved = False
    user.active = False         # Deactivate on rejection
    # Do NOT delete the user, just deactivate
    
    db.session.commit()
    flash(f'Company "{comp.company_name}" has been rejected.', 'danger')
    return redirect(url_for('admin_companies'))

@app.route('/admin/drives')
@login_required
def admin_drives():
    if current_user.role != 'admin': return redirect(url_for('index'))
    pending = PlacementDrive.query.filter_by(status='Pending').all()
    others = PlacementDrive.query.filter(PlacementDrive.status != 'Pending').all()
    return render_template('admin_drives.html', pending=pending, others=others)

@app.route('/admin/approve_drive/<int:drive_id>', methods=['POST'])
@login_required
def approve_drive(drive_id):
    if current_user.role != 'admin': return redirect(url_for('index'))
    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = 'Approved'
    db.session.commit()
    flash('Drive approved.', 'success')
    return redirect(url_for('admin_drives'))

@app.route('/admin/reject_drive/<int:drive_id>', methods=['POST'])
@login_required
def reject_drive(drive_id):
    if current_user.role != 'admin': return redirect(url_for('index'))
    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = 'Rejected'
    db.session.commit()
    flash('Drive rejected.', 'danger')
    return redirect(url_for('admin_drives'))

@app.route('/admin/students')
@login_required
def admin_students():
    if current_user.role != 'admin': return redirect(url_for('index'))
    students = StudentProfile.query.all()
    return render_template('admin_students.html', students=students)

@app.route('/admin/blacklist_student/<int:sid>', methods=['POST'])
@login_required
def blacklist_student(sid):
    if current_user.role != 'admin': return redirect(url_for('index'))
    profile = StudentProfile.query.get_or_404(sid)
    profile.user.blacklisted = not profile.user.blacklisted
    db.session.commit()
    flash('Student blacklist status updated.', 'warning')
    return redirect(url_for('admin_students'))

@app.route('/admin/blacklist_company/<int:cid>', methods=['POST'])
@login_required
def blacklist_company(cid):
    if current_user.role != 'admin': return redirect(url_for('index'))
    profile = CompanyProfile.query.get_or_404(cid)
    profile.user.blacklisted = not profile.user.blacklisted
    db.session.commit()
    flash('Company blacklist status updated.', 'warning')
    return redirect(url_for('admin_companies'))

@app.route('/admin/search')
@login_required
def admin_search():
    if current_user.role != 'admin': return redirect(url_for('index'))
    q = request.args.get('q', '')
    students = []
    companies = []
    if q:
        students = StudentProfile.query.filter(
            (StudentProfile.full_name.ilike(f'%{q}%')) |
            (StudentProfile.roll_number.ilike(f'%{q}%'))
        ).all()
        companies = CompanyProfile.query.filter(CompanyProfile.company_name.ilike(f'%{q}%')).all()
    return render_template('admin_search.html', students=students, companies=companies, query=q)

@app.route('/admin/reset_password/<int:user_id>', methods=['GET', 'POST'])
@login_required
def admin_reset_password(user_id):
    if current_user.role != 'admin':
        return redirect(url_for('index'))
    
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        new_password = request.form['new_password']
        if len(new_password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
        else:
            user.set_password(new_password)
            db.session.commit()
            flash(f'Password for {user.username} has been reset successfully!', 'success')
            return redirect(url_for('admin_students'))
    
    return render_template('admin_reset_password.html', user=user)

@app.route('/admin/reset_company_password/<int:user_id>', methods=['GET', 'POST'])
@login_required
def admin_reset_company_password(user_id):
    if current_user.role != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    user = User.query.get_or_404(user_id)
    
    # Ensure it's a company account
    if user.role != 'company':
        flash('This is not a company account.', 'danger')
        return redirect(url_for('admin_companies'))
    
    if request.method == 'POST':
        new_password = request.form['new_password']
        if len(new_password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
        else:
            user.set_password(new_password)
            db.session.commit()
            flash(f'Password for company "{user.username}" has been reset successfully!', 'success')
            return redirect(url_for('admin_companies'))
    
    return render_template('admin_reset_password.html', user=user, is_company=True)

@app.route('/admin/student_resume/<int:student_id>')
@login_required
def admin_view_student_resume(student_id):
    if current_user.role != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    student = StudentProfile.query.get_or_404(student_id)
    if not student.resume_path:
        flash('This student has not uploaded a resume.', 'warning')
        return redirect(url_for('admin_students'))
    return redirect(url_for('view_resume', filename=student.resume_path.split('/')[-1]))

# --------------------- COMPANY ROUTES ---------------------
@app.route('/company/dashboard')
@login_required
def company_dashboard():
    if current_user.role != 'company' or not current_user.approved: 
        return redirect(url_for('index'))
    
    profile = current_user.company_profile
    drives = profile.drives
    total_applicants = sum(len(d.applications) for d in drives)

    # Chart data
    drive_titles = [d.title for d in drives]
    applicant_counts = [len(d.applications) for d in drives]

    return render_template('company_dashboard.html', 
                           profile=profile, 
                           drives=drives, 
                           total_applicants=total_applicants,
                           drive_titles=drive_titles,
                           applicant_counts=applicant_counts)

@app.route('/company/profile', methods=['GET', 'POST'])
@login_required
def company_profile():
    if current_user.role != 'company': return redirect(url_for('index'))
    profile = current_user.company_profile
    if request.method == 'POST':
        profile.hr_name = request.form.get('hr_name')
        profile.hr_contact = request.form.get('hr_contact')
        profile.website = request.form.get('website')
        db.session.commit()
        flash('Profile updated successfully.', 'success')
    return render_template('company_profile.html', profile=profile)

@app.route('/company/drives')
@login_required
def company_drives():
    if current_user.role != 'company' or not current_user.approved: return redirect(url_for('index'))
    drives = current_user.company_profile.drives
    return render_template('company_drives.html', drives=drives)

@app.route('/company/create_drive', methods=['GET', 'POST'])
@login_required
def create_drive():
    if current_user.role != 'company' or not current_user.approved: return redirect(url_for('index'))
    if request.method == 'POST':
        drive = PlacementDrive(
            company_id=current_user.company_profile.id,
            title=request.form['title'],
            description=request.form['description'],
            eligibility_criteria=request.form['eligibility'],
            deadline=datetime.strptime(request.form['deadline'], '%Y-%m-%d'),
            status='Pending'
        )
        db.session.add(drive)
        db.session.commit()
        flash('Placement drive created and sent for admin approval.', 'success')
        return redirect(url_for('company_drives'))
    return render_template('company_create_drive.html')

@app.route('/company/applications/<int:drive_id>')
@login_required
def company_applications(drive_id):
    if current_user.role != 'company' or not current_user.approved: return redirect(url_for('index'))
    drive = PlacementDrive.query.get_or_404(drive_id)
    if drive.company_id != current_user.company_profile.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('company_drives'))
    return render_template('company_applications.html', drive=drive, applications=drive.applications)

@app.route('/company/update_application/<int:app_id>', methods=['POST'])
@login_required
def update_application(app_id):
    if current_user.role != 'company' or not current_user.approved: return redirect(url_for('index'))
    app = Application.query.get_or_404(app_id)
    if app.drive.company_id != current_user.company_profile.id: return redirect(url_for('index'))
    app.status = request.form['status']
    db.session.commit()
    flash('Application status updated.', 'success')
    return redirect(url_for('company_applications', drive_id=app.drive_id))

@app.route('/company/student_resume/<int:student_id>')
@login_required
def company_view_student_resume(student_id):
    if current_user.role != 'company' or not current_user.approved:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    student = StudentProfile.query.get_or_404(student_id)
    if not student.resume_path:
        flash('This student has not uploaded a resume.', 'warning')
        return redirect(url_for('company_applications', drive_id=request.args.get('drive_id', 0)))
    return redirect(url_for('view_resume', filename=student.resume_path.split('/')[-1]))

# --------------------- STUDENT ROUTES ---------------------
@app.route('/student/dashboard')
@login_required
def student_dashboard():
    if current_user.role != 'student': 
        return redirect(url_for('index'))
    
    profile = current_user.student_profile
    all_approved_drives = PlacementDrive.query.filter_by(status='Approved').all()
    
    applied_drive_ids = [app.drive_id for app in profile.applications]
    
    available_drives = [drive for drive in all_approved_drives if drive.id not in applied_drive_ids]
    applied_drives = [app for app in profile.applications]

    # Chart data
    status_count = defaultdict(int)
    for app in profile.applications:
        status_count[app.status] += 1

    student_status_labels = list(status_count.keys()) or ['No Applications']
    student_status_values = list(status_count.values()) or [0]

    return render_template('student_dashboard.html', 
                           profile=profile, 
                           available_drives=available_drives,
                           applied_drives=applied_drives,
                           student_status_labels=student_status_labels,
                           student_status_values=student_status_values)

@app.route('/student/profile', methods=['GET', 'POST'])
@login_required
def student_profile():
    if current_user.role != 'student': return redirect(url_for('index'))
    profile = current_user.student_profile
    if request.method == 'POST':
        profile.full_name = request.form.get('full_name')
        profile.branch = request.form.get('branch')
        if request.form.get('cgpa'):
            profile.cgpa = float(request.form.get('cgpa'))
        profile.contact_number = request.form.get('contact_number')
        db.session.commit()
        flash('Profile updated successfully.', 'success')
    return render_template('student_profile.html', profile=profile)

@app.route('/student/upload_resume', methods=['POST'])
@login_required
def upload_resume():
    if current_user.role != 'student': return redirect(url_for('index'))
    file = request.files.get('resume')
    if file and file.filename:
        filename = secure_filename(file.filename)
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(path)
        current_user.student_profile.resume_path = f'uploads/resumes/{filename}'
        db.session.commit()
        flash('Resume uploaded successfully!', 'success')
    return redirect(url_for('student_profile'))

@app.route('/uploads/resumes/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/resumes/<filename>')
@login_required
def view_resume(filename):
    if current_user.role not in ['admin', 'company']:
        flash('You do not have permission to view resumes.', 'danger')
        return redirect(url_for('index'))
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/student/drives')
@login_required
def student_drives():
    if current_user.role != 'student':
        return redirect(url_for('index'))

    all_approved_drives = PlacementDrive.query.filter_by(status='Approved').all()
    student_id = current_user.student_profile.id

    # Separate drives
    applied_drive_ids = [app.drive_id for app in current_user.student_profile.applications]
    
    available_drives = [drive for drive in all_approved_drives if drive.id not in applied_drive_ids]
    applied_drives = [app for app in current_user.student_profile.applications if app.drive.status == 'Approved']

    return render_template('student_drives.html',
                           available_drives=available_drives,
                           applied_drives=applied_drives)

@app.route('/student/apply/<int:drive_id>', methods=['POST'])
@login_required
def apply(drive_id):
    if current_user.role != 'student':
        return redirect(url_for('index'))
    
    student_id = current_user.student_profile.id
    
    if Application.query.filter_by(student_id=student_id, drive_id=drive_id).first():
        flash('You have already applied for this drive.', 'warning')
        return redirect(url_for('student_drives'))
    
    app = Application(student_id=student_id, drive_id=drive_id)
    db.session.add(app)
    db.session.commit()
    
    flash('Application submitted successfully!', 'success')
    return redirect(url_for('student_applications'))

@app.route('/student/applications')
@login_required
def student_applications():
    if current_user.role != 'student': return redirect(url_for('index'))
    apps = current_user.student_profile.applications
    return render_template('student_applications.html', applications=apps)

if __name__ == '__main__':
    app.run(debug=True)