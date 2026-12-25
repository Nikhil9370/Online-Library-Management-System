from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from library import views

urlpatterns = [
    # Django Admin & REST API
    path('django-admin/', admin.site.urls),
    path('api/', include('library.api')),
    path('api-auth/', include('rest_framework.urls')),

    # Public & Authentication
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('change-password/', views.change_password, name='change_password'),
    path('dashboard/', views.dashboard_redirect, name='dashboard'),

    # Password Reset Flow
    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='auth/auth_form.html',
        email_template_name='auth/password_reset_email.html',
        subject_template_name='auth/password_reset_subject.txt',
        extra_context={
            'page_title': 'Forgot Password',
            'heading': 'Reset Password',
            'subtitle': 'Enter your registered email address to receive a password reset link.',
            'icon_class': 'bi-envelope-paper',
            'submit_label': 'Send Password Reset Link',
            'show_login_link': True,
        }
    ), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='auth/status_card.html',
        extra_context={
            'page_title': 'Reset Link Sent',
            'heading': 'Check Your Email',
            'icon_class': 'bi-envelope-check-fill',
            'message': 'If an account exists for the email you entered, a password reset link has been sent. (In local development mode, check your Django terminal console for the reset link.)',
            'button_text': 'Return to Sign In',
        }
    ), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='auth/auth_form.html',
        extra_context={
            'page_title': 'Set New Password',
            'heading': 'Set New Password',
            'subtitle': 'Enter and confirm your new password below.',
            'icon_class': 'bi-key-fill',
            'submit_label': 'Save New Password',
        }
    ), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='auth/status_card.html',
        extra_context={
            'page_title': 'Password Reset Complete',
            'heading': 'Password Reset Successful!',
            'icon_class': 'bi-check-circle-fill',
            'message': 'Your password has been changed. You can now sign in with your new password.',
            'button_text': 'Sign In Now',
        }
    ), name='password_reset_complete'),

    # Student Portal
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('catalog/', views.book_catalog, name='book_catalog'),
    path('book/<int:pk>/', views.book_detail, name='book_detail'),
    path('book/<int:pk>/reserve/', views.reserve_book, name='reserve_book'),
    path('book/<int:pk>/notify/', views.notify_when_available, name='notify_when_available'),
    path('notifications/check/', views.check_stock_alerts, name='check_stock_alerts'),
    path('notifications/<int:pk>/dismiss/', views.dismiss_stock_alert, name='dismiss_stock_alert'),
    path('reservation/<int:pk>/cancel/', views.cancel_reservation, name='cancel_reservation'),
    path('loan/<int:record_id>/renew/', views.renew_book, name='renew_book'),
    path('student/my-loans/', views.my_loans, name='my_loans'),
    path('student/profile/', views.student_profile, name='student_profile'),

    # Fine Payment (Razorpay Test Mode) & Receipt PDF
    path('fine/<int:record_id>/pay/', views.pay_fine_checkout, name='pay_fine_checkout'),
    path('fine/<int:record_id>/verify/', views.verify_fine_payment, name='verify_fine_payment'),
    path('receipt/<int:record_id>/pdf/', views.export_receipt_pdf, name='export_receipt_pdf'),

    # Librarian / Admin Portal
    path('admin-portal/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-portal/books/', views.manage_books, name='manage_books'),
    path('admin-portal/books/add/', views.add_book, name='add_book'),
    path('admin-portal/books/<int:pk>/edit/', views.edit_book, name='edit_book'),
    path('admin-portal/books/<int:pk>/delete/', views.delete_book, name='delete_book'),

    path('admin-portal/issue/', views.issue_book, name='issue_book'),
    path('admin-portal/return/<int:record_id>/', views.return_book_process, name='return_book_process'),
    path('admin-portal/records/', views.issue_records, name='issue_records'),
    path('admin-portal/records/<int:record_id>/pay-fine/', views.mark_fine_paid, name='mark_fine_paid'),
    path('admin-portal/records/<int:record_id>/remind/', views.send_due_reminder, name='send_due_reminder'),
    path('admin-portal/reminders/send-all/', views.send_bulk_due_reminders, name='send_bulk_due_reminders'),

    path('admin-portal/students/', views.students_list, name='students_list'),
    path('admin-portal/students/add/', views.add_student, name='add_student'),
    path('admin-portal/students/<int:user_id>/', views.student_detail, name='student_detail'),

    path('admin-portal/reservations/', views.reservations_list, name='reservations_list'),
    path('admin-portal/reservations/<int:pk>/<str:new_status>/', views.update_reservation_status, name='update_reservation_status'),

    path('admin-portal/categories/', views.manage_categories, name='manage_categories'),
    path('admin-portal/categories/<int:pk>/edit/', views.edit_category, name='edit_category'),
    path('admin-portal/categories/<int:pk>/delete/', views.delete_category, name='delete_category'),

    path('admin-portal/authors/', views.manage_authors, name='manage_authors'),
    path('admin-portal/authors/<int:pk>/edit/', views.edit_author, name='edit_author'),
    path('admin-portal/authors/<int:pk>/delete/', views.delete_author, name='delete_author'),

    # Reports (Excel & PDF)
    path('admin-portal/reports/', views.reports_dashboard, name='reports_dashboard'),
    path('admin-portal/reports/books.xlsx', views.export_books_excel, name='export_books_excel'),
    path('admin-portal/reports/records.xlsx', views.export_records_excel, name='export_records_excel'),
    path('admin-portal/reports/overdue.pdf', views.export_overdue_pdf, name='export_overdue_pdf'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
