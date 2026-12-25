from django.urls import path, include
from django.db.models import Q, Sum
from django.utils import timezone
from rest_framework import serializers, viewsets, permissions
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter
from rest_framework.views import APIView

from .models import Category, Author, Book, IssueRecord, BookReservation, StudentProfile


class IsLibrarianOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        u = request.user
        if not u or not u.is_authenticated:
            return False
        return u.is_staff or u.is_superuser or (hasattr(u, 'profile') and u.profile.is_librarian)


class IsLibrarianOrOwner(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        u = request.user
        if u.is_staff or u.is_superuser or (hasattr(u, 'profile') and u.profile.is_librarian):
            return True
        return getattr(obj, 'student', None) == u


class CategorySerializer(serializers.ModelSerializer):
    book_count = serializers.IntegerField(source='books.count', read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'book_count']


class AuthorSerializer(serializers.ModelSerializer):
    book_count = serializers.IntegerField(source='books.count', read_only=True)

    class Meta:
        model = Author
        fields = ['id', 'name', 'bio', 'book_count']


class BookSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    is_available = serializers.BooleanField(read_only=True)

    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'author_name', 'isbn', 'category', 'category_name',
            'publisher', 'publication_year', 'total_copies', 'available_copies',
            'is_available', 'shelf_location', 'description', 'cover_image'
        ]


class IssueRecordSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='book.title', read_only=True)
    student_username = serializers.CharField(source='student.username', read_only=True)
    overdue_days = serializers.IntegerField(source='calculate_overdue_days', read_only=True)
    effective_fine = serializers.FloatField(read_only=True)

    class Meta:
        model = IssueRecord
        fields = [
            'id', 'book', 'book_title', 'student', 'student_username',
            'issue_date', 'due_date', 'return_date', 'status',
            'overdue_days', 'effective_fine', 'fine_amount', 'fine_paid',
            'payment_id', 'payment_method'
        ]


class BookReservationSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='book.title', read_only=True)
    student_username = serializers.CharField(source='student.username', read_only=True)

    class Meta:
        model = BookReservation
        fields = ['id', 'book', 'book_title', 'student', 'student_username', 'request_date', 'status', 'notes']
        read_only_fields = ['student', 'request_date']


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsLibrarianOrReadOnly]


class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [IsLibrarianOrReadOnly]


class BookViewSet(viewsets.ModelViewSet):
    serializer_class = BookSerializer
    permission_classes = [IsLibrarianOrReadOnly]

    def get_queryset(self):
        qs = Book.objects.select_related('author', 'category').all()
        q = self.request.query_params.get('q', '').strip()
        category = self.request.query_params.get('category')
        author = self.request.query_params.get('author')
        available = self.request.query_params.get('available')

        if q:
            qs = qs.filter(
                Q(title__icontains=q) |
                Q(author__name__icontains=q) |
                Q(isbn__icontains=q)
            )
        if category:
            qs = qs.filter(category_id=category)
        if author:
            qs = qs.filter(author_id=author)
        if available == '1':
            qs = qs.filter(available_copies__gt=0)
        return qs


class IssueRecordViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = IssueRecordSerializer
    permission_classes = [IsLibrarianOrOwner]

    def get_queryset(self):
        u = self.request.user
        qs = IssueRecord.objects.select_related('book', 'student').all()
        if not (u.is_staff or u.is_superuser or (hasattr(u, 'profile') and u.profile.is_librarian)):
            qs = qs.filter(student=u)
        status_param = self.request.query_params.get('status')
        if status_param == 'OVERDUE':
            qs = qs.filter(status='ISSUED', due_date__lt=timezone.now().date())
        elif status_param in ('ISSUED', 'RETURNED'):
            qs = qs.filter(status=status_param)
        return qs


class BookReservationViewSet(viewsets.ModelViewSet):
    serializer_class = BookReservationSerializer
    permission_classes = [IsLibrarianOrOwner]

    def get_queryset(self):
        u = self.request.user
        qs = BookReservation.objects.select_related('book', 'student').all()
        if not (u.is_staff or u.is_superuser or (hasattr(u, 'profile') and u.profile.is_librarian)):
            qs = qs.filter(student=u)
        return qs

    def perform_create(self, serializer):
        serializer.save(student=self.request.user)


class DashboardStatsAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        total_books = Book.objects.count()
        total_copies = Book.objects.aggregate(Sum('total_copies'))['total_copies__sum'] or 0
        available_copies = Book.objects.aggregate(Sum('available_copies'))['available_copies__sum'] or 0
        active_loans = IssueRecord.objects.filter(status='ISSUED').count()
        overdue_loans = IssueRecord.objects.filter(status='ISSUED', due_date__lt=timezone.now().date()).count()
        total_authors = Author.objects.count()
        total_categories = Category.objects.count()
        total_members = StudentProfile.objects.filter(role='STUDENT').count()

        return Response({
            'total_books': total_books,
            'total_copies': total_copies,
            'available_copies': available_copies,
            'active_loans': active_loans,
            'overdue_loans': overdue_loans,
            'total_authors': total_authors,
            'total_categories': total_categories,
            'total_members': total_members,
        })


router = DefaultRouter()
router.register(r'books', BookViewSet, basename='api-book')
router.register(r'categories', CategoryViewSet, basename='api-category')
router.register(r'authors', AuthorViewSet, basename='api-author')
router.register(r'records', IssueRecordViewSet, basename='api-record')
router.register(r'reservations', BookReservationViewSet, basename='api-reservation')

urlpatterns = [
    path('', include(router.urls)),
    path('stats/', DashboardStatsAPIView.as_view(), name='api-stats'),
]
