from rest_framework import serializers
from .models import Task

class StrictBooleanField(serializers.BooleanField):

      def to_internal_value(self, data):
            if not isinstance(data, bool):
                  self.fail('invalid', input=data)
            
            return data

class TaskSerializer(serializers.ModelSerializer):
      completed = StrictBooleanField(required=False)

      class Meta:
            model = Task
            fields = '__all__'

            read_only_fields = [
                  'id',
                  'created_at',
                  'updated_at',
            ]

      def validate_title(self, value):
            if not value:
                  raise serializers.ValidationError("Title cannot be empty")
            return value.strip()

      def validate_description(self, value):
            if not value:
                  raise serializers.ValidationError("Description cannot be empty")
            return value.strip()
