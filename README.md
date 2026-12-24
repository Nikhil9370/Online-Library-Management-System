# Online Library Management System (MCA Capstone Project)

An enterprise-ready, fully responsive **Online Library Management System** developed with **Python, Django, SQLite, and Bootstrap 5**. Designed specifically to meet MCA academic curriculum requirements, complete with multi-role access control, automated overdue fine calculation, book reservations, and an administrative dashboard.

---

## 🌟 Key Highlights & Modules

### 1. Multi-Role Authentication & Access Control
- **Librarian / Administrator**:
  - Comprehensive operations console with real-time analytics and inventory charts (Chart.js).
  - Add, edit, delete books (with cover image uploads), and manage **Categories** and **Authors**.
  - One-click book issuing with student loan quota verification (max 3 books).
  - Return processing with automatic overdue calculation and fine settlement.
  - Filterable transactions ledger (Active loans, Overdue, Returned, Unpaid fines) + **Due Date Email Reminders**.
  - **Excel (`.xlsx`) & PDF Reports** center (Books inventory, Circulation ledger, Overdue fines report, Official PDF receipts).
  - Student membership directory (add, edit, activate/deactivate, individual borrowing ledgers).
  - Review and approve book reservation requests.
  - Built-in Django Admin interface (`/django-admin/`) & **REST API** (`/api/`).
- **Student / Member**:
  - Individual student dashboard displaying active borrowings, countdowns, book renewal (`+7 days`), and quota limits.
  - Searchable catalog with live filters (by title, author, ISBN, category, author dropdown, availability).
  - Online reservation queue (request & cancel) for in-demand or checked-out books.
  - **Online Fine Payment (Razorpay Test Mode)** with instant receipt PDF download.
  - Full personal loan history, profile management, **Change Password**, and **Forgot / Reset Password**.

### 2. Automated Overdue Fine Calculation Engine
- Standard Loan Period: **14 days** from issue date.
- Daily Fine Rate: **₹5 per day** for overdue days.
- Overdue Days Formula: $\text{Overdue Days} = \max(0, \text{Return Date / Current Date} - \text{Due Date})$
- Fine Formula: $\text{Fine Amount} = \text{Overdue Days} \times ₹5$
- Real-time status badges (`Active`, `Overdue`, `Returned`, `Unpaid Fine`, `Fine Paid`).

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| **Backend Framework** | Python 3.14 + Django 6.1 |
| **Database** | SQLite3 (Zero-configuration, lightweight, portable) |
| **Frontend UI** | HTML5, Bootstrap 5.3, Bootstrap Icons, Google Fonts (Inter) |
| **Data Visualizations** | Chart.js 4.4 |
| **Architecture** | Model-View-Template (MVT) Pattern |

---

## 🚀 Quick Start Guide

### 1. Run the Development Server
From the project root directory (`c:\Users\adinm\Desktop\MCA_Project`):
```powershell
python manage.py runserver
```
Then open your browser and navigate to: **`http://127.0.0.1:8000/`**

### 2. Demo Login Credentials (Ready to use)

| Role | Username | Password | Purpose |
|---|---|---|---|
| **Librarian / Admin** | `admin` | `admin123` | Full administrative control, issue/return, fines |
| **Student (Nikhil Patil)** | `nkpatil` | `patil123` | Sample student with 1 active loan and 1 reservation |
| **Student (Rahul)** | `student1` | `pass123` | Demonstrates overdue loan and fine calculation |
| **Student (Pooja)** | `student2` | `pass123` | Demonstrates returned book with settled fine |

---

## 🗄️ Database Schema & Architecture

```mermaid
erDiagram
    User ||--o| StudentProfile : "has profile"
    Category ||--o{ Book : "categorizes"
    Book ||--o{ IssueRecord : "borrowed via"
    User ||--o{ IssueRecord : "borrows"
    Book ||--o{ BookReservation : "requested for"
    User ||--o{ BookReservation : "reserves"

    Book {
        int id PK
        string title
        string author
        string isbn
        int total_copies
        int available_copies
        string shelf_location
    }

    StudentProfile {
        int id PK
        string student_id
        string phone
        string department
        string role
        int max_books_allowed
    }

    IssueRecord {
        int id PK
        date issue_date
        date due_date
        date return_date
        string status
        decimal fine_amount
        boolean fine_paid
    }

    BookReservation {
        int id PK
        datetime request_date
        string status
    }
```

---

## 📂 Project Directory Structure

```text
MCA_Project/
├── manage.py                       # Django CLI entry point (runserver, migrate, test)
├── db.sqlite3                      # Pre-populated SQLite3 database
├── Run_Project.bat                 # 1-Click Windows launcher
├── requirements.txt                # Python dependencies
├── backend/                        # BACKEND (Python + Django + DRF)
│   ├── config/                     # Project configuration & ALL URL routes (settings.py, urls.py, wsgi.py)
│   └── library/                    # Core application
│       ├── models.py               # Database tables & ₹5/day overdue fine logic
│       ├── views.py                # Auth, Student/Admin views, Excel/PDF Reports, Razorpay & Reminders
│       ├── forms.py                # Form validations (Register, Book, Issue, Return)
│       ├── api.py                  # Django REST Framework API (Serializers, ViewSets & Routes)
│       ├── admin.py                # Django Admin panel registration
│       ├── tests.py                # Automated test suite
│       └── management/commands/    # seed_data.py & send_due_reminders.py
├── frontend/                       # FRONTEND (HTML5, CSS3, Bootstrap 5, Chart.js)
│   ├── media/book_covers/          # Book cover uploads
│   └── templates/                  # Django HTML templates
│       ├── base.html               # Master layout (navbar, footer, Bootstrap 5)
│       ├── home.html               # Public landing page
│       ├── auth/                   # Login, Register, auth_form.html & status_card.html
│       ├── student/                # Student Portal & Razorpay fine payment UI
│       └── librarian/              # Admin Console, manage_taxonomy.html, form_page.html, Reports UI
├── PROJECT_REPORT.md               # Academic MCA Project Report
└── Project_Architecture_and_Viva_Guide.pdf
```

---

## 💡 Viva Voce Tips & Common Questions
1. **How is the overdue fine calculated?**
   - In `IssueRecord.calculate_overdue_days()` and `calculate_current_fine()`, the system calculates the date difference between the due date and the return date (or current date if still unreturned), multiplying overdue days by the configurable `LIBRARY_FINE_PER_DAY` setting.
2. **How does inventory stock tracking work?**
   - Each book has `total_copies` and `available_copies`. When an issue is processed, `available_copies` decreases by 1; when returned, it increments by 1. The issue form prevents issuing if `available_copies <= 0`.
3. **How is student quota enforced?**
   - Each `StudentProfile` has a `max_books_allowed` (default 3). The `IssueBookForm` checks `active_loans_count < max_books_allowed` before allowing a new loan.

