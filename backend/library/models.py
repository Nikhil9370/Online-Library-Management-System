from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from datetime import timedelta
from django.conf import settings


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']

    def __str__(self):
        return self.name


class Author(models.Model):
    name = models.CharField(max_length=200, unique=True)
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Book(models.Model):
    title = models.CharField(max_length=200)
    author = models.ForeignKey(Author, on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    isbn = models.CharField(max_length=30, unique=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    publisher = models.CharField(max_length=150, blank=True)
    publication_year = models.PositiveIntegerField(null=True, blank=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    shelf_location = models.CharField(max_length=50, blank=True, help_text="e.g. Rack B, Shelf 3")
    description = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to='book_covers/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        author_name = self.author.name if self.author else "Unknown Author"
        return f"{self.title} by {author_name}"

    @property
    def is_available(self):
        return self.available_copies > 0

    @property
    def borrowed_count(self):
        return max(0, self.total_copies - self.available_copies)


class StudentProfile(models.Model):
    ROLE_CHOICES = [
        ('STUDENT', 'Student'),
        ('LIBRARIAN', 'Librarian / Admin'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    student_id = models.CharField(max_length=30, unique=True)
    phone = models.CharField(max_length=20, blank=True)
    department = models.CharField(max_length=100, default='MCA (Computer Applications)')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='STUDENT')
    max_books_allowed = models.PositiveIntegerField(default=3)
    address = models.TextField(blank=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.student_id})"

    @property
    def is_librarian(self):
        return self.role == 'LIBRARIAN' or self.user.is_superuser or self.user.is_staff

    @property
    def active_loans_count(self):
        return self.user.borrowed_records.filter(status='ISSUED').count()

    @property
    def can_borrow(self):
        return self.active_loans_count < self.max_books_allowed

    @property
    def total_unpaid_fine(self):
        records = self.user.borrowed_records.filter(fine_paid=False)
        total = sum(r.effective_fine for r in records)
        return round(total, 2)


class IssueRecord(models.Model):
    STATUS_CHOICES = [
        ('ISSUED', 'Issued'),
        ('RETURNED', 'Returned'),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='issue_records')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='borrowed_records')
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='issued_by_records')
    issue_date = models.DateField(default=timezone.now)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ISSUED')
    fine_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    fine_paid = models.BooleanField(default=False)
    payment_id = models.CharField(max_length=100, blank=True)
    payment_method = models.CharField(max_length=30, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-issue_date', '-id']

    def __str__(self):
        return f"{self.book.title} issued to {self.student.username} (Due: {self.due_date})"

    def save(self, *args, **kwargs):
        if not self.due_date and not self.pk:
            loan_days = getattr(settings, 'LIBRARY_LOAN_PERIOD_DAYS', 14)
            self.due_date = timezone.now().date() + timedelta(days=loan_days)
        super().save(*args, **kwargs)

    def calculate_overdue_days(self):
        compare_date = self.return_date if self.return_date else timezone.now().date()
        if compare_date > self.due_date:
            return (compare_date - self.due_date).days
        return 0

    def calculate_current_fine(self):
        if self.status == 'RETURNED' and self.fine_amount > 0:
            return float(self.fine_amount)
        overdue_days = self.calculate_overdue_days()
        rate = getattr(settings, 'LIBRARY_FINE_PER_DAY', 5)
        return float(overdue_days * rate)

    @property
    def is_overdue(self):
        return self.calculate_overdue_days() > 0 and self.status == 'ISSUED'

    @property
    def effective_fine(self):
        if self.status == 'RETURNED':
            return float(self.fine_amount)
        return self.calculate_current_fine()


class PaymentTransaction(models.Model):
    STATUS_CHOICES = [
        ('CREATED', 'Created'),
        ('PAID', 'Paid'),
        ('FAILED', 'Failed'),
    ]

    issue_record = models.ForeignKey(IssueRecord, on_delete=models.CASCADE, related_name='payments')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='fine_payments')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    razorpay_signature = models.CharField(max_length=200, blank=True)
    method = models.CharField(max_length=30, default='RAZORPAY_TEST')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='CREATED')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.razorpay_order_id} - ₹{self.amount} ({self.status})"


class BookReservation(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved / Ready for Pickup'),
        ('FULFILLED', 'Fulfilled'),
        ('CANCELLED', 'Cancelled'),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reservations')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reservations')
    request_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-request_date']

    def __str__(self):
        return f"Reservation: {self.book.title} by {self.student.username} ({self.status})"


class StockNotification(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='stock_notifications')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='stock_notifications')
    created_at = models.DateTimeField(auto_now_add=True)
    is_seen = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"StockAlert: {self.book.title} -> {self.student.username} (seen={self.is_seen})"


@receiver(post_save, sender=User)
def create_or_save_user_profile(sender, instance, created, **kwargs):
    if created:
        student_id = f"STU-{instance.id:04d}"
        role = 'LIBRARIAN' if (instance.is_superuser or instance.is_staff) else 'STUDENT'
        StudentProfile.objects.create(user=instance, student_id=student_id, role=role)
    else:
        if hasattr(instance, 'profile'):
            instance.profile.save()
