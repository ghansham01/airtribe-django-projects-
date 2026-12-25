from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, F, Q

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Company, KBEntry, QueryLog
from .permissions import IsAdminUser
from .serializers import (
    KBEntrySerializer,
    KBQuerySerializer,
    LoginSerializer,
    RegisterSerializer,
)


class RegisterView(APIView):

      authentication_classes = []
      permission_classes = []

      def post(self, request):

            serializer = RegisterSerializer(data=request.data)

            if not serializer.is_valid():
                  return Response(
                  serializer.errors,
                  status=status.HTTP_400_BAD_REQUEST
                  )

            data = serializer.validated_data

            # Create Django User
            user = User.objects.create_user(
                  username=data["username"],
                  password=data["password"],
                  email=data["email"]
            )

            # Company profile is automatically created by signal
            company = user.company

            # Update company name
            company.company_name = data["company_name"]
            company.save(update_fields=["company_name"])

            # Generate JWT access token
            refresh = RefreshToken.for_user(user)

            return Response(
                  {
                  "username": user.username,
                  "company_name": company.company_name,
                  "api_key": company.api_key,
                  "access": str(refresh.access_token)
                  },
                  status=status.HTTP_201_CREATED
            )


class LoginView(APIView):

      authentication_classes = []
      permission_classes = []

      def post(self, request):

            serializer = LoginSerializer(data=request.data)

            if not serializer.is_valid():
                  return Response(
                  serializer.errors,
                  status=status.HTTP_400_BAD_REQUEST
                  )

            username = serializer.validated_data["username"]
            password = serializer.validated_data["password"]

            # Validate user credentials
            user = authenticate(
                  username=username,
                  password=password
            )

            if user is None:
                  return Response(
                  {"error": "Invalid username or password."},
                  status=status.HTTP_401_UNAUTHORIZED
                  )

            try:
                  company = user.company
            except Company.DoesNotExist:
                  return Response(
                        {"error": "Company profile not found."},
                        status=status.HTTP_403_FORBIDDEN,
                  )

            refresh = RefreshToken.for_user(user)

            return Response(
                  {
                  "access": str(refresh.access_token),
                  "company_name": company.company_name,
                  "api_key": company.api_key
                  },
                  status=status.HTTP_200_OK
            )


class KBQueryView(APIView):
      """Search the shared knowledge base and log every valid search."""

      permission_classes = [IsAuthenticated]

      def post(self, request):
            serializer = KBQuerySerializer(data=request.data)
            if not serializer.is_valid():
                  return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

            search = serializer.validated_data["search"]

            try:
                  company = request.user.company
            except Company.DoesNotExist:
                  return Response(
                        {"error": "Company profile not found."},
                        status=status.HTTP_403_FORBIDDEN,
                  )

            query = Q(question__icontains=search) | Q(answer__icontains=search)

            with transaction.atomic():
                  matches = list(KBEntry.objects.filter(query).order_by("id"))
                  count = len(matches)
                  QueryLog.objects.create(
                        company=company,
                        search_query=search,
                        results_count=count,
                  )

            return Response(
                  {
                        "search": search,
                        "count": count,
                        "results": KBEntrySerializer(matches, many=True).data,
                  },
                  status=status.HTTP_200_OK,
            )


class UsageSummaryView(APIView):
      """Platform-wide query statistics for company admins."""

      permission_classes = [IsAdminUser]

      def get(self, request):
            total_queries = QueryLog.objects.aggregate(total=Count("id"))["total"]
            active_companies = QueryLog.objects.values("company").distinct().count()
            # QueryLog stores the text in search_query. Alias it to search_term
            # so the response matches the API contract without renaming the column.
            top_search_terms = list(
                  QueryLog.objects.values(search_term=F("search_query"))
                  .annotate(count=Count("id"))
                  .order_by("-count", "search_term")[:5]
            )

            return Response(
                  {
                        "total_queries": total_queries,
                        "active_companies": active_companies,
                        "top_search_terms": top_search_terms,
                  },
                  status=status.HTTP_200_OK,
            )
