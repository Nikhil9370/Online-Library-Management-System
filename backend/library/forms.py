from django import forms
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from .models import Book, Category, Author, StudentProfile, IssueRecord, BookReservation


class StudentRegistrationForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Create a password'}),
        help_text="Password must be at least 4 characters."
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm your password'})
    )
    student_id = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. MCA-2026-042'})
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Contact phone number'})
    )
    department = forms.CharField(
        max_length=100,
        initial='MCA (Computer Applications)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Department / Program'})
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose username'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@college.edu'}),
        }

    def clean_student_id(self):
        sid = self.cleaned_data.get('student_id')
        if StudentProfile.objects.filter(student_id=sid).exists():
            raise forms.ValidationError("This Student ID is already registered.")
        return sid

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password')
        p2 = cleaned_data.get('confirm_password')
        if p1 and p2 and p1 != p2:
            self.add_error('confirm_password', "Passwords do not match.")
        return cleaned_data


class BookForm(forms.ModelForm):
    new_author = forms.CharField(
        max_length=200,
        required=False,
        label="Or Add New Author Name",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Type new author if not in dropdown'})
    )

    class Meta:
        model = Book
        fields = [
            'title', 'author', 'isbn', 'category', 'publisher',
            'publication_year', 'total_copies', 'available_copies',
            'shelf_location', 'description', 'cover_image'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Book Title'}),
            'author': forms.Select(attrs={'class': 'form-select'}),
            'isbn': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ISBN (e.g. 978-0131103627)'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'publisher': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Publisher'}),
            'publication_year': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Year'}),
            'total_copies': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'available_copies': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'shelf_location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Rack A-2, Shelf 3'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Brief book summary or topics covered...'}),
            'cover_image': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        total = cleaned_data.get('total_copies')
        available = cleaned_data.get('available_copies')
        author = cleaned_data.get('author')
        new_author = (cleaned_data.get('new_author') or '').strip()

        if not author and not new_author:
            self.add_error('author', "Please select an existing author or type a new author name.")

        if total is not None and available is not None:
            if available > total:
                self.add_error('available_copies', "Available copies cannot exceed total copies.")
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        new_author = (self.cleaned_data.get('new_author') or '').strip()
        if new_author:
            author_obj, _ = Author.objects.get_or_create(name=new_author)
            instance.author = author_obj
        if commit:
            instance.save()
        return instance


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Category Name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Description...'}),
        }


class AuthorForm(forms.ModelForm):
    class Meta:
        model = Author
        fields = ['name', 'bio']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Author Full Name(s)'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional short biography...'}),
        }


class IssueBookForm(forms.Form):
    student = forms.ModelChoiceField(
        queryset=User.objects.filter(is_superuser=False, is_active=True),
        label="Select Student / Member",
        widget=forms.Select(attrs={'class': 'form-select select2'})
    )
    book = forms.ModelChoiceField(
        queryset=Book.objects.filter(available_copies__gt=0),
        label="Select Book (Available only)",
        widget=forms.Select(attrs={'class': 'form-select select2'})
    )
    due_date = forms.DateField(
        label="Due Date",
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    remarks = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional remarks (e.g. edition note)'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.initial.get('due_date'):
            loan_days = getattr(settings, 'LIBRARY_LOAN_PERIOD_DAYS', 14)
            self.initial['due_date'] = (timezone.now() + timedelta(days=loan_days)).date()

    def clean(self):
        cleaned_data = super().clean()
        student = cleaned_data.get('student')
        book = cleaned_data.get('book')

        if student:
            profile = getattr(student, 'profile', None)
            if profile and not profile.can_borrow:
                raise forms.ValidationError(
                    f"Student {student.get_full_name() or student.username} has reached the maximum borrowing limit ({profile.max_books_allowed} books)."
                )
            if book and IssueRecord.objects.filter(student=student, book=book, status='ISSUED').exists():
                raise forms.ValidationError(
                    f"Student already has an active copy of '{book.title}' issued."
                )

        if book and book.available_copies <= 0:
            raise forms.ValidationError(f"'{book.title}' is currently out of stock.")

        return cleaned_data


class ReturnBookProcessForm(forms.Form):
    return_date = forms.DateField(
        initial=timezone.now,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    fine_amount = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        initial=0.00,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.50'})
    )
    fine_paid = forms.BooleanField(
        required=False,
        label="Fine Paid in Full",
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    remarks = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Condition on return, waiver note, etc.'})
    )
