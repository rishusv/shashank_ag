# Student Book Rental System

A Django web application for managing student book rentals with integration to the OpenLibrary API.

## Features

- **Student Management**: Custom student model with student ID, department, and enrollment date
- **Book Catalog**: Books are automatically fetched from OpenLibrary API with page count information
- **Rental Management**: Create, extend, and return book rentals
- **Fee Calculation**: 
  - First month: FREE
  - Additional months: (Page Count / 100) dollars per month
  - Example: A 300-page book costs $3.00/month after the first free month
- **Admin Dashboard**: 
  - View all rentals and their status
  - Filter rentals by student
  - See student fee summaries
  - Quick access to rental operations

## Tech Stack

- Python 3.10+
- Django 4.2
- SQLite (default database)
- Bootstrap 5 (UI framework)
- OpenLibrary API (book data)

## Project Structure

```
book_rental/
├── book_rental/           # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── rentals/               # Main application
│   ├── models.py          # Student, Book, Rental models
│   ├── views.py           # Admin interface views
│   ├── forms.py           # Forms for rental operations
│   ├── services.py        # OpenLibrary API integration
│   ├── admin.py           # Django admin configuration
│   └── urls.py            # URL routing
├── templates/             # HTML templates
│   ├── base.html
│   └── rentals/
│       ├── dashboard.html
│       ├── new_rental_*.html
│       ├── extend_rental.html
│       ├── return_rental.html
│       ├── student_detail.html
│       └── rental_list.html
├── static/                # Static files
├── manage.py
├── requirements.txt
└── README.md
```

## Setup Instructions

### 1. Create Virtual Environment

```bash
# Navigate to project directory
cd "shashank assignment"

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate     # On Windows
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run Migrations

```bash
python manage.py makemigrations rentals
python manage.py migrate
```

### 4. Create Admin User

```bash
python manage.py createsuperuser
```

Follow the prompts to create an admin user with:
- Username
- Email (optional)
- Password

### 5. Run Development Server

```bash
python manage.py runserver
```

The application will be available at: http://127.0.0.1:8000/

## Usage Guide

### Admin Interface

1. **Access Dashboard**: Go to http://127.0.0.1:8000/ (requires staff login)
2. **Django Admin**: Go to http://127.0.0.1:8000/admin/ to manage users directly

### Creating a New Rental

1. Click "New Rental" from the dashboard
2. **Step 1**: Enter the book title to search
3. **Step 2**: Select the correct book from OpenLibrary search results
4. **Step 3**: Select the student and confirm the rental

### Extending a Rental

1. Find the rental in the dashboard or rental list
2. Click the calendar icon (📅) to extend
3. Choose the number of additional months
4. View the calculated fee and confirm

### Returning a Book

1. Find the active rental
2. Click the checkmark icon (✓) to return
3. View the final fee and confirm return

### Viewing Student Details

1. Click on any student name in the dashboard
2. View all active rentals, rental history, and total fees

## Models

### Student (extends Django AbstractUser)
- `student_id`: Unique student identifier
- `department`: Student's department
- `enrollment_date`: Date of enrollment

### Book
- `title`: Book title
- `author`: Author name(s)
- `number_of_pages`: Used for fee calculation
- `isbn`: International Standard Book Number
- `open_library_key`: OpenLibrary reference
- `cover_url`: Book cover image URL
- `publisher`: Publisher name
- `publish_year`: Year of publication

### Rental
- `student`: Foreign key to Student
- `book`: Foreign key to Book
- `rental_date`: When the rental started
- `due_date`: When the book is due
- `return_date`: When the book was returned (if applicable)
- `is_active`: Whether the rental is currently active
- `total_fee`: Accumulated rental fee

## Fee Calculation Logic

```
Monthly Fee = Book Pages / 100
Total Fee = Monthly Fee × (Months Rented - 1)  # First month is free

Example:
- Book: 350 pages
- Monthly Fee: $3.50
- Rented for 3 months: $3.50 × 2 = $7.00
```

## API Integration

The system uses the OpenLibrary Search API:
- Endpoint: `https://openlibrary.org/search.json?title=YOUR_TITLE`
- Extracts: `number_of_pages` or `number_of_pages_median` for fee calculation
- Also fetches: author, publisher, publish year, cover image
