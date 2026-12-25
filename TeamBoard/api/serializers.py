from django.contrib.auth.models import User
from rest_framework import serializers

from .models import KBEntry


class RegisterSerializer(serializers.Serializer):
      username = serializers.CharField(max_length=150)
      password = serializers.CharField(write_only=True, min_length = 8,style={"input_type": "password"})
      company_name = serializers.CharField(max_length=255)
      email= serializers.EmailField()

      def validate_username(self, value):
            
            if User.objects.filter(username=value).exists():
                  raise serializers.ValidationError("A user with that username already exists.")
            return value

      def validate_email(self, value):
            if User.objects.filter(email=value).exists():
                  raise serializers.ValidationError("A user with that email already exists.")
            return value


class LoginSerializer(serializers.Serializer):
      username = serializers.CharField(max_length=150)
      password = serializers.CharField(write_only=True, min_length = 8,style={"input_type": "password"})
      def validate_username(self, value):
            if not User.objects.filter(username=value).exists():
                  raise serializers.ValidationError("A user with that username does not exist.")
            return value


class KBQuerySerializer(serializers.Serializer):
      search = serializers.CharField(allow_blank=False, trim_whitespace=True)


class KBEntrySerializer(serializers.ModelSerializer):
      class Meta:
            model = KBEntry
            fields = ("id", "question", "answer", "category")
