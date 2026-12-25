from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Company, KBEntry, QueryLog


class AuthAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.payload = {
            "username": "acme",
            "password": "Testpass123",
            "email": "acme@example.com",
            "company_name": "Acme Analytics",
        }

    def test_register_creates_client_company_and_token(self):
        response = self.client.post("/api/auth/register/", self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["username"], "acme")
        self.assertEqual(response.data["company_name"], "Acme Analytics")
        self.assertTrue(response.data["access"])
        self.assertTrue(response.data["api_key"])

        user = User.objects.get(username="acme")
        self.assertEqual(user.company.role, Company.Role.CLIENT)
        self.assertEqual(user.company.company_name, "Acme Analytics")

    def test_duplicate_username_returns_400(self):
        self.client.post("/api/auth/register/", self.payload, format="json")
        response = self.client.post("/api/auth/register/", self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_missing_registration_fields_return_400(self):
        response = self.client.post(
            "/api/auth/register/",
            {"username": "incomplete"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)
        self.assertIn("email", response.data)
        self.assertIn("company_name", response.data)

    def test_login_returns_token(self):
        self.client.post("/api/auth/register/", self.payload, format="json")
        response = self.client.post(
            "/api/auth/login/",
            {"username": "acme", "password": "Testpass123"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["access"])
        self.assertEqual(response.data["company_name"], "Acme Analytics")

    def test_invalid_login_returns_401(self):
        self.client.post("/api/auth/register/", self.payload, format="json")
        response = self.client.post(
            "/api/auth/login/",
            {"username": "acme", "password": "wrong-pass-123"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class KnowledgeBaseQueryTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        register = self.client.post(
            "/api/auth/register/",
            {
                "username": "searcher",
                "password": "Testpass123",
                "email": "searcher@example.com",
                "company_name": "Search Co",
            },
            format="json",
        )
        self.token = register.data["access"]
        self.user = User.objects.get(username="searcher")
        KBEntry.objects.create(
            question="How to use select_related in the Django ORM?",
            answer="select_related performs a SQL JOIN and loads the related row.",
            category=KBEntry.Category.DATABASE,
        )
        KBEntry.objects.create(
            question="What does prefetch_related do?",
            answer="prefetch_related is separate from select_related and uses another query.",
            category=KBEntry.Category.DATABASE,
        )

    def _auth(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")

    def test_query_requires_jwt(self):
        response = self.client.post(
            "/api/kb/query/",
            {"search": "select_related"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(QueryLog.objects.count(), 0)

    def test_invalid_jwt_returns_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-valid-token")
        response = self.client.post(
            "/api/kb/query/",
            {"search": "select_related"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_query_returns_matching_entries_and_logs_company_from_token(self):
        self._auth()
        response = self.client.post(
            "/api/kb/query/",
            {"search": "select_related", "company": 999},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["search"], "select_related")
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertEqual(
            set(response.data["results"][0].keys()),
            {"id", "question", "answer", "category"},
        )

        log = QueryLog.objects.get()
        self.assertEqual(log.company, self.user.company)
        self.assertEqual(log.search_query, "select_related")
        self.assertEqual(log.results_count, 2)

    def test_blank_or_missing_search_returns_400_without_a_log(self):
        self._auth()
        missing = self.client.post("/api/kb/query/", {}, format="json")
        blank = self.client.post("/api/kb/query/", {"search": "   "}, format="json")

        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(blank.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(QueryLog.objects.count(), 0)

    def test_zero_results_still_create_a_query_log(self):
        self._auth()
        response = self.client.post(
            "/api/kb/query/",
            {"search": "unknown keyword"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)
        self.assertEqual(response.data["results"], [])
        log = QueryLog.objects.get()
        self.assertEqual(log.results_count, 0)
        self.assertEqual(log.search_query, "unknown keyword")

    def test_missing_company_profile_returns_403(self):
        self.user.company.delete()
        self._auth()
        response = self.client.post(
            "/api/kb/query/",
            {"search": "select_related"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(QueryLog.objects.count(), 0)


class UsageSummaryTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client_user = User.objects.create_user(
            username="client-user",
            password="Testpass123",
            email="client@example.com",
        )
        self.admin_user = User.objects.create_user(
            username="admin-user",
            password="Testpass123",
            email="admin@example.com",
        )
        self.admin_user.company.role = Company.Role.ADMIN
        self.admin_user.company.save(update_fields=["role"])

        other = User.objects.create_user(username="other", password="Testpass123")
        QueryLog.objects.create(
            company=self.client_user.company,
            search_query="select_related",
            results_count=2,
        )
        QueryLog.objects.create(
            company=self.client_user.company,
            search_query="select_related",
            results_count=1,
        )
        QueryLog.objects.create(
            company=other.company,
            search_query="transaction atomic",
            results_count=0,
        )

    def _login(self, username):
        response = self.client.post(
            "/api/auth/login/",
            {"username": username, "password": "Testpass123"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    def test_client_receives_403(self):
        self._login("client-user")
        response = self.client.get("/api/admin/usage-summary/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_missing_token_receives_401(self):
        response = self.client.get("/api/admin/usage-summary/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_missing_company_profile_receives_403(self):
        self._login("admin-user")
        self.admin_user.company.delete()
        response = self.client.get("/api/admin/usage-summary/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_receives_platform_aggregates(self):
        self._login("admin-user")
        response = self.client.get("/api/admin/usage-summary/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_queries"], 3)
        self.assertEqual(response.data["active_companies"], 2)
        self.assertEqual(
            response.data["top_search_terms"],
            [
                {"search_term": "select_related", "count": 2},
                {"search_term": "transaction atomic", "count": 1},
            ],
        )


class SeedKnowledgeBaseTests(TestCase):
    def test_seed_command_is_idempotent_and_covers_every_category(self):
        call_command("seed_kb", stdout=StringIO())
        self.assertGreaterEqual(KBEntry.objects.count(), 15)
        self.assertEqual(
            set(KBEntry.objects.values_list("category", flat=True)),
            set(KBEntry.Category.values),
        )

        count_after_first_run = KBEntry.objects.count()
        call_command("seed_kb", stdout=StringIO())
        self.assertEqual(KBEntry.objects.count(), count_after_first_run)
