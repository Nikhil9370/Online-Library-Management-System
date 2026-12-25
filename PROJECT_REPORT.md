# Online Library Management System — MCA Project Report

**Project Title:** Online Library Management System  
**Course:** Master of Computer Applications (MCA)  
**Author:** Nikhil Patil  
**System Architecture:** Django MVT (Model-View-Template) + Django REST Framework  

---

## 1. Introduction

Libraries play a vital role in academic institutions by providing students and faculty access to textbooks, reference guides, and research literature. In many colleges and departments, day-to-day library activities such as cataloging books, maintaining member registers, issuing and returning textbooks, tracking due dates, and computing late fines are still handled manually or through disconnected spreadsheets.

The **Online Library Management System (OLMS)** is a full-stack web application built using **Python and Django** to digitize and automate all core library workflows. It provides dedicated portals for two primary user roles—**Librarian / Administrator** and **Student / Member**—along with a public searchable catalog, automated overdue fine calculation, reservation requests, Excel/PDF reporting, due-date email reminders, Razorpay Test Mode online fine payment, and a Django REST Framework (DRF) API.

---

## 2. Objective

The main objectives of this project are:

1. **Digitize Inventory & Catalog Management:** Maintain structured records of books, authors, subject categories, ISBNs, total/available copies, cover images, and physical shelf locations.
2. **Role-Based Access Control (RBAC):** Separate administrative operations (Librarian/Admin) from member operations (Student) with secure authentication, registration, password change, and password reset workflows.
3. **Automate Issue, Return & Stock Synchronization:** Automatically decrement `available_copies` when a book is issued, increment it when returned, and enforce per-student borrowing quotas (maximum 3 books).
4. **Automate Overdue Fine Calculation:** Compute late fines automatically at **₹5 per overdue day** past the **14-day** loan period without manual arithmetic errors.
5. **Enable Online Reservations & Renewals:** Allow students to reserve books online, cancel pending requests, and renew eligible non-overdue loans by 7 days.
6. **Provide Online Fine Payment & Official Receipts:** Support fine settlement via **Razorpay Test Mode** (with signature verification and test sandbox checkout) and generate downloadable PDF receipts.
7. **Analytics, Reminders & Reporting:** Offer Chart.js visual analytics on the Librarian dashboard, one-click/bulk due-date email reminders, and downloadable **Excel (`.xlsx`)** and **PDF** reports.
8. **Expose a RESTful API:** Provide structured JSON endpoints using **Django REST Framework** for books, authors, categories, records, reservations, and live library statistics.

---

## 3. Literature Review

Automated Library Management Systems (LMS) have evolved from desktop-based catalog terminals to cloud-ready web platforms:

- **Traditional Paper Registers & Spreadsheets:** Early institutional libraries relied on accession registers and borrower cards. While inexpensive to start, manual ledgers suffer from high lookup latency, duplicate entries, physical wear, and miscalculated overdue charges.
- **Legacy Desktop LMS (e.g., VB6 / Java Swing systems):** Standalone desktop tools improved local indexing on a single librarian PC but lacked remote student access, mobile responsiveness, and web APIs.
- **Modern Open-Source Web ILS (e.g., Koha, Evergreen):** Enterprise Integrated Library Systems support MARC21 standards and multi-branch catalogs, but their installation, server maintenance, and configuration overhead are unnecessarily complex for departmental or college-level MCA libraries.
- **Framework-Based Custom Web Applications (Django / Flask):** Modern Python frameworks like Django provide an integrated Object-Relational Mapper (ORM), built-in CSRF and password-hashing security, rapid form validation, and ecosystem packages (DRF, OpenPyXL, ReportLab). This enables lightweight, modular, and customizable library platforms tailored directly to academic rules.

---

## 4. Problem Statement

Conventional library administration faces the following operational challenges:

1. **No Real-Time Availability Visibility:** Students cannot check from their hostel or home whether a required reference book is currently available on the shelf or all copies are checked out.
2. **Manual Error-Prone Fine Calculation:** Calculating overdue days and late fees manually across dozens of daily returns creates accounting discrepancies and disputes.
3. **Lack of Borrowing Quota Enforcement:** Without automated validation, a student may accidentally be issued more books than permitted or issued duplicate copies of the same title.
4. **Delayed Notifications & Missing Reports:** Librarians lack an instant mechanism to identify overdue borrowers, send email reminders, or export formatted Excel/PDF audit reports.
5. **Inconvenient Fee Settlement:** Requiring cash-only payments at the desk slows down clearance; students lack an online payment and digital receipt mechanism.

---

## 5. Proposed Solution

The **Online Library Management System** addresses each problem through a unified web platform:

- **Centralized Relational Database:** Separates `Category`, `Author`, `Book`, `StudentProfile`, `IssueRecord`, `BookReservation`, and `PaymentTransaction` tables to eliminate redundancy and maintain referential integrity.
- **Live Search & Multi-Filter Catalog:** Students and guests can filter books by keyword (title, author name, ISBN, publisher), category dropdown, author dropdown, and "Available Only" status, with exact rack/shelf locations displayed.
- **Automated Circulation Rules Engine:**
  - Enforces `max_books_allowed = 3` and prevents duplicate active issues of the same book via `IssueBookForm` (`library/forms.py`).
  - Automatically tracks `available_copies` on issue and return.
  - Computes overdue days and fines dynamically in `IssueRecord.calculate_overdue_days()` and `IssueRecord.calculate_current_fine()`.
- **Self-Service Student Portal:** Students view active loans, due dates, loan history, unpaid fines, renew eligible loans (`+7 days`), manage reservations, pay fines online via Razorpay Test Mode, and download PDF receipts.
- **Librarian Operations Console & Reporting:** Librarians manage books (with cover images), authors, categories, members, issue/return transactions, send individual/bulk due-date email reminders, view Chart.js analytics, and export Excel (`.xlsx`) / PDF reports.

---

## 6. Tools and Technology

| Component | Tool / Technology | Purpose in Project |
|---|---|---|
| **Programming Language** | Python 3.14 | Core backend logic and business rules |
| **Web Framework** | Django 6.1.2 | MVT web architecture, ORM, auth, CSRF protection, email |
| **REST API** | Django REST Framework 3.18.3 | Browsable JSON API endpoints under `/api/` |
| **Database** | SQLite3 (`db.sqlite3`) | Lightweight, zero-configuration relational database |
| **Frontend UI** | HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons | Responsive layout across desktop and mobile |
| **Data Visualization** | Chart.js 4.4.2 | Category doughnut chart & circulation bar chart |
| **Excel Generation** | OpenPyXL 3.1.5 | Export styled `.xlsx` inventory and circulation reports |
| **PDF Generation** | ReportLab 5.1.3 | Generate overdue fine PDF reports and official receipts |
| **Image Handling** | Pillow 13.0.0 | Handle book cover image uploads (`ImageField`) |
| **Payment Integration** | Razorpay Test Mode + `requests` 2.34.2 | Online fine checkout & HMAC-SHA256 verification / demo sandbox |
| **IDE & Version Control** | Visual Studio Code, PowerShell | Development, testing, and local server execution |

---

## 7. Methodology

The project was developed using an **Iterative Agile / Incremental SDLC** combined with Django's **MVT (Model-View-Template)** architectural pattern:

1. **Requirement Analysis:** Identified Librarian and Student roles, circulation rules (14-day loan period, ₹5/day fine, 3-book limit), and reporting/API needs.
2. **Database & Schema Design:** Designed normalized models in `library/models.py` and applied incremental schema migrations (`0001_initial`, `0002_author_and_payments` with forward data migration from string authors to `Author` records).
3. **Backend Module Development:**
   - Implemented validation forms in `backend/library/forms.py` and unified routes in `backend/config/urls.py`.
   - Built role-protected controller views and Excel/PDF generators in `backend/library/views.py`, plus DRF serializers/viewsets in `backend/library/api.py`.
4. **Frontend Template Design:** Created reusable Bootstrap 5 templates inside `frontend/templates/` inheriting from `base.html` for Auth, Student, and Librarian portals.
5. **Data Seeding & Automated Testing:** Built `seed_data.py` to populate realistic MCA curriculum data and `library/tests.py` to verify all workflows using Django's `TestCase` and `Client`.

### System Architecture & Data Flow
```text
[ Student / Guest ] ──(HTTP / REST)──> [ Django URL Router (urls.py) ] <──(HTTP)── [ Librarian / Admin ]
                                                     │
                                                     ▼
                        [ Views & DRF ViewSets (views.py / api.py / reports.py) ]
                                                     │
                                                     ▼
                        [ Django ORM Models (models.py) ──> SQLite3 (db.sqlite3) ]
```

---

## 8. Implementation

### 8.1 Database Schema (`library/models.py`)
- **`Category`**: `name`, `description`
- **`Author`**: `name`, `bio`, `created_at`
- **`Book`**: `title`, `author` (FK to `Author`), `isbn` (unique), `category` (FK to `Category`), `publisher`, `publication_year`, `total_copies`, `available_copies`, `shelf_location`, `description`, `cover_image`
- **`StudentProfile`**: `user` (OneToOne to Django `User`), `student_id` (unique), `phone`, `department`, `role` (`STUDENT` / `LIBRARIAN`), `max_books_allowed` (default `3`), `address`
- **`IssueRecord`**: `book` (FK), `student` (FK), `issued_by` (FK), `issue_date`, `due_date`, `return_date`, `status` (`ISSUED` / `RETURNED`), `fine_amount`, `fine_paid`, `payment_id`, `payment_method`, `paid_at`, `reminder_sent_at`, `remarks`
- **`BookReservation`**: `book` (FK), `student` (FK), `request_date`, `status` (`PENDING`, `APPROVED`, `FULFILLED`, `CANCELLED`), `notes`
- **`PaymentTransaction`**: `issue_record` (FK), `student` (FK), `amount`, `razorpay_order_id`, `razorpay_payment_id`, `razorpay_signature`, `method`, `status` (`CREATED`, `PAID`, `FAILED`), `created_at`

### 8.2 Key Implemented Modules & Routes
- **Authentication (`backend/library/views.py`, `backend/config/urls.py`)**:
  - Registration (`/register/`), Login (`/login/`), Logout (`/logout/`), Change Password (`/change-password/`), and Django's 4-step Password Reset (`/password-reset/`).
- **Book, Author & Category Management**:
  - Book CRUD (`/admin-portal/books/`, `add/`, `<pk>/edit/`, `<pk>/delete/`) supporting cover image upload and inline new-author creation.
  - Category CRUD (`/admin-portal/categories/`) and Author CRUD (`/admin-portal/authors/`).
- **Issue, Return, Renewal & Fine Engine**:
  - Issue (`/admin-portal/issue/`): validates quota (`can_borrow`), duplicate loan check, and stock (`available_copies > 0`).
  - Return (`/admin-portal/return/<record_id>/`): computes `overdue_days * 5`, records fine payment status, and increments `available_copies`.
  - Renewal (`/loan/<record_id>/renew/`): extends `due_date` by 7 days if active, not overdue, and unreserved by another student.
- **Due-Date Email Reminders**:
  - Single reminder (`/admin-portal/records/<record_id>/remind/`), bulk reminders (`/admin-portal/reminders/send-all/`), and CLI command `python manage.py send_due_reminders`.
- **Online Fine Payment (Razorpay Test Mode)**:
  - Checkout (`/fine/<record_id>/pay/`) and verification (`/fine/<record_id>/verify/`) supporting both Razorpay Checkout JS + HMAC-SHA256 verification and offline demo sandbox checkout.
- **Reports & REST API (`backend/library/views.py`, `backend/library/api.py`)**:
  - Reports page (`/admin-portal/reports/`), Excel downloads (`/admin-portal/reports/books.xlsx`, `records.xlsx`), PDF overdue report (`overdue.pdf`), and official PDF receipt (`/receipt/<record_id>/pdf/`).
  - DRF endpoints: `/api/books/`, `/api/authors/`, `/api/categories/`, `/api/records/`, `/api/reservations/`, `/api/stats/`.

---

## 9. Result and Analysis

### 9.1 Seeded Dataset Summary
Running `python manage.py seed_data` populates the database with:
- **25** MCA curriculum textbooks across **10** subject categories
- **6** student accounts (`nkpatil`, `student1`, `student2`, `amit_k`, `sneha_p`, `rohit_v`) and **1** Librarian/Admin account (`admin`)
- **12** circulation records (5 on-time active loans, 3 overdue loans demonstrating ₹20, ₹40, and ₹60 fines, and 4 completed historical returns)
- **3** sample book reservations (`PENDING` and `APPROVED`)

### 9.2 Automated Test Results (`library/tests.py`)
Executed via `python manage.py check` and `python manage.py test`:
- **System Check:** `System check identified no issues (0 silenced).`
- **Unit & Integration Test Suite:** **Ran 6 tests in 7.140s — OK**

| Test Method | Verified Functionality | Result |
|---|---|---|
| `test_public_and_portal_pages` | HTTP 200 responses across Home, Catalog, Book Detail, Login, Register, Password Reset, Student & Admin Portals, Reports | **PASS** |
| `test_issue_return_and_fine_calculation` | Stock decrement on issue, 6-day overdue fine (`₹30.00`), no double counting in `total_unpaid_fine`, stock restoration on return | **PASS** |
| `test_book_renewal_and_reservation_cancel` | `+7 days` due-date extension and student cancellation of pending reservation | **PASS** |
| `test_razorpay_test_mode_fine_payment` | Order creation (`PaymentTransaction`), payment verification, `fine_paid=True`, and `RAZORPAY_TEST` audit trail | **PASS** |
| `test_email_reminder_and_reports` | Email dispatch to `mail.outbox`, `.xlsx` workbook responses (`openpyxl`), and `.pdf` report/receipt responses (`reportlab`) | **PASS** |
| `test_rest_api_endpoints` | JSON responses from `/api/books/`, `/api/authors/`, `/api/categories/`, and live counts in `/api/stats/` | **PASS** |

---

## 10. Conclusion

The **Online Library Management System** successfully replaces error-prone manual library ledgers with a secure, responsive, and automated web platform. By combining Django's MVT architecture with Django REST Framework, OpenPyXL, ReportLab, Chart.js, and Razorpay Test Mode integration, the system streamlines book cataloging, member management, circulation tracking, overdue fine enforcement, reminders, and executive reporting. All core requirements and advanced enhancements have been implemented and verified through automated tests.

### Future Scope
- Webcam / mobile **Barcode & QR Code scanning** for rapid desk checkout.
- **E-Book PDF upload and in-browser reader** for digital study material.
- Production deployment with **PostgreSQL** and **SMTP / WhatsApp notifications**.

---

## 11. References

1. Django Software Foundation — *Django 6.1 Documentation*: https://docs.djangoproject.com/
2. Encode OSS — *Django REST Framework Documentation*: https://www.django-rest-framework.org/
3. Bootstrap Team — *Bootstrap v5.3 Documentation*: https://getbootstrap.com/docs/5.3/
4. Chart.js Contributors — *Chart.js Documentation*: https://www.chartjs.org/docs/
5. OpenPyXL — *A Python library to read/write Excel 2010 xlsx/xlsm files*: https://openpyxl.readthedocs.io/
6. ReportLab — *PDF Generation User Guide*: https://www.reportlab.com/docs/reportlab-userguide.pdf
7. Razorpay — *Payment Gateway Orders & Checkout API Docs*: https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/
