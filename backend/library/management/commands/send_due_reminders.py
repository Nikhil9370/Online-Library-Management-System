from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from library.models import IssueRecord
from library.views import send_record_due_email


class Command(BaseCommand):
    help = "Send email reminders for overdue books or books due within 2 days"

    def handle(self, *args, **options):
        cutoff = timezone.now().date() + timedelta(days=2)
        records = IssueRecord.objects.filter(
            status='ISSUED', due_date__lte=cutoff
        ).select_related('book', 'student')

        count = 0
        for rec in records:
            send_record_due_email(rec, fail_silently=False)
            count += 1

        self.stdout.write(self.style.SUCCESS(f"Dispatched {count} due-date reminder email(s)."))
