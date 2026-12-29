# My LMS Platform

My LMS Platform is a Django-based learning management system for creating courses, publishing lessons, enrolling students, and managing instructor profiles.

## Features

- Browse, create, edit, and delete courses
- Enroll in courses and track courses on a student dashboard
- Publish rich-text lessons with images, videos, PDFs, and multiple-choice quizzes
- Upload course images, profile pictures, and lesson files
- Use YouTube links in lessons
- Generate lesson HTML from uploaded PDFs with Google Gemini
- Host live-session links with Jitsi
- Sign in with Django authentication or Google through django-allauth
- Manage courses and users through Django admin

## Tech Stack

- Python 3
- Django 5.2
- SQLite
- django-allauth
- Django CKEditor
- django-jazzmin
- Google Gemini API
- Jitsi Meet

## Getting Started

### 1. Clone the repository

```powershell
git clone https://github.com/emmex43/my-lms-platform.git
cd my-lms-platform
```

### 2. Create and activate a virtual environment

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

The repository includes a requirements file. Install the project dependencies and the Django integrations used by the settings and models:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install django-allauth django-jazzmin django-ckeditor google-genai
```

### 4. Configure environment variables

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Update `.env` as needed:

```dotenv
DJANGO_DEBUG=True
DJANGO_SECRET_KEY=replace-with-a-random-secret
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
GEMINI_API_KEY=replace-after-rotating-your-key
```

- `DJANGO_DEBUG`: enable development features; use `False` in production.
- `DJANGO_SECRET_KEY`: required for a non-debug deployment.
- `DJANGO_ALLOWED_HOSTS`: comma-separated hostnames.
- `GEMINI_API_KEY`: optional unless uploading PDFs for AI-generated lesson content.

If a Gemini key is not configured, PDF lesson generation will raise a clear configuration error.

### 5. Prepare the database

```powershell
python manage.py migrate
python manage.py createsuperuser
```

### 6. Run the development server

```powershell
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## Configuration

The project uses SQLite by default. The database is stored at `db.sqlite3` and uploaded course/profile/media files are stored in `media/`.

Uploaded files and the local SQLite database are excluded from Git by `.gitignore`.

### Google Sign-In

Google authentication is optional. If django-allauth is configured with a Google SocialApp in the Django admin, login and signup pages will show the Google sign-in option.

## Main Routes

| Route | Purpose |
| --- | --- |
| `/` | Course list |
| `/courses/create/` | Create a course |
| `/courses/<course_id>/` | Course details |
| `/courses/<course_id>/add-lesson/` | Add a lesson |
| `/courses/<course_id>/lessons/<lesson_id>/` | View a lesson |
| `/courses/dashboard/` | Enrolled and teaching courses |
| `/courses/profile/` | Edit a user profile |
| `/accounts/login/` | Sign in |
| `/accounts/signup/` | Sign up |
| `/admin/` | Django administration |

## Running Tests

```powershell
python manage.py test
```

## Project Structure

```text
courses/                 Django LMS application
  migrations/            Database migrations
  templates/             Course and account templates
  ai_utils.py            Gemini PDF lesson generation
  forms.py               Course, lesson, and profile forms
  models.py              Course, lesson, profile, and live-session models
  views.py               Application views
  tests.py               Django test suite
media/                   Uploaded course, profile, and lesson files
school_project/          Django project settings and root URLs
.env.example             Example environment configuration
manage.py                Django management entry point
requirements.txt         Python dependencies
```

## Security Notes

- Never commit `.env` or real API keys.
- Rotate the Gemini key if it has already been exposed.
- Set `DJANGO_DEBUG=False`, provide `DJANGO_SECRET_KEY`, and restrict `DJANGO_ALLOWED_HOSTS` for production.
