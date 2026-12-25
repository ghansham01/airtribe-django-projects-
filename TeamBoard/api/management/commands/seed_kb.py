from django.core.management.base import BaseCommand

from api.models import KBEntry


ENTRIES = [
    {
        "question": "How to use select_related in the Django ORM?",
        "answer": (
            "select_related performs a SQL JOIN and fetches the related object "
            "in the same query. Use it for forward foreign keys and one-to-one "
            "relationships, for example Book.objects.select_related('author')."
        ),
        "category": KBEntry.Category.DATABASE,
    },
    {
        "question": "When should select_related be avoided?",
        "answer": (
            "Avoid select_related for many-to-many fields and reverse relations. "
            "Those are better loaded with prefetch_related, because select_related "
            "only works where SQL can express a single JOIN."
        ),
        "category": KBEntry.Category.DATABASE,
    },
    {
        "question": "What is the difference between select_related and prefetch_related?",
        "answer": (
            "select_related uses a JOIN in one SQL query. prefetch_related runs a "
            "separate query and joins the rows in Python. Use prefetch_related for "
            "many-to-many and reverse foreign-key lookups."
        ),
        "category": KBEntry.Category.DATABASE,
    },
    {
        "question": "How does transaction.atomic protect a Django view?",
        "answer": (
            "transaction.atomic wraps a block in a database transaction. If an "
            "exception is raised, Django rolls back every write in that block, "
            "including QueryLog rows created alongside a knowledge-base search."
        ),
        "category": KBEntry.Category.DATABASE,
    },
    {
        "question": "Can transaction.atomic be nested?",
        "answer": (
            "Yes. Nested transaction.atomic blocks create savepoints. The inner "
            "block can roll back to its savepoint without aborting the outer "
            "transaction, unless the database connection is already broken."
        ),
        "category": KBEntry.Category.DATABASE,
    },
    {
        "question": "How do you index a PostgreSQL column used in filters?",
        "answer": (
            "Add a database index with Index in Meta.indexes or a B-Tree index in "
            "a migration. PostgreSQL can then satisfy equality and range filters "
            "without a sequential scan. Confirm the plan with EXPLAIN."
        ),
        "category": KBEntry.Category.DATABASE,
    },
    {
        "question": "How does JWT authentication work with Django REST framework?",
        "answer": (
            "The client sends an access token in the Authorization Bearer header. "
            "SimpleJWT validates the signature and expiry, then sets request.user. "
            "A missing or invalid token returns HTTP 401."
        ),
        "category": KBEntry.Category.API,
    },
    {
        "question": "What should a REST API return for a validation error?",
        "answer": (
            "Return HTTP 400 with a JSON body that names the invalid fields. "
            "Authentication failures use HTTP 401, and authenticated users who "
            "lack permission use HTTP 403."
        ),
        "category": KBEntry.Category.API,
    },
    {
        "question": "How should a paginated REST API response look?",
        "answer": (
            "Return a count, next and previous links, and a results array. "
            "Keep the page size stable so clients can request the next page "
            "without guessing how many rows the server holds."
        ),
        "category": KBEntry.Category.API,
    },
    {
        "question": "Why use a serializer for API input?",
        "answer": (
            "A DRF serializer checks required fields, blank values, and types "
            "before the view touches the database. Invalid input stops at HTTP 400 "
            "and never creates a QueryLog."
        ),
        "category": KBEntry.Category.FRAMEWORK,
    },
    {
        "question": "How do Django Q objects combine search conditions?",
        "answer": (
            "Q objects let you OR and AND lookups. A knowledge-base search can "
            "match question__icontains or answer__icontains in one queryset while "
            "keeping the SQL parameterized."
        ),
        "category": KBEntry.Category.FRAMEWORK,
    },
    {
        "question": "What does python manage.py migrate do?",
        "answer": (
            "migrate applies Django migration files to the configured database. "
            "It creates tables for Company, KBEntry, and QueryLog and records "
            "the applied migrations in django_migrations."
        ),
        "category": KBEntry.Category.FRAMEWORK,
    },
    {
        "question": "How do you run PostgreSQL for Django with Docker Compose?",
        "answer": (
            "Define a postgres service, pass the database name, user, and password "
            "from the environment, and point Django DB_HOST at the service name. "
            "Publish port 5432 when you want to connect from the host."
        ),
        "category": KBEntry.Category.CLOUD,
    },
    {
        "question": "How should Docker services receive environment variables?",
        "answer": (
            "Store secrets in a .env file that is not committed. Compose reads "
            "that file and injects DB_NAME, DB_USER, and DB_PASSWORD. The web "
            "container overrides DB_HOST to the database service name."
        ),
        "category": KBEntry.Category.CLOUD,
    },
    {
        "question": "What belongs in a small cloud infrastructure checklist?",
        "answer": (
            "Use a managed PostgreSQL instance or a Docker volume, keep SECRET_KEY "
            "and database passwords out of the image, restrict security groups, "
            "and run migrations as a release step before serving traffic."
        ),
        "category": KBEntry.Category.CLOUD,
    },
    {
        "question": "How do you create a Python virtual environment?",
        "answer": (
            "From the project directory run python -m venv venv, activate it, "
            "then install dependencies with pip install -r requirements.txt. "
            "The virtual environment keeps Django packages off the system Python."
        ),
        "category": KBEntry.Category.GENERAL,
    },
    {
        "question": "What is the difference between a module and a package in Python?",
        "answer": (
            "A module is a single .py file. A package is a directory with an "
            "__init__.py file that groups modules, such as the api app and its "
            "management commands."
        ),
        "category": KBEntry.Category.GENERAL,
    },
]


class Command(BaseCommand):
    help = "Insert the shared TeamBoard knowledge-base entries without duplicating them."

    def handle(self, *args, **options):
        created = 0
        existing = 0

        for entry in ENTRIES:
            if KBEntry.objects.filter(question=entry["question"]).exists():
                existing += 1
                continue

            KBEntry.objects.create(
                question=entry["question"],
                answer=entry["answer"],
                category=entry["category"],
            )
            created += 1

        self.stdout.write(f"Created entries: {created}")
        self.stdout.write(f"Existing entries: {existing}")
