from datetime import timedelta
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.core import mail
from django.utils import timezone
from django.urls import reverse

from .models import Category, Author, Book, IssueRecord, BookReservation, PaymentTransaction, StockNotification


class LibrarySystemTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser('admin', 'admin@college.edu', 'admin123')
        self.student = User.objects.create_user('student_test', 'student@college.edu', 'pass123', first_name='Test', last_name='Student')
        self.student.profile.student_id = 'MCA-TEST-01'
        self.student.profile.save()

        self.cat = Category.objects.create(name='Algorithms')
        self.author = Author.objects.create(name='Thomas Cormen')
        self.book = Book.objects.create(
            title='Introduction to Algorithms',
            author=self.author,
            isbn='978-0262033848',
            category=self.cat,
            total_copies=3,
            available_copies=3,
            shelf_location='Rack A-1'
        )

    def test_public_and_portal_pages(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        self.assertEqual(self.client.get('/catalog/').status_code, 200)
        self.assertEqual(self.client.get(f'/book/{self.book.id}/').status_code, 200)
        self.assertEqual(self.client.get('/login/').status_code, 200)
        self.assertEqual(self.client.get('/register/').status_code, 200)
        self.assertEqual(self.client.get('/password-reset/').status_code, 200)
        self.assertEqual(self.client.get('/password-reset/done/').status_code, 200)

        self.client.force_login(self.student)
        self.assertEqual(self.client.get('/student/dashboard/').status_code, 200)
        self.assertEqual(self.client.get('/student/my-loans/').status_code, 200)
        self.assertEqual(self.client.get('/student/profile/').status_code, 200)
        self.assertEqual(self.client.get('/change-password/').status_code, 200)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get('/admin-portal/dashboard/').status_code, 200)
        self.assertEqual(self.client.get('/admin-portal/books/').status_code, 200)
        self.assertEqual(self.client.get('/admin-portal/authors/').status_code, 200)
        self.assertEqual(self.client.get(f'/admin-portal/authors/{self.author.id}/edit/').status_code, 200)
        self.assertEqual(self.client.get('/admin-portal/categories/').status_code, 200)
        self.assertEqual(self.client.get(f'/admin-portal/categories/{self.cat.id}/edit/').status_code, 200)
        self.assertEqual(self.client.get('/admin-portal/students/').status_code, 200)
        self.assertEqual(self.client.get('/admin-portal/students/add/').status_code, 200)
        self.assertEqual(self.client.get('/admin-portal/reports/').status_code, 200)

    def test_issue_return_and_fine_calculation(self):
        self.client.force_login(self.admin)
        due = timezone.now().date() + timedelta(days=14)
        resp = self.client.post(reverse('issue_book'), {
            'student': self.student.id,
            'book': self.book.id,
            'due_date': due.strftime('%Y-%m-%d'),
            'remarks': 'Test issue'
        })
        self.assertEqual(resp.status_code, 302)
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 2)

        record = IssueRecord.objects.get(book=self.book, student=self.student)
        # Simulate 6 days overdue
        record.due_date = timezone.now().date() - timedelta(days=6)
        record.fine_amount = 30.00
        record.save()
        self.assertTrue(record.is_overdue)
        self.assertEqual(record.calculate_overdue_days(), 6)
        self.assertEqual(record.effective_fine, 30.0)
        # Ensure total_unpaid_fine does not double count
        self.assertEqual(self.student.profile.total_unpaid_fine, 30.0)

        # Return book
        resp_ret = self.client.post(reverse('return_book_process', args=[record.id]), {
            'return_date': timezone.now().date().strftime('%Y-%m-%d'),
            'fine_amount': '30.00',
            'fine_paid': 'on',
            'remarks': 'Good condition'
        })
        self.assertEqual(resp_ret.status_code, 302)
        self.book.refresh_from_db()
        record.refresh_from_db()
        self.assertEqual(self.book.available_copies, 3)
        self.assertEqual(record.status, 'RETURNED')
        self.assertTrue(record.fine_paid)

    def test_book_renewal_and_reservation_cancel(self):
        due = timezone.now().date() + timedelta(days=5)
        record = IssueRecord.objects.create(
            book=self.book, student=self.student, issued_by=self.admin, due_date=due
        )
        self.client.force_login(self.student)
        self.client.get(reverse('renew_book', args=[record.id]))
        record.refresh_from_db()
        self.assertEqual(record.due_date, due + timedelta(days=7))

        # Reservation & Cancel
        book2 = Book.objects.create(
            title='Clean Code', author=self.author, isbn='978-0132350884', category=self.cat
        )
        self.client.get(reverse('reserve_book', args=[book2.id]))
        res = BookReservation.objects.get(book=book2, student=self.student)
        self.assertEqual(res.status, 'PENDING')
        self.client.get(reverse('cancel_reservation', args=[res.id]))
        res.refresh_from_db()
        self.assertEqual(res.status, 'CANCELLED')

    def test_razorpay_test_mode_fine_payment(self):
        record = IssueRecord.objects.create(
            book=self.book,
            student=self.student,
            issued_by=self.admin,
            due_date=timezone.now().date() - timedelta(days=4),
        )
        self.client.force_login(self.student)
        checkout_resp = self.client.get(reverse('pay_fine_checkout', args=[record.id]))
        self.assertEqual(checkout_resp.status_code, 200)
        tx = PaymentTransaction.objects.get(issue_record=record)

        verify_resp = self.client.post(reverse('verify_fine_payment', args=[record.id]), {
            'razorpay_order_id': tx.razorpay_order_id,
            'test_method': 'UPI (Razorpay Test)',
        })
        self.assertEqual(verify_resp.status_code, 302)
        record.refresh_from_db()
        tx.refresh_from_db()
        self.assertTrue(record.fine_paid)
        self.assertEqual(record.payment_method, 'RAZORPAY_TEST')
        self.assertEqual(tx.status, 'PAID')

    def test_email_reminder_and_reports(self):
        record = IssueRecord.objects.create(
            book=self.book,
            student=self.student,
            issued_by=self.admin,
            due_date=timezone.now().date() - timedelta(days=3),
        )
        self.client.force_login(self.admin)

        # Email reminder
        self.client.get(reverse('send_due_reminder', args=[record.id]))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.book.title, mail.outbox[0].subject)

        # Excel & PDF exports
        r_books = self.client.get(reverse('export_books_excel'))
        self.assertEqual(r_books.status_code, 200)
        self.assertIn('spreadsheetml', r_books['Content-Type'])

        r_records = self.client.get(reverse('export_records_excel'))
        self.assertEqual(r_records.status_code, 200)

        r_pdf = self.client.get(reverse('export_overdue_pdf'))
        self.assertEqual(r_pdf.status_code, 200)
        self.assertEqual(r_pdf['Content-Type'], 'application/pdf')

        r_receipt = self.client.get(reverse('export_receipt_pdf', args=[record.id]))
        self.assertEqual(r_receipt.status_code, 200)
        self.assertEqual(r_receipt['Content-Type'], 'application/pdf')

    def test_rest_api_endpoints(self):
        self.assertEqual(self.client.get('/api/books/').status_code, 200)
        self.assertEqual(self.client.get('/api/authors/').status_code, 200)
        self.assertEqual(self.client.get('/api/categories/').status_code, 200)
        stats_resp = self.client.get('/api/stats/')
        self.assertEqual(stats_resp.status_code, 200)
        self.assertEqual(stats_resp.json()['total_books'], 1)
        self.assertEqual(stats_resp.json()['total_authors'], 1)

    def test_back_in_stock_notification_popup(self):
        # Set book out of stock
        self.book.available_copies = 0
        self.book.save()

        self.client.force_login(self.student)
        # Student requests notification when book becomes available
        resp = self.client.get(reverse('notify_when_available', args=[self.book.id]))
        self.assertEqual(resp.status_code, 302)
        alert = StockNotification.objects.get(book=self.book, student=self.student)
        self.assertFalse(alert.is_seen)

        # While still out of stock, no alert triggers
        check_resp = self.client.get(reverse('check_stock_alerts'))
        self.assertEqual(check_resp.json()['alerts'], [])

        # Book becomes available again (e.g., returned by another student)
        self.book.available_copies = 1
        self.book.save()

        # Live JSON check returns alert & page renders popup modal
        check_resp2 = self.client.get(reverse('check_stock_alerts'))
        alerts = check_resp2.json()['alerts']
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]['book_title'], self.book.title)

        page_resp = self.client.get(reverse('book_catalog'))
        self.assertContains(page_resp, 'Good News! Book Is Available Now')
        self.assertContains(page_resp, self.book.title)

        # Student dismisses alert
        self.client.get(reverse('dismiss_stock_alert', args=[alert.id]))
        alert.refresh_from_db()
        self.assertTrue(alert.is_seen)
        self.assertEqual(self.client.get(reverse('check_stock_alerts')).json()['alerts'], [])
