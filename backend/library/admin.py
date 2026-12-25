from django.contrib import admin
from .models import Category, Author, Book, StudentProfile, IssueRecord, BookReservation, PaymentTransaction, StockNotification


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name',)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'isbn', 'category', 'total_copies', 'available_copies', 'shelf_location')
    list_filter = ('category', 'author', 'publication_year')
    search_fields = ('title', 'author__name', 'isbn')
    list_editable = ('total_copies', 'available_copies', 'shelf_location')


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'student_id', 'department', 'role', 'phone', 'max_books_allowed')
    list_filter = ('role', 'department')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'student_id', 'phone')


@admin.register(IssueRecord)
class IssueRecordAdmin(admin.ModelAdmin):
    list_display = ('book', 'student', 'issue_date', 'due_date', 'return_date', 'status', 'fine_amount', 'fine_paid', 'payment_method')
    list_filter = ('status', 'fine_paid', 'payment_method', 'issue_date', 'due_date')
    search_fields = ('book__title', 'student__username', 'student__profile__student_id', 'payment_id')


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ('razorpay_order_id', 'razorpay_payment_id', 'student', 'issue_record', 'amount', 'method', 'status', 'created_at')
    list_filter = ('status', 'method', 'created_at')
    search_fields = ('razorpay_order_id', 'razorpay_payment_id', 'student__username')


@admin.register(BookReservation)
class BookReservationAdmin(admin.ModelAdmin):
    list_display = ('book', 'student', 'request_date', 'status')
    list_filter = ('status', 'request_date')
    search_fields = ('book__title', 'student__username')


@admin.register(StockNotification)
class StockNotificationAdmin(admin.ModelAdmin):
    list_display = ('book', 'student', 'created_at', 'is_seen')
    list_filter = ('is_seen', 'created_at')
    search_fields = ('book__title', 'student__username')
