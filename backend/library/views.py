import hashlib
import hmac
import uuid
import requests
from datetime import timedelta
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.conf import settings
from django.db.models import Q, Sum, Count
from django.utils import timezone

from .models import Book, Category, Author, StudentProfile, IssueRecord, BookReservation, PaymentTransaction, StockNotification
from .forms import (
    StudentRegistrationForm, BookForm, CategoryForm, AuthorForm,
    IssueBookForm, ReturnBookProcessForm
)


# ==============================================================================
# ROLE HELPERS & DECORATORS
# ==============================================================================

def is_librarian(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    return hasattr(user, 'profile') and user.profile.is_librarian


def librarian_required(view_func):
    return user_passes_test(is_librarian, login_url='login')(view_func)


def stock_alerts_context(request):
    """Provide unseen back-in-stock book alerts for the logged-in student."""
    if not request.user.is_authenticated or is_librarian(request.user):
        return {'available_stock_alerts': []}
    alerts = list(
        StockNotification.objects.filter(
            student=request.user,
            is_seen=False,
            book__available_copies__gt=0,
        ).select_related('book', 'book__author')
    )
    return {'available_stock_alerts': alerts}


def _create_student_from_form(form):
    """Create a User + StudentProfile from a validated StudentRegistrationForm."""
    user = form.save(commit=False)
    user.set_password(form.cleaned_data['password'])
    user.save()

    profile = user.profile
    profile.student_id = form.cleaned_data['student_id']
    profile.phone = form.cleaned_data.get('phone', '')
    profile.department = form.cleaned_data.get('department', 'MCA')
    profile.role = 'STUDENT'
    profile.save()
    return user


def send_record_due_email(record, fail_silently=False):
    """Send a due-date or overdue reminder email for an active IssueRecord."""
    student = record.student
    recipient = student.email or f"{student.username}@college.edu"
    overdue_days = record.calculate_overdue_days()
    fine = record.effective_fine

    subject = f"Library Due Date Reminder: '{record.book.title}'"
    if overdue_days > 0:
        body = (
            f"Dear {student.get_full_name() or student.username},\n\n"
            f"Your borrowed book '{record.book.title}' was due on {record.due_date.strftime('%d %b %Y')} "
            f"({overdue_days} day(s) overdue). Current fine accrued: Rs. {fine:.2f}.\n"
            f"Please return the book to the Central Library desk or pay the fine online via your Student Portal.\n\n"
            f"Regards,\nMCA Central Library"
        )
    else:
        body = (
            f"Dear {student.get_full_name() or student.username},\n\n"
            f"Friendly reminder: Your borrowed book '{record.book.title}' is due on {record.due_date.strftime('%d %b %Y')}.\n"
            f"Please return or renew it on time to avoid the Rs. 5/day overdue fine.\n\n"
            f"Regards,\nMCA Central Library"
        )

    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient], fail_silently=fail_silently)
    record.reminder_sent_at = timezone.now()
    record.save(update_fields=['reminder_sent_at'])
    return recipient


# ==============================================================================
# GENERAL & AUTHENTICATION VIEWS
# ==============================================================================

def home(request):
    featured_books = Book.objects.select_related('author', 'category').order_by('-created_at')[:6]
    categories = Category.objects.annotate(book_count=Count('books')).order_by('-book_count')[:6]

    total_books = Book.objects.count()
    total_copies = Book.objects.aggregate(Sum('total_copies'))['total_copies__sum'] or 0
    total_students = User.objects.filter(is_superuser=False).count()
    active_loans = IssueRecord.objects.filter(status='ISSUED').count()

    context = {
        'featured_books': featured_books,
        'categories': categories,
        'total_books': total_books,
        'total_copies': total_copies,
        'total_students': total_students,
        'active_loans': active_loans,
    }
    return render(request, 'home.html', context)


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = _create_student_from_form(form)
            messages.success(request, f"Registration successful! Welcome {user.first_name or user.username}. Please log in.")
            return redirect('login')
    else:
        form = StudentRegistrationForm()

    return render(request, 'auth/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password. Please try again.")

    return render(request, 'auth/login.html')


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Your password was updated successfully!")
            return redirect('student_profile' if not is_librarian(request.user) else 'admin_dashboard')
    else:
        form = PasswordChangeForm(request.user)

    for field in form.fields.values():
        field.widget.attrs['class'] = 'form-control'

    return render(request, 'auth/auth_form.html', {
        'form': form,
        'page_title': 'Change Password',
        'heading': 'Change Password',
        'subtitle': 'Update your account password securely',
        'icon_class': 'bi-shield-lock',
        'submit_label': 'Update Password',
    })


@login_required
def dashboard_redirect(request):
    if is_librarian(request.user):
        return redirect('admin_dashboard')
    return redirect('student_dashboard')


# ==============================================================================
# STUDENT PORTAL VIEWS
# ==============================================================================

@login_required
def student_dashboard(request):
    user = request.user
    active_loans = IssueRecord.objects.filter(student=user, status='ISSUED').select_related('book', 'book__author').order_by('due_date')
    history_loans = IssueRecord.objects.filter(student=user, status='RETURNED').select_related('book').order_by('-return_date')[:5]
    reservations = BookReservation.objects.filter(student=user).select_related('book').order_by('-request_date')[:5]

    overdue_count = 0
    total_unpaid_fine = 0.0

    for loan in active_loans:
        if loan.is_overdue:
            overdue_count += 1
        if not loan.fine_paid:
            total_unpaid_fine += loan.effective_fine

    for r in IssueRecord.objects.filter(student=user, status='RETURNED', fine_paid=False):
        total_unpaid_fine += float(r.fine_amount)

    context = {
        'active_loans': active_loans,
        'history_loans': history_loans,
        'reservations': reservations,
        'active_loans_count': active_loans.count(),
        'overdue_count': overdue_count,
        'total_unpaid_fine': round(total_unpaid_fine, 2),
        'max_books': getattr(user.profile, 'max_books_allowed', 3),
        'remaining_quota': max(0, getattr(user.profile, 'max_books_allowed', 3) - active_loans.count())
    }
    return render(request, 'student/dashboard.html', context)


def book_catalog(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    author_id = request.GET.get('author', '')
    availability = request.GET.get('available', '')

    books = Book.objects.select_related('author', 'category').all()

    if query:
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__name__icontains=query) |
            Q(isbn__icontains=query) |
            Q(publisher__icontains=query)
        )

    if category_id:
        books = books.filter(category_id=category_id)

    if author_id:
        books = books.filter(author_id=author_id)

    if availability == '1':
        books = books.filter(available_copies__gt=0)

    categories = Category.objects.all()
    authors = Author.objects.all()

    notified_book_ids = set()
    if request.user.is_authenticated:
        notified_book_ids = set(
            StockNotification.objects.filter(student=request.user, is_seen=False).values_list('book_id', flat=True)
        )

    paginator = Paginator(books, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'books': page_obj,
        'categories': categories,
        'authors': authors,
        'query': query,
        'selected_category': category_id,
        'selected_author': author_id,
        'availability': availability,
        'total_results': books.count(),
        'notified_book_ids': notified_book_ids,
    }
    return render(request, 'student/catalog.html', context)


def book_detail(request, pk):
    book = get_object_or_404(Book.objects.select_related('author', 'category'), pk=pk)
    user_active_loan = None
    user_has_reserved = False
    user_has_notify = False

    if request.user.is_authenticated:
        user_active_loan = IssueRecord.objects.filter(
            book=book, student=request.user, status='ISSUED'
        ).first()
        user_has_reserved = BookReservation.objects.filter(
            book=book, student=request.user, status__in=['PENDING', 'APPROVED']
        ).exists()
        user_has_notify = StockNotification.objects.filter(
            book=book, student=request.user, is_seen=False
        ).exists()

    related_books = Book.objects.filter(category=book.category).exclude(pk=book.pk).select_related('author')[:4]

    context = {
        'book': book,
        'user_active_loan': user_active_loan,
        'user_has_reserved': user_has_reserved,
        'user_has_notify': user_has_notify,
        'related_books': related_books,
    }
    return render(request, 'student/book_detail.html', context)


@login_required
def notify_when_available(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if book.available_copies > 0:
        messages.info(request, f"'{book.title}' is already available ({book.available_copies} copies on shelf)!")
        return redirect('book_detail', pk=pk)

    _, created = StockNotification.objects.get_or_create(
        book=book,
        student=request.user,
        is_seen=False,
    )
    if created:
        messages.success(
            request,
            f"Alert set! You will get a popup notification as soon as '{book.title}' becomes available."
        )
    else:
        messages.info(request, f"You already have an active availability alert for '{book.title}'.")
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('book_detail', pk=pk)


@login_required
def check_stock_alerts(request):
    if is_librarian(request.user):
        return JsonResponse({'alerts': []})

    alerts = StockNotification.objects.filter(
        student=request.user,
        is_seen=False,
        book__available_copies__gt=0,
    ).select_related('book', 'book__author')

    data = [
        {
            'id': a.id,
            'book_id': a.book.id,
            'book_title': a.book.title,
            'author': a.book.author.name if a.book.author else 'Unknown Author',
            'available_copies': a.book.available_copies,
            'shelf_location': a.book.shelf_location or 'Main Stacks',
        }
        for a in alerts
    ]
    return JsonResponse({'alerts': data})


@login_required
def dismiss_stock_alert(request, pk):
    alert = get_object_or_404(StockNotification, pk=pk, student=request.user)
    alert.is_seen = True
    alert.save(update_fields=['is_seen'])
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'ok': True})
    next_url = request.GET.get('next')
    if next_url:
        return redirect(next_url)
    return redirect(request.META.get('HTTP_REFERER', 'student_dashboard'))


@login_required
def reserve_book(request, pk):
    book = get_object_or_404(Book, pk=pk)

    if IssueRecord.objects.filter(book=book, student=request.user, status='ISSUED').exists():
        messages.warning(request, f"You already have an active loan for '{book.title}'.")
        return redirect('book_detail', pk=pk)

    existing = BookReservation.objects.filter(book=book, student=request.user, status__in=['PENDING', 'APPROVED']).first()
    if existing:
        messages.info(request, "You already have an active reservation for this book.")
        return redirect('book_detail', pk=pk)

    BookReservation.objects.create(
        book=book,
        student=request.user,
        status='PENDING'
    )
    messages.success(request, f"Reservation request submitted for '{book.title}'. The librarian will review it.")
    return redirect('student_dashboard')


@login_required
def cancel_reservation(request, pk):
    reservation = get_object_or_404(BookReservation, pk=pk, student=request.user)
    if reservation.status == 'PENDING':
        reservation.status = 'CANCELLED'
        reservation.save()
        messages.info(request, f"Reservation for '{reservation.book.title}' has been cancelled.")
    else:
        messages.warning(request, "Only pending reservations can be cancelled.")
    return redirect('student_dashboard')


@login_required
def renew_book(request, record_id):
    record = get_object_or_404(IssueRecord, pk=record_id)
    if not is_librarian(request.user) and record.student != request.user:
        messages.error(request, "You are not authorized to renew this loan.")
        return redirect('student_dashboard')

    if record.status != 'ISSUED':
        messages.warning(request, "Only active loans can be renewed.")
    elif record.is_overdue:
        messages.error(request, "Overdue books cannot be renewed online. Please return and settle the fine first.")
    elif BookReservation.objects.filter(book=record.book, status='PENDING').exclude(student=record.student).exists():
        messages.warning(request, "Another student has reserved this book, so it cannot be renewed.")
    else:
        record.due_date = record.due_date + timedelta(days=7)
        record.remarks = f"{record.remarks} | Renewed +7 days on {timezone.now().date()}".strip(' | ')
        record.save()
        messages.success(request, f"'{record.book.title}' renewed! New due date: {record.due_date.strftime('%d %b %Y')}.")

    return redirect(request.META.get('HTTP_REFERER', 'student_dashboard'))


@login_required
def my_loans(request):
    records = IssueRecord.objects.filter(student=request.user).select_related('book', 'book__author').order_by('-issue_date')
    return render(request, 'student/my_loans.html', {'records': records})


@login_required
def student_profile(request):
    profile = request.user.profile
    if request.method == 'POST':
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()

        request.user.first_name = first_name
        request.user.last_name = last_name
        request.user.email = email
        request.user.save()

        profile.phone = phone
        profile.address = address
        profile.save()

        messages.success(request, "Profile updated successfully.")
        return redirect('student_profile')

    return render(request, 'student/profile.html', {'profile': profile})


# ==============================================================================
# ONLINE FINE PAYMENT (RAZORPAY TEST MODE)
# ==============================================================================

@login_required
def pay_fine_checkout(request, record_id):
    record = get_object_or_404(IssueRecord, pk=record_id)
    if not is_librarian(request.user) and record.student != request.user:
        messages.error(request, "You cannot pay another member's fine.")
        return redirect('student_dashboard')

    amount = record.effective_fine
    if amount <= 0:
        messages.info(request, "No fine is due on this record.")
        return redirect('my_loans')

    if record.fine_paid:
        messages.info(request, "This fine is already paid.")
        return redirect('my_loans')

    amount_paise = int(round(amount * 100))
    demo_mode = getattr(settings, 'RAZORPAY_DEMO_MODE', True)
    key_id = getattr(settings, 'RAZORPAY_KEY_ID', 'rzp_test_demo_mca_library')
    key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', 'demo_secret_key')

    order_id = f"order_test_{uuid.uuid4().hex[:12]}"

    # If real Razorpay test credentials are provided in env, create order via Razorpay Orders API
    if not demo_mode:
        try:
            resp = requests.post(
                "https://api.razorpay.com/v1/orders",
                auth=(key_id, key_secret),
                json={
                    "amount": amount_paise,
                    "currency": "INR",
                    "receipt": f"fine_tx_{record.id}",
                    "payment_capture": 1,
                },
                timeout=8,
            )
            if resp.status_code == 200:
                order_id = resp.json().get("id", order_id)
            else:
                demo_mode = True
        except Exception:
            demo_mode = True

    tx = PaymentTransaction.objects.create(
        issue_record=record,
        student=record.student,
        amount=amount,
        razorpay_order_id=order_id,
        method='RAZORPAY_TEST',
        status='CREATED',
    )

    context = {
        'record': record,
        'transaction': tx,
        'amount': amount,
        'amount_paise': amount_paise,
        'razorpay_key_id': key_id,
        'demo_mode': demo_mode,
    }
    return render(request, 'student/pay_fine.html', context)


@login_required
def verify_fine_payment(request, record_id):
    if request.method != 'POST':
        return redirect('pay_fine_checkout', record_id=record_id)

    record = get_object_or_404(IssueRecord, pk=record_id)
    if not is_librarian(request.user) and record.student != request.user:
        messages.error(request, "Unauthorized payment verification.")
        return redirect('student_dashboard')

    order_id = request.POST.get('razorpay_order_id', '').strip()
    payment_id = request.POST.get('razorpay_payment_id', '').strip()
    signature = request.POST.get('razorpay_signature', '').strip()
    method_choice = request.POST.get('test_method', 'UPI / Card (Razorpay Test)').strip()
    demo_mode = getattr(settings, 'RAZORPAY_DEMO_MODE', True)

    tx = PaymentTransaction.objects.filter(issue_record=record, razorpay_order_id=order_id).first()

    if demo_mode or not signature:
        if not payment_id:
            payment_id = f"pay_test_{uuid.uuid4().hex[:12]}"
        verified = True
    else:
        secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '').encode('utf-8')
        body = f"{order_id}|{payment_id}".encode('utf-8')
        expected_sig = hmac.new(secret, body, hashlib.sha256).hexdigest()
        verified = hmac.compare_digest(expected_sig, signature)

    if verified:
        if tx:
            tx.razorpay_payment_id = payment_id
            tx.razorpay_signature = signature or 'demo_verified'
            tx.method = method_choice
            tx.status = 'PAID'
            tx.save()

        fine_val = record.effective_fine
        record.fine_amount = fine_val
        record.fine_paid = True
        record.payment_id = payment_id
        record.payment_method = 'RAZORPAY_TEST'
        record.paid_at = timezone.now()
        record.save()

        messages.success(
            request,
            f"Fine payment of ₹{fine_val:.2f} successful via Razorpay Test Mode! Payment ID: {payment_id}"
        )
    else:
        if tx:
            tx.status = 'FAILED'
            tx.save()
        messages.error(request, "Payment signature verification failed.")

    if is_librarian(request.user):
        return redirect('issue_records')
    return redirect('my_loans')


# ==============================================================================
# LIBRARIAN / ADMIN PORTAL VIEWS
# ==============================================================================

@librarian_required
def admin_dashboard(request):
    total_books = Book.objects.count()
    total_copies = Book.objects.aggregate(Sum('total_copies'))['total_copies__sum'] or 0
    available_copies = Book.objects.aggregate(Sum('available_copies'))['available_copies__sum'] or 0
    borrowed_copies = total_copies - available_copies

    total_students = User.objects.filter(is_superuser=False).count()
    active_loans = IssueRecord.objects.filter(status='ISSUED')

    today = timezone.now().date()
    overdue_records = active_loans.filter(due_date__lt=today).select_related('book', 'student', 'student__profile').order_by('due_date')
    overdue_count = overdue_records.count()

    fine_collected = IssueRecord.objects.filter(fine_paid=True).aggregate(Sum('fine_amount'))['fine_amount__sum'] or 0

    pending_fines = 0.0
    for loan in IssueRecord.objects.filter(fine_paid=False):
        pending_fines += loan.effective_fine

    pending_reservations = BookReservation.objects.filter(status='PENDING').count()

    categories = Category.objects.annotate(num_books=Count('books')).filter(num_books__gt=0)
    cat_names = [c.name for c in categories]
    cat_counts = [c.num_books for c in categories]

    recent_transactions = IssueRecord.objects.select_related('book', 'student', 'student__profile').order_by('-created_at')[:8]

    context = {
        'total_books': total_books,
        'total_copies': total_copies,
        'borrowed_copies': borrowed_copies,
        'available_copies': available_copies,
        'total_students': total_students,
        'active_loans_count': active_loans.count(),
        'overdue_count': overdue_count,
        'overdue_records': overdue_records[:5],
        'fine_collected': round(float(fine_collected), 2),
        'pending_fines': round(pending_fines, 2),
        'pending_reservations': pending_reservations,
        'cat_names': cat_names,
        'cat_counts': cat_counts,
        'recent_transactions': recent_transactions,
    }
    return render(request, 'librarian/dashboard.html', context)


@librarian_required
def manage_books(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')

    books = Book.objects.all().select_related('category', 'author')
    if query:
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__name__icontains=query) |
            Q(isbn__icontains=query)
        )
    if category_id:
        books = books.filter(category_id=category_id)

    paginator = Paginator(books, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    categories = Category.objects.all()

    return render(request, 'librarian/manage_books.html', {
        'books': page_obj,
        'categories': categories,
        'query': query,
        'selected_category': category_id,
        'total_count': books.count(),
    })


@librarian_required
def add_book(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save()
            messages.success(request, f"Book '{book.title}' added successfully!")
            return redirect('manage_books')
    else:
        form = BookForm()
    return render(request, 'librarian/book_form.html', {'form': form, 'title': 'Add New Book'})


@librarian_required
def edit_book(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, f"Book '{book.title}' updated successfully!")
            return redirect('manage_books')
    else:
        form = BookForm(instance=book)
    return render(request, 'librarian/book_form.html', {'form': form, 'title': f"Edit: {book.title}", 'book': book})


@librarian_required
def delete_book(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        if book.issue_records.filter(status='ISSUED').exists():
            messages.error(request, f"Cannot delete '{book.title}' because some copies are currently issued to students.")
            return redirect('manage_books')
        book_title = book.title
        book.delete()
        messages.success(request, f"Book '{book_title}' deleted successfully.")
        return redirect('manage_books')
    return render(request, 'librarian/confirm_delete.html', {'object': book, 'type': 'Book', 'cancel_url': 'manage_books'})


@librarian_required
def issue_book(request):
    initial_book = request.GET.get('book_id')
    initial_student = request.GET.get('student_id')

    if request.method == 'POST':
        form = IssueBookForm(request.POST)
        if form.is_valid():
            book = form.cleaned_data['book']
            student = form.cleaned_data['student']
            due_date = form.cleaned_data['due_date']
            remarks = form.cleaned_data.get('remarks', '')

            IssueRecord.objects.create(
                book=book,
                student=student,
                issued_by=request.user,
                due_date=due_date,
                remarks=remarks,
                status='ISSUED'
            )

            book.available_copies = max(0, book.available_copies - 1)
            book.save()

            BookReservation.objects.filter(book=book, student=student, status__in=['PENDING', 'APPROVED']).update(status='FULFILLED')

            messages.success(request, f"Successfully issued '{book.title}' to {student.get_full_name() or student.username}! Due Date: {due_date}")
            return redirect('issue_records')
    else:
        initial_data = {}
        if initial_book:
            initial_data['book'] = initial_book
        if initial_student:
            initial_data['student'] = initial_student
        form = IssueBookForm(initial=initial_data)

    return render(request, 'librarian/form_page.html', {
        'form': form,
        'title': 'Issue Book to Student',
        'subtitle': 'Process physical checkout and set return due date (default: 14 days, Rs.5/day overdue fine)',
        'back_url': 'admin_dashboard',
        'submit_label': 'Confirm & Issue Book',
    })


@librarian_required
def return_book_process(request, record_id):
    record = get_object_or_404(IssueRecord, pk=record_id)

    if record.status == 'RETURNED':
        messages.info(request, "This book has already been marked returned.")
        return redirect('issue_records')

    current_fine = record.calculate_current_fine()
    overdue_days = record.calculate_overdue_days()

    if request.method == 'POST':
        form = ReturnBookProcessForm(request.POST)
        if form.is_valid():
            ret_date = form.cleaned_data['return_date']
            fine_amt = form.cleaned_data['fine_amount']
            fine_paid = form.cleaned_data['fine_paid']
            remarks = form.cleaned_data.get('remarks', '')

            record.return_date = ret_date
            record.fine_amount = fine_amt
            record.fine_paid = fine_paid
            if fine_paid and float(fine_amt) > 0:
                record.payment_method = record.payment_method or 'CASH_DESK'
                record.payment_id = record.payment_id or f"DESK-{record.id}"
                record.paid_at = timezone.now()
            record.status = 'RETURNED'
            if remarks:
                record.remarks = f"{record.remarks} | Return Note: {remarks}".strip(' | ')
            record.save()

            book = record.book
            book.available_copies = min(book.total_copies, book.available_copies + 1)
            book.save()

            messages.success(
                request,
                f"Book '{book.title}' returned successfully! Fine Recorded: ₹{fine_amt} (Paid: {'Yes' if fine_paid else 'Pending'})."
            )
            return redirect('issue_records')
    else:
        form = ReturnBookProcessForm(initial={
            'return_date': timezone.now().date(),
            'fine_amount': current_fine,
            'fine_paid': (current_fine == 0)
        })

    context = {
        'record': record,
        'form': form,
        'overdue_days': overdue_days,
        'current_fine': current_fine,
    }
    return render(request, 'librarian/return_book.html', context)


@librarian_required
def issue_records(request):
    status_filter = request.GET.get('status', 'ALL')
    query = request.GET.get('q', '').strip()

    records = IssueRecord.objects.all().select_related('book', 'student', 'student__profile')

    if status_filter == 'ISSUED':
        records = records.filter(status='ISSUED')
    elif status_filter == 'RETURNED':
        records = records.filter(status='RETURNED')
    elif status_filter == 'OVERDUE':
        records = records.filter(status='ISSUED', due_date__lt=timezone.now().date())
    elif status_filter == 'UNPAID_FINE':
        records = records.filter(fine_amount__gt=0, fine_paid=False)

    if query:
        records = records.filter(
            Q(book__title__icontains=query) |
            Q(student__username__icontains=query) |
            Q(student__first_name__icontains=query) |
            Q(student__profile__student_id__icontains=query)
        )

    paginator = Paginator(records, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'librarian/issue_records.html', {
        'records': page_obj,
        'status_filter': status_filter,
        'query': query,
    })


@librarian_required
def mark_fine_paid(request, record_id):
    record = get_object_or_404(IssueRecord, pk=record_id)
    record.fine_amount = record.effective_fine
    record.fine_paid = True
    record.payment_method = record.payment_method or 'CASH_DESK'
    record.payment_id = record.payment_id or f"DESK-{record.id}"
    record.paid_at = timezone.now()
    record.save()
    messages.success(request, f"Fine of ₹{record.fine_amount} for '{record.book.title}' marked as PAID.")
    return redirect(request.META.get('HTTP_REFERER', 'issue_records'))


@librarian_required
def send_due_reminder(request, record_id):
    record = get_object_or_404(IssueRecord.objects.select_related('book', 'student'), pk=record_id)
    recipient = send_record_due_email(record, fail_silently=False)
    messages.success(request, f"Due-date email reminder dispatched to {recipient} (logged to console/SMTP).")
    return redirect(request.META.get('HTTP_REFERER', 'issue_records'))


@librarian_required
def send_bulk_due_reminders(request):
    cutoff = timezone.now().date() + timedelta(days=2)
    due_records = IssueRecord.objects.filter(status='ISSUED', due_date__lte=cutoff).select_related('book', 'student')
    sent_count = 0

    for record in due_records:
        send_record_due_email(record, fail_silently=True)
        sent_count += 1

    if sent_count > 0:
        messages.success(request, f"Sent {sent_count} due-date email reminder(s) for overdue/upcoming loans.")
    else:
        messages.info(request, "No books are overdue or due within the next 2 days.")
    return redirect(request.META.get('HTTP_REFERER', 'admin_dashboard'))


@librarian_required
def students_list(request):
    query = request.GET.get('q', '').strip()
    students = User.objects.filter(is_superuser=False).select_related('profile').order_by('username')

    if query:
        students = students.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(profile__student_id__icontains=query)
        )

    paginator = Paginator(students, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'librarian/students_list.html', {
        'students': page_obj,
        'query': query,
    })


@librarian_required
def add_student(request):
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = _create_student_from_form(form)
            messages.success(request, f"Member '{user.get_full_name() or user.username}' created successfully.")
            return redirect('students_list')
    else:
        form = StudentRegistrationForm()
    return render(request, 'librarian/form_page.html', {
        'form': form,
        'title': 'Add New Member',
        'subtitle': 'Create a new student library membership account',
        'back_url': 'students_list',
        'submit_label': 'Create Member',
    })


@librarian_required
def student_detail(request, user_id):
    student_user = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        profile = student_user.profile
        student_user.first_name = request.POST.get('first_name', '').strip()
        student_user.last_name = request.POST.get('last_name', '').strip()
        student_user.email = request.POST.get('email', '').strip()
        student_user.is_active = request.POST.get('is_active') == 'on'
        student_user.save()

        profile.phone = request.POST.get('phone', '').strip()
        profile.department = request.POST.get('department', '').strip()
        try:
            profile.max_books_allowed = max(1, int(request.POST.get('max_books_allowed', 3)))
        except ValueError:
            pass
        profile.save()
        messages.success(request, "Member details updated.")
        return redirect('student_detail', user_id=user_id)

    records = IssueRecord.objects.filter(student=student_user).select_related('book').order_by('-issue_date')
    reservations = BookReservation.objects.filter(student=student_user).select_related('book').order_by('-request_date')

    return render(request, 'librarian/student_detail.html', {
        'student_user': student_user,
        'records': records,
        'reservations': reservations,
    })


@librarian_required
def reservations_list(request):
    reservations = BookReservation.objects.all().select_related('book', 'student', 'student__profile')
    status_filter = request.GET.get('status', '')
    if status_filter:
        reservations = reservations.filter(status=status_filter)

    return render(request, 'librarian/reservations.html', {
        'reservations': reservations,
        'status_filter': status_filter
    })


@librarian_required
def update_reservation_status(request, pk, new_status):
    reservation = get_object_or_404(BookReservation, pk=pk)
    valid_statuses = ['APPROVED', 'CANCELLED', 'FULFILLED', 'PENDING']
    if new_status in valid_statuses:
        reservation.status = new_status
        reservation.save()
        messages.success(request, f"Reservation status updated to {new_status}.")
    return redirect('reservations_list')


@librarian_required
def manage_categories(request):
    categories = Category.objects.annotate(num_books=Count('books')).order_by('name')
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "New category added!")
            return redirect('manage_categories')
    else:
        form = CategoryForm()

    return render(request, 'librarian/manage_taxonomy.html', {
        'items': categories,
        'form': form,
        'page_title': 'Subject Categories',
        'page_subtitle': 'Organize library catalog by academic and technological departments',
        'list_title': 'Existing Categories',
        'form_title': 'Add New Category',
        'icon_class': 'bi-tags',
        'edit_url_name': 'edit_category',
        'delete_url_name': 'delete_category',
        'is_author': False,
    })


@librarian_required
def edit_category(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=cat)
        if form.is_valid():
            form.save()
            messages.success(request, f"Category '{cat.name}' updated!")
            return redirect('manage_categories')
    else:
        form = CategoryForm(instance=cat)
    return render(request, 'librarian/form_page.html', {
        'form': form, 'title': f"Edit Category: {cat.name}", 'back_url': 'manage_categories', 'submit_label': 'Save Changes'
    })


@librarian_required
def delete_category(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        cat_name = cat.name
        cat.delete()
        messages.success(request, f"Category '{cat_name}' deleted.")
        return redirect('manage_categories')
    return render(request, 'librarian/confirm_delete.html', {'object': cat, 'type': 'Category', 'cancel_url': 'manage_categories'})


@librarian_required
def manage_authors(request):
    authors = Author.objects.annotate(num_books=Count('books')).order_by('name')
    if request.method == 'POST':
        form = AuthorForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "New author added!")
            return redirect('manage_authors')
    else:
        form = AuthorForm()

    return render(request, 'librarian/manage_taxonomy.html', {
        'items': authors,
        'form': form,
        'page_title': 'Authors Management',
        'page_subtitle': 'Manage book authors and link titles to author records',
        'list_title': 'Registered Authors',
        'form_title': 'Add New Author',
        'icon_class': 'bi-pen',
        'edit_url_name': 'edit_author',
        'delete_url_name': 'delete_author',
        'is_author': True,
    })


@librarian_required
def edit_author(request, pk):
    author = get_object_or_404(Author, pk=pk)
    if request.method == 'POST':
        form = AuthorForm(request.POST, instance=author)
        if form.is_valid():
            form.save()
            messages.success(request, f"Author '{author.name}' updated!")
            return redirect('manage_authors')
    else:
        form = AuthorForm(instance=author)
    return render(request, 'librarian/form_page.html', {
        'form': form, 'title': f"Edit Author: {author.name}", 'back_url': 'manage_authors', 'submit_label': 'Save Changes'
    })


@librarian_required
def delete_author(request, pk):
    author = get_object_or_404(Author, pk=pk)
    if request.method == 'POST':
        name = author.name
        author.delete()
        messages.success(request, f"Author '{name}' deleted.")
        return redirect('manage_authors')
    return render(request, 'librarian/confirm_delete.html', {'object': author, 'type': 'Author', 'cancel_url': 'manage_authors'})


@librarian_required
def reports_dashboard(request):
    today = timezone.now().date()
    total_books = Book.objects.count()
    total_copies = Book.objects.aggregate(Sum('total_copies'))['total_copies__sum'] or 0
    available_copies = Book.objects.aggregate(Sum('available_copies'))['available_copies__sum'] or 0
    total_members = User.objects.filter(is_superuser=False).count()
    active_loans = IssueRecord.objects.filter(status='ISSUED').count()
    overdue_records = IssueRecord.objects.filter(status='ISSUED', due_date__lt=today).select_related('book', 'student', 'student__profile')
    fine_collected = IssueRecord.objects.filter(fine_paid=True).aggregate(Sum('fine_amount'))['fine_amount__sum'] or 0
    payments = PaymentTransaction.objects.filter(status='PAID').select_related('student', 'issue_record', 'issue_record__book')[:10]

    pending_fines = sum(r.effective_fine for r in IssueRecord.objects.filter(fine_paid=False))

    return render(request, 'librarian/reports.html', {
        'total_books': total_books,
        'total_copies': total_copies,
        'available_copies': available_copies,
        'total_members': total_members,
        'active_loans': active_loans,
        'overdue_records': overdue_records,
        'overdue_count': overdue_records.count(),
        'fine_collected': round(float(fine_collected), 2),
        'pending_fines': round(pending_fines, 2),
        'payments': payments,
    })


# ==============================================================================
# EXCEL & PDF REPORTS / RECEIPTS
# ==============================================================================

def _style_excel_header(ws, headers):
    ws.append(headers)
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")


def _auto_fit_columns(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val = str(cell.value or '')
            if len(val) > max_len:
                max_len = len(val)
        ws.column_dimensions[col_letter].width = min(max_len + 4, 45)


@librarian_required
def export_books_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Books Inventory"

    _style_excel_header(ws, [
        "ID", "Title", "Author", "ISBN", "Category",
        "Publisher", "Year", "Total Copies", "Available", "Shelf Location"
    ])

    for b in Book.objects.select_related('author', 'category').all():
        ws.append([
            b.id,
            b.title,
            b.author.name if b.author else "Unknown",
            b.isbn,
            b.category.name if b.category else "General",
            b.publisher,
            b.publication_year or "",
            b.total_copies,
            b.available_copies,
            b.shelf_location,
        ])

    _auto_fit_columns(ws)
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="library_books_inventory.xlsx"'
    wb.save(response)
    return response


@librarian_required
def export_records_excel(request):
    status_filter = request.GET.get('status', 'ALL')
    wb = Workbook()
    ws = wb.active
    ws.title = "Circulation Records"

    _style_excel_header(ws, [
        "Record ID", "Book Title", "ISBN", "Student Name", "Student ID",
        "Issue Date", "Due Date", "Return Date", "Status", "Fine (INR)", "Fine Paid", "Payment Method"
    ])

    records = IssueRecord.objects.select_related('book', 'student', 'student__profile').all()
    if status_filter == 'OVERDUE':
        records = records.filter(status='ISSUED', due_date__lt=timezone.now().date())
    elif status_filter == 'ISSUED':
        records = records.filter(status='ISSUED')
    elif status_filter == 'RETURNED':
        records = records.filter(status='RETURNED')

    for r in records:
        profile = getattr(r.student, 'profile', None)
        ws.append([
            r.id,
            r.book.title,
            r.book.isbn,
            r.student.get_full_name() or r.student.username,
            profile.student_id if profile else "",
            r.issue_date.strftime("%Y-%m-%d"),
            r.due_date.strftime("%Y-%m-%d"),
            r.return_date.strftime("%Y-%m-%d") if r.return_date else "Not Returned",
            "OVERDUE" if r.is_overdue else r.status,
            float(r.effective_fine),
            "YES" if r.fine_paid else "NO",
            r.payment_method or "-",
        ])

    _auto_fit_columns(ws)
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="library_records_{status_filter.lower()}.xlsx"'
    wb.save(response)
    return response


@librarian_required
def export_overdue_pdf(request):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), topMargin=30, bottomMargin=30)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("MCA Central Library - Overdue & Fine Summary Report", styles['Title']))
    elements.append(Paragraph(f"Generated on: {timezone.now().strftime('%d %b %Y, %I:%M %p')}", styles['Normal']))
    elements.append(Spacer(1, 14))

    today = timezone.now().date()
    records = IssueRecord.objects.select_related('book', 'student', 'student__profile').filter(
        status='ISSUED', due_date__lt=today
    ).order_by('due_date')

    data = [["ID", "Student Name", "Student ID", "Book Title", "Issue Date", "Due Date", "Days Late", "Fine (Rs.)"]]
    total_fine = 0.0
    for r in records:
        profile = getattr(r.student, 'profile', None)
        fine = r.effective_fine
        total_fine += fine
        data.append([
            f"#{r.id}",
            (r.student.get_full_name() or r.student.username)[:24],
            profile.student_id if profile else "-",
            r.book.title[:34],
            r.issue_date.strftime("%d-%m-%Y"),
            r.due_date.strftime("%d-%m-%Y"),
            str(r.calculate_overdue_days()),
            f"Rs. {fine:.2f}",
        ])

    if len(data) == 1:
        elements.append(Paragraph("No overdue books at this time.", styles['Heading3']))
    else:
        data.append(["", "", "", "", "", "", "TOTAL:", f"Rs. {total_fine:.2f}"])
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f1f5f9')]),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#fee2e2')),
        ]))
        elements.append(table)

    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="overdue_fines_report.pdf"'
    response.write(pdf)
    return response


def export_receipt_pdf(request, record_id):
    if not request.user.is_authenticated:
        return HttpResponse("Unauthorized", status=401)

    record = get_object_or_404(IssueRecord, pk=record_id)
    if not is_librarian(request.user) and record.student != request.user:
        return HttpResponse("Forbidden", status=403)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    elements = []

    profile = getattr(record.student, 'profile', None)
    elements.append(Paragraph("MCA Central Library - Official Loan / Fine Receipt", styles['Title']))
    elements.append(Paragraph(f"Receipt Generated: {timezone.now().strftime('%d %b %Y, %I:%M %p')}", styles['Normal']))
    elements.append(Spacer(1, 18))

    rows = [
        ["Transaction ID", f"#TX-{record.id}"],
        ["Student Name", record.student.get_full_name() or record.student.username],
        ["Student ID", profile.student_id if profile else "N/A"],
        ["Book Title", record.book.title],
        ["ISBN", record.book.isbn],
        ["Issue Date", record.issue_date.strftime("%d %b %Y")],
        ["Due Date", record.due_date.strftime("%d %b %Y")],
        ["Return Date", record.return_date.strftime("%d %b %Y") if record.return_date else "Not Returned Yet"],
        ["Status", "OVERDUE" if record.is_overdue else record.status],
        ["Fine Amount", f"Rs. {record.effective_fine:.2f}"],
        ["Payment Status", "PAID" if record.fine_paid else "UNPAID"],
        ["Payment Method", record.payment_method or "N/A"],
        ["Payment Reference ID", record.payment_id or "N/A"],
    ]

    table = Table(rows, colWidths=[160, 320])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f1f5f9')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(table)

    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="library_receipt_TX{record.id}.pdf"'
    response.write(pdf)
    return response
