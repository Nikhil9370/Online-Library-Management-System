import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def migrate_authors_forward(apps, schema_editor):
    Book = apps.get_model('library', 'Book')
    Author = apps.get_model('library', 'Author')
    for book in Book.objects.all():
        raw_name = (book.author or '').strip()
        if raw_name:
            author_obj, _ = Author.objects.get_or_create(name=raw_name)
            book.author_fk = author_obj
            book.save(update_fields=['author_fk'])


def migrate_authors_backward(apps, schema_editor):
    Book = apps.get_model('library', 'Book')
    for book in Book.objects.select_related('author_fk').all():
        book.author = book.author_fk.name if book.author_fk else ''
        book.save(update_fields=['author'])


class Migration(migrations.Migration):

    dependencies = [
        ('library', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Author',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, unique=True)),
                ('bio', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['name'],
            },
        ),
        migrations.AddField(
            model_name='book',
            name='author_fk',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='books_temp', to='library.author'),
        ),
        migrations.RunPython(migrate_authors_forward, migrate_authors_backward),
        migrations.RemoveField(
            model_name='book',
            name='author',
        ),
        migrations.RenameField(
            model_name='book',
            old_name='author_fk',
            new_name='author',
        ),
        migrations.AlterField(
            model_name='book',
            name='author',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='books', to='library.author'),
        ),
        migrations.AddField(
            model_name='issuerecord',
            name='paid_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='issuerecord',
            name='payment_id',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='issuerecord',
            name='payment_method',
            field=models.CharField(blank=True, max_length=30),
        ),
        migrations.AddField(
            model_name='issuerecord',
            name='reminder_sent_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name='PaymentTransaction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('amount', models.DecimalField(decimal_places=2, max_digits=8)),
                ('razorpay_order_id', models.CharField(max_length=100, unique=True)),
                ('razorpay_payment_id', models.CharField(blank=True, max_length=100)),
                ('razorpay_signature', models.CharField(blank=True, max_length=200)),
                ('method', models.CharField(default='RAZORPAY_TEST', max_length=30)),
                ('status', models.CharField(choices=[('CREATED', 'Created'), ('PAID', 'Paid'), ('FAILED', 'Failed')], default='CREATED', max_length=20)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('issue_record', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payments', to='library.issuerecord')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='fine_payments', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]
