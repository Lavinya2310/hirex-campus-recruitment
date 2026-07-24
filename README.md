# HireX - College Placement Portal

A full-featured web-based Placement Management System built with Flask for colleges. It connects Placement Cell (Admin), Companies, and Students in one platform.

## Features

- Role-based authentication (Admin, Company, Student)
- Company registration with admin approval workflow
- Placement drive creation, approval, and management
- Students can browse approved drives and apply (duplicate prevention)
- Companies can view & update application status (Applied → Shortlisted → Selected → Rejected)
- Resume upload & viewing
- Clean dashboards with statistics and Chart.js
- Responsive UI with Bootstrap 5

## Tech Stack

- **Backend**: Flask + Flask-SQLAlchemy + Flask-Login
- **Frontend**: Jinja2 + Bootstrap 5 + Chart.js
- **Database**: SQLite

## How to Run Locally

### 1. Clone the Repository
```bash
git clone <https://github.com/Lavinya2310/hirex-campus-recruitment.git>
cd hirex-placement-portal
```
### 2. Create Virtual Environment
```bash
python -m venv venv
```
### 3. Activate Virtual Environment
```bash
venv\Scripts\activate
```
### 4. Install Dependencies
```bash
pip install -r requirements.txt
```
### 5. Run the Application
```bash
python app.py
```
Open your browser and go to: http://127.0.0.1:5000

### Default Admin Login

Username: admin
Password: admin123

### Project Structure
```bash
hirex/
├── app.py                  # Main application
├── models.py               # Database models
├── config.py               # Configuration
├── requirements.txt
├── instance/               # SQLite database (auto-created)
├── static/
│   └── uploads/
│       └── resumes/        # Student resumes
└── templates/              # All HTML templates
```
