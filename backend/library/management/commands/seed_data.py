from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from library.models import Category, Author, Book, StudentProfile, IssueRecord, BookReservation


class Command(BaseCommand):
    help = "Seed expanded, realistic MCA library dataset (books, students, loans, overdue fines, reservations)"

    def handle(self, *args, **options):
        self.stdout.write("Starting expanded library database seeding...")

        # 1. Admin / Librarian Account
        admin_user, _ = User.objects.get_or_create(username="admin", defaults={
            'first_name': "Chief",
            'last_name': "Librarian",
            'email': "librarian@college.edu",
            'is_staff': True,
            'is_superuser': True
        })
        admin_user.set_password("admin123")
        admin_user.save()
        profile = admin_user.profile
        profile.role = 'LIBRARIAN'
        profile.student_id = "LIB-ADMIN-01"
        profile.department = "Central Library Staff"
        profile.save()

        # 2. Student Accounts (MCA Batch)
        students_data = [
            {
                'username': 'nkpatil',
                'first_name': 'Nikhil',
                'last_name': 'Patil',
                'email': 'nkpatil@college.edu',
                'password': 'patil123',
                'student_id': 'MCA-2026-001',
                'phone': '+91 98765 43210',
                'department': 'MCA (Master of Computer Applications)',
                'address': 'Room 204, Campus Hostel Block A'
            },
            {
                'username': 'student1',
                'first_name': 'Rahul',
                'last_name': 'Sharma',
                'email': 'rahul.s@college.edu',
                'password': 'pass123',
                'student_id': 'MCA-2026-015',
                'phone': '+91 98234 56789',
                'department': 'MCA (Master of Computer Applications)',
                'address': 'Sector 4, Green Avenue'
            },
            {
                'username': 'student2',
                'first_name': 'Pooja',
                'last_name': 'Deshmukh',
                'email': 'pooja.d@college.edu',
                'password': 'pass123',
                'student_id': 'MCA-2026-028',
                'phone': '+91 98345 67890',
                'department': 'MCA (Master of Computer Applications)',
                'address': 'Shivaji Nagar, Pune'
            },
            {
                'username': 'amit_k',
                'first_name': 'Amit',
                'last_name': 'Kulkarni',
                'email': 'amit.k@college.edu',
                'password': 'pass123',
                'student_id': 'MCA-2026-033',
                'phone': '+91 97654 32109',
                'department': 'MCA (Master of Computer Applications)',
                'address': 'Flat 302, Royal Residency'
            },
            {
                'username': 'sneha_p',
                'first_name': 'Sneha',
                'last_name': 'Patel',
                'email': 'sneha.p@college.edu',
                'password': 'pass123',
                'student_id': 'MCA-2026-045',
                'phone': '+91 99123 45678',
                'department': 'MCA (Master of Computer Applications)',
                'address': 'Girls Hostel 2, Room 108'
            },
            {
                'username': 'rohit_v',
                'first_name': 'Rohit',
                'last_name': 'Verma',
                'email': 'rohit.v@college.edu',
                'password': 'pass123',
                'student_id': 'MCA-2026-052',
                'phone': '+91 98456 78901',
                'department': 'MCA (Master of Computer Applications)',
                'address': 'MG Road, Pune'
            }
        ]

        created_students = {}
        for s in students_data:
            user, _ = User.objects.get_or_create(username=s['username'], defaults={
                'first_name': s['first_name'],
                'last_name': s['last_name'],
                'email': s['email']
            })
            user.set_password(s['password'])
            user.save()
            
            p = user.profile
            p.student_id = s['student_id']
            p.phone = s['phone']
            p.department = s['department']
            p.address = s['address']
            p.role = 'STUDENT'
            p.save()
            created_students[s['username']] = user

        self.stdout.write(f"Configured {len(created_students)} student profiles.")

        # 3. Academic Categories
        categories_data = [
            ("Data Structures & Algorithms", "Fundamental algorithms, asymptotic analysis, trees, graphs, sorting and searching."),
            ("Database Management Systems", "Relational models, SQL, normalization, transactions, ACID properties, and NoSQL."),
            ("Computer Networks & Security", "OSI model, TCP/IP, routing, network security, cryptography, and protocols."),
            ("Software Engineering & Agile", "SDLC models, Agile/Scrum, software testing, architecture, and design patterns."),
            ("Artificial Intelligence & ML", "Machine learning, neural networks, computer vision, deep learning, and NLP."),
            ("Cloud Computing & DevOps", "Docker, Kubernetes, AWS/Azure, CI/CD pipelines, and microservices."),
            ("Operating Systems", "Process scheduling, virtual memory, threads, synchronization, and storage management."),
            ("Web Development & Frameworks", "Full stack development, React, Django, Node.js, RESTful APIs, and modern UI."),
            ("Mobile Application Development", "Android development, Kotlin, Flutter, cross-platform apps, and mobile architecture."),
            ("Big Data & Data Science", "Data preprocessing, Hadoop, Spark, pandas, and data analytics.")
        ]

        cat_objs = {}
        for name, desc in categories_data:
            c, _ = Category.objects.get_or_create(name=name, defaults={'description': desc})
            cat_objs[name] = c

        # 4. Comprehensive MCA Textbooks Catalog (25 books)
        books_data = [
            # Data Structures & Algorithms
            {
                'title': 'Introduction to Algorithms (CLRS)',
                'author': 'Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest',
                'isbn': '978-0262033848',
                'category': cat_objs["Data Structures & Algorithms"],
                'publisher': 'MIT Press',
                'publication_year': 2022,
                'total_copies': 6,
                'available_copies': 4,
                'shelf_location': 'Rack DSA-01, Shelf 1',
                'description': 'The bible of computer science algorithms covering divide-and-conquer, dynamic programming, and greedy algorithms.'
            },
            {
                'title': 'Data Structures and Algorithm Analysis in C++',
                'author': 'Mark Allen Weiss',
                'isbn': '978-0132847377',
                'category': cat_objs["Data Structures & Algorithms"],
                'publisher': 'Pearson',
                'publication_year': 2020,
                'total_copies': 5,
                'available_copies': 4,
                'shelf_location': 'Rack DSA-01, Shelf 2',
                'description': 'In-depth coverage of fundamental data structures, memory structures, stacks, queues, trees, and hash tables.'
            },
            # Database Management Systems
            {
                'title': 'Database System Concepts',
                'author': 'Abraham Silberschatz, Henry F. Korth, S. Sudarshan',
                'isbn': '978-0078022159',
                'category': cat_objs["Database Management Systems"],
                'publisher': 'McGraw-Hill Education',
                'publication_year': 2020,
                'total_copies': 5,
                'available_copies': 3,
                'shelf_location': 'Rack DB-02, Shelf 1',
                'description': 'Standard reference for relational algebra, SQL, indexing, transaction recovery, concurrency, and distributed DBs.'
            },
            {
                'title': 'Fundamentals of Database Systems',
                'author': 'Ramez Elmasri, Shamkant B. Navathe',
                'isbn': '978-0133970777',
                'category': cat_objs["Database Management Systems"],
                'publisher': 'Pearson',
                'publication_year': 2021,
                'total_copies': 4,
                'available_copies': 3,
                'shelf_location': 'Rack DB-02, Shelf 2',
                'description': 'Detailed textbook on database design theory, normal forms 1NF to 5NF, BCNF, ER modeling, and query optimization.'
            },
            {
                'title': 'MongoDB: The Definitive Guide',
                'author': 'Shannon Bradshaw, Eoin Brazil, Kristina Chodorow',
                'isbn': '978-1491954461',
                'category': cat_objs["Database Management Systems"],
                'publisher': "O'Reilly Media",
                'publication_year': 2021,
                'total_copies': 3,
                'available_copies': 2,
                'shelf_location': 'Rack DB-02, Shelf 3',
                'description': 'Covers modern NoSQL database design, document aggregation pipelines, sharding, and high-availability replica sets.'
            },
            # Computer Networks & Security
            {
                'title': 'Computer Networks (5th Edition)',
                'author': 'Andrew S. Tanenbaum, David J. Wetherall',
                'isbn': '978-0132126953',
                'category': cat_objs["Computer Networks & Security"],
                'publisher': 'Pearson Education',
                'publication_year': 2021,
                'total_copies': 4,
                'available_copies': 3,
                'shelf_location': 'Rack NET-03, Shelf 1',
                'description': 'Detailed guide on physical, data link, routing algorithms, transport layer protocols TCP/UDP, and application architectures.'
            },
            {
                'title': 'Computer Networking: A Top-Down Approach',
                'author': 'James F. Kurose, Keith W. Ross',
                'isbn': '978-0136681557',
                'category': cat_objs["Computer Networks & Security"],
                'publisher': 'Pearson',
                'publication_year': 2021,
                'total_copies': 5,
                'available_copies': 4,
                'shelf_location': 'Rack NET-03, Shelf 2',
                'description': 'Top-down approach focusing on internet protocols, DNS, HTTP/3, streaming video, and network layer data planes.'
            },
            {
                'title': 'Cryptography and Network Security',
                'author': 'William Stallings',
                'isbn': '978-0134444284',
                'category': cat_objs["Computer Networks & Security"],
                'publisher': 'Pearson',
                'publication_year': 2021,
                'total_copies': 4,
                'available_copies': 3,
                'shelf_location': 'Rack NET-03, Shelf 3',
                'description': 'Symmetric and asymmetric encryption, RSA, Diffie-Hellman key exchange, SHA-256 hash algorithms, and firewalls.'
            },
            # Operating Systems
            {
                'title': 'Operating System Concepts (Dinosaur Book)',
                'author': 'Abraham Silberschatz, Peter B. Galvin, Greg Gagne',
                'isbn': '978-1119800361',
                'category': cat_objs["Operating Systems"],
                'publisher': 'Wiley',
                'publication_year': 2021,
                'total_copies': 5,
                'available_copies': 3,
                'shelf_location': 'Rack OS-01, Shelf 1',
                'description': 'Fundamental theory of operating systems: process scheduling, semaphores, paging, virtual memory, and security.'
            },
            {
                'title': 'Modern Operating Systems',
                'author': 'Andrew S. Tanenbaum, Herbert Bos',
                'isbn': '978-0133591620',
                'category': cat_objs["Operating Systems"],
                'publisher': 'Pearson',
                'publication_year': 2020,
                'total_copies': 4,
                'available_copies': 4,
                'shelf_location': 'Rack OS-01, Shelf 2',
                'description': 'In-depth coverage of modern operating systems, virtualization, multi-core architecture, and case studies of Linux and Windows.'
            },
            # Software Engineering & Agile
            {
                'title': "Software Engineering: A Practitioner's Approach",
                'author': 'Roger S. Pressman, Bruce R. Maxim',
                'isbn': '978-0078022128',
                'category': cat_objs["Software Engineering & Agile"],
                'publisher': 'McGraw-Hill Education',
                'publication_year': 2020,
                'total_copies': 5,
                'available_copies': 4,
                'shelf_location': 'Rack SE-04, Shelf 1',
                'description': 'Classic software engineering textbook covering requirements engineering, architectural design, testing, and agile metrics.'
            },
            {
                'title': 'Design Patterns: Elements of Reusable Object-Oriented Software',
                'author': 'Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides (GoF)',
                'isbn': '978-0201633610',
                'category': cat_objs["Software Engineering & Agile"],
                'publisher': 'Addison-Wesley',
                'publication_year': 2019,
                'total_copies': 4,
                'available_copies': 3,
                'shelf_location': 'Rack SE-04, Shelf 2',
                'description': 'The 23 essential design patterns categorized into Creational, Structural, and Behavioral patterns.'
            },
            {
                'title': 'Clean Code: A Handbook of Agile Software Craftsmanship',
                'author': 'Robert C. Martin (Uncle Bob)',
                'isbn': '978-0132350884',
                'category': cat_objs["Software Engineering & Agile"],
                'publisher': 'Prentice Hall',
                'publication_year': 2020,
                'total_copies': 4,
                'available_copies': 2,
                'shelf_location': 'Rack SE-04, Shelf 3',
                'description': 'Best practices for writing readable, maintainable, modular, and refactored code with SOLID principles.'
            },
            # Artificial Intelligence & ML
            {
                'title': 'Artificial Intelligence: A Modern Approach',
                'author': 'Stuart Russell, Peter Norvig',
                'isbn': '978-0134610993',
                'category': cat_objs["Artificial Intelligence & ML"],
                'publisher': 'Pearson',
                'publication_year': 2022,
                'total_copies': 4,
                'available_copies': 2,
                'shelf_location': 'Rack AI-05, Shelf 1',
                'description': 'Comprehensive AI textbook: search algorithms, heuristic evaluation, logic, probabilistic models, and learning agents.'
            },
            {
                'title': 'Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow',
                'author': 'Aurélien Géron',
                'isbn': '978-1492032649',
                'category': cat_objs["Artificial Intelligence & ML"],
                'publisher': "O'Reilly Media",
                'publication_year': 2022,
                'total_copies': 5,
                'available_copies': 3,
                'shelf_location': 'Rack AI-05, Shelf 2',
                'description': 'Practical implementation of neural networks, random forests, gradient boosting, transformers, and CNNs.'
            },
            {
                'title': 'Pattern Recognition and Machine Learning',
                'author': 'Christopher M. Bishop',
                'isbn': '978-0387310732',
                'category': cat_objs["Artificial Intelligence & ML"],
                'publisher': 'Springer',
                'publication_year': 2020,
                'total_copies': 3,
                'available_copies': 3,
                'shelf_location': 'Rack AI-05, Shelf 3',
                'description': 'Mathematical foundations of machine learning: Bayesian inference, kernel methods, EM algorithm, and graphical models.'
            },
            # Cloud Computing & DevOps
            {
                'title': 'Cloud Computing: Concepts, Technology & Architecture',
                'author': 'Thomas Erl, Ricardo Puttini, Zaigham Mahmood',
                'isbn': '978-0133387520',
                'category': cat_objs["Cloud Computing & DevOps"],
                'publisher': 'Prentice Hall',
                'publication_year': 2021,
                'total_copies': 3,
                'available_copies': 2,
                'shelf_location': 'Rack CLD-02, Shelf 1',
                'description': 'Comprehensive framework for cloud storage, microservices, virtualization, hypervisors, and multi-tenant security.'
            },
            {
                'title': 'The DevOps Handbook',
                'author': 'Gene Kim, Jez Humble, Patrick Debois, John Willis',
                'isbn': '978-1950508402',
                'category': cat_objs["Cloud Computing & DevOps"],
                'publisher': 'IT Revolution Press',
                'publication_year': 2021,
                'total_copies': 4,
                'available_copies': 3,
                'shelf_location': 'Rack CLD-02, Shelf 2',
                'description': 'Industry standard guide on automated deployment pipelines, continuous testing, trunk-based development, and telemetry.'
            },
            {
                'title': 'Docker in Action (2nd Edition)',
                'author': 'Jeff Nickoloff, Stephen Kuenzli',
                'isbn': '978-1617294761',
                'category': cat_objs["Cloud Computing & DevOps"],
                'publisher': 'Manning Publications',
                'publication_year': 2022,
                'total_copies': 3,
                'available_copies': 3,
                'shelf_location': 'Rack CLD-02, Shelf 3',
                'description': 'Practical guide to containerization, Dockerfiles, compose multi-container stacks, volumes, and networking.'
            },
            # Web Development & Frameworks
            {
                'title': 'Django for Beginners: Build websites with Python and Django',
                'author': 'William S. Vincent',
                'isbn': '978-1735467207',
                'category': cat_objs["Web Development & Frameworks"],
                'publisher': 'WelcomeToCode',
                'publication_year': 2022,
                'total_copies': 4,
                'available_copies': 3,
                'shelf_location': 'Rack WEB-06, Shelf 1',
                'description': 'Comprehensive walkthrough of web development with Django, authentication, user models, testing, and deployment.'
            },
            {
                'title': 'Learning React: Modern Patterns for Developing React Apps',
                'author': 'Alex Banks, Eve Porcello',
                'isbn': '978-1492051725',
                'category': cat_objs["Web Development & Frameworks"],
                'publisher': "O'Reilly Media",
                'publication_year': 2021,
                'total_copies': 4,
                'available_copies': 3,
                'shelf_location': 'Rack WEB-06, Shelf 2',
                'description': 'Functional React programming, React Hooks (useState, useEffect, useReducer), Context API, and state management.'
            },
            {
                'title': 'Node.js Design Patterns (3rd Edition)',
                'author': 'Mario Casciaro, Luciano Mammino',
                'isbn': '978-1839214110',
                'category': cat_objs["Web Development & Frameworks"],
                'publisher': 'Packt Publishing',
                'publication_year': 2021,
                'total_copies': 3,
                'available_copies': 2,
                'shelf_location': 'Rack WEB-06, Shelf 3',
                'description': 'Asynchronous patterns, Event Loop, Streams, Reactor pattern, and microservice architectures with Node.js.'
            },
            # Mobile App Development
            {
                'title': 'Android Programming: The Big Nerd Ranch Guide',
                'author': 'Kristin Marsicano, Brian Gardner, Chris Stewart',
                'isbn': '978-0137645541',
                'category': cat_objs["Mobile Application Development"],
                'publisher': 'Big Nerd Ranch',
                'publication_year': 2022,
                'total_copies': 4,
                'available_copies': 3,
                'shelf_location': 'Rack MOB-07, Shelf 1',
                'description': 'Modern Android application development with Kotlin, Jetpack Compose, Fragments, ViewModels, and Room DB.'
            },
            {
                'title': 'Flutter in Action',
                'author': 'Eric Windmill',
                'isbn': '978-1617296147',
                'category': cat_objs["Mobile Application Development"],
                'publisher': 'Manning',
                'publication_year': 2021,
                'total_copies': 3,
                'available_copies': 2,
                'shelf_location': 'Rack MOB-07, Shelf 2',
                'description': 'Building multi-platform apps using Flutter and Dart, state management with Bloc/Provider, and native API bridges.'
            },
            # Big Data & Data Science
            {
                'title': 'Data Mining: Concepts and Techniques',
                'author': 'Jiawei Han, Micheline Kamber, Jian Pei',
                'isbn': '978-0123814791',
                'category': cat_objs["Big Data & Data Science"],
                'publisher': 'Morgan Kaufmann',
                'publication_year': 2022,
                'total_copies': 4,
                'available_copies': 3,
                'shelf_location': 'Rack DATA-08, Shelf 1',
                'description': 'Techniques for mining frequent patterns, associations, decision tree classification, cluster analysis, and outlier detection.'
            }
        ]

        book_objs = {}
        for b in books_data:
            author_name = b.pop('author')
            author_obj, _ = Author.objects.get_or_create(name=author_name)
            b['author'] = author_obj
            book, created = Book.objects.get_or_create(isbn=b['isbn'], defaults=b)
            if not created:
                # Update details if already exists
                for k, v in b.items():
                    setattr(book, k, v)
                book.save()
            book_objs[b['title']] = book

        self.stdout.write(f"Seeded {len(books_data)} textbooks across {len(categories_data)} subject categories.")

        # 5. Populate Diverse Circulation Transactions
        today = timezone.now().date()

        # Wipe previous records to ensure clean recalculation
        IssueRecord.objects.all().delete()
        BookReservation.objects.all().delete()

        # Helper to create issue record
        def make_loan(book_title, student_key, days_ago_issued, days_ago_due, return_days_ago=None, fine_amt=0.0, fine_paid=False, remarks=""):
            book = book_objs.get(book_title)
            student = created_students.get(student_key)
            if not book or not student:
                return

            issue_d = today - timedelta(days=days_ago_issued)
            due_d = today - timedelta(days=days_ago_due)
            ret_d = (today - timedelta(days=return_days_ago)) if return_days_ago is not None else None
            status = 'RETURNED' if ret_d else 'ISSUED'

            # Auto calculate fine if overdue and not specified
            if ret_d:
                if ret_d > due_d:
                    overdue = (ret_d - due_d).days
                    calc_fine = float(overdue * 5)
                else:
                    calc_fine = 0.0
            else:
                if today > due_d:
                    overdue = (today - due_d).days
                    calc_fine = float(overdue * 5)
                else:
                    calc_fine = 0.0

            effective_fine = fine_amt if fine_amt > 0 else calc_fine

            IssueRecord.objects.create(
                book=book,
                student=student,
                issued_by=admin_user,
                issue_date=issue_d,
                due_date=due_d,
                return_date=ret_d,
                status=status,
                fine_amount=effective_fine,
                fine_paid=fine_paid,
                remarks=remarks
            )

        # -- Active Loans On Time --
        make_loan('Introduction to Algorithms (CLRS)', 'nkpatil', days_ago_issued=7, days_ago_due=-7, remarks="Semester 1 DSA coursework.")
        make_loan('Clean Code: A Handbook of Agile Software Craftsmanship', 'nkpatil', days_ago_issued=4, days_ago_due=-10, remarks="Agile design reference.")
        make_loan('Artificial Intelligence: A Modern Approach', 'amit_k', days_ago_issued=5, days_ago_due=-9, remarks="AI seminar preparation.")
        make_loan('Django for Beginners: Build websites with Python and Django', 'sneha_p', days_ago_issued=6, days_ago_due=-8, remarks="Major capstone project development.")
        make_loan('Android Programming: The Big Nerd Ranch Guide', 'rohit_v', days_ago_issued=3, days_ago_due=-11, remarks="Mobile development lab practical.")

        # -- Overdue Loans (Demonstrates Fine Engine) --
        # Rahul: 8 days late -> 8 * 5 = Rs. 40
        make_loan('Database System Concepts', 'student1', days_ago_issued=22, days_ago_due=8, fine_amt=40.0, fine_paid=False, remarks="Overdue notice SMS sent. Return pending.")
        # Amit: 4 days late -> 4 * 5 = Rs. 20
        make_loan('Cloud Computing: Concepts, Technology & Architecture', 'amit_k', days_ago_issued=18, days_ago_due=4, fine_amt=20.0, fine_paid=False, remarks="Overdue fine pending settlement at desk.")
        # Sneha: 12 days late -> 12 * 5 = Rs. 60
        make_loan('Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow', 'sneha_p', days_ago_issued=26, days_ago_due=12, fine_amt=60.0, fine_paid=False, remarks="Final exam reference book, pending return.")

        # -- Returned Loans (Past History) --
        # Pooja: returned 2 days late, fine Rs. 10 paid in full
        make_loan('Computer Networks (5th Edition)', 'student2', days_ago_issued=30, days_ago_due=16, return_days_ago=14, fine_amt=10.0, fine_paid=True, remarks="Returned 2 days late. Fine Rs. 10 collected at counter.")
        # NK Patil: returned exactly on time, fine Rs. 0
        make_loan('Operating System Concepts (Dinosaur Book)', 'nkpatil', days_ago_issued=35, days_ago_due=21, return_days_ago=22, fine_amt=0.0, fine_paid=True, remarks="Returned on time in pristine condition.")
        # Rohit: returned on time
        make_loan('MongoDB: The Definitive Guide', 'rohit_v', days_ago_issued=40, days_ago_due=26, return_days_ago=27, fine_amt=0.0, fine_paid=True, remarks="Returned on time.")
        # Rahul: returned 5 days late, fine Rs. 25 paid
        make_loan('Fundamentals of Database Systems', 'student1', days_ago_issued=45, days_ago_due=31, return_days_ago=26, fine_amt=25.0, fine_paid=True, remarks="Late fee settled via UPI receipt.")

        # 6. Book Reservations
        ai_book = book_objs.get('Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow')
        if ai_book:
            BookReservation.objects.create(
                book=ai_book,
                student=created_students['nkpatil'],
                status='PENDING',
                notes="Reserved for upcoming Machine Learning lab assignment."
            )
        
        node_book = book_objs.get('Node.js Design Patterns (3rd Edition)')
        if node_book:
            BookReservation.objects.create(
                book=node_book,
                student=created_students['student2'],
                status='APPROVED',
                notes="Approved by Chief Librarian. Ready for pickup at circulation counter."
            )

        flutter_book = book_objs.get('Flutter in Action')
        if flutter_book:
            BookReservation.objects.create(
                book=flutter_book,
                student=created_students['amit_k'],
                status='PENDING',
                notes="Hybrid app development thesis."
            )

        self.stdout.write(self.style.SUCCESS("Library database expanded with 25 textbooks, 6 students, 12 circulation transactions, and 3 reservations!"))
