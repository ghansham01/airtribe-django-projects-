from django.http import Http404
from rest_framework import viewsets, status 
from rest_framework.response import Response

from .models import Task
from .Serializer import TaskSerializer

def error_response(message, code, details, status_code):
      return Response(
            {
                  "message": message,
                  "code": code,
                  "details": details
            },
            status=status_code
      )


def serializer_error_response(error, prefix = ""):
      details = {}

      for field, messages in error.items():
            field_name = f"{prefix}.{field}" if prefix else str(field)

            if isinstance(messages, dict):
                  details.update(
                        serializer_error_response(messages, prefix=field_name)     
                  )

            elif isinstance(messages, (list, tuple)):
                  for i, message in enumerate(messages):
                        details.update({
                              "field": field_name,
                              "issue": str(message)
                        })

            else:
                  details.update({
                        "field": field_name,
                        "issue": str(messages)
                  })
      return details

class Taskviewset(viewsets.ModelViewSet):
      queryset = Task.objects.all()
      serializer_class = TaskSerializer

      def create(self, request, *args, **kwargs):
            serializer = self.get_serializer(data=request.data)

            if not serializer.is_valid():

                  return error_response(
                        code="VALIDATION_ERROR",
                        message="Validation failed",
                        details=serializer_error_response(
                              serializer.errors
                        ),
                        status_code=status.HTTP_400_BAD_REQUEST
                  )

            serializer.save()

            return Response(serializer.data, status=status.HTTP_201_CREATED)

      def retrieve(self, request, *args, **kwargs):
            try:
                  instance = self.get_object()
            except Http404:
                  return error_response(
                        code="NOT_FOUND",
                        message="Task not found",
                        details=[
                              {
                                    "field": "id",
                                    "issue": "task does not exist"
                              }
                        ],
                        status_code=status.HTTP_404_NOT_FOUND
                  )

            serializer = self.get_serializer(instance)
            return Response(serializer.data)

      def update(self, request, *args, **kwargs):
            try:
                  instance = self.get_object()
            except Http404:
                  return error_response(
                        code="NOT_FOUND",
                        message="Task not found",
                        details=[
                              {
                                    "field": "id",
                                    "issue": "task does not exist"
                              }
                        ],
                        status_code=status.HTTP_404_NOT_FOUND
                  )

            partial = kwargs.pop('partial', False)
            serializer = self.get_serializer(instance, data=request.data, partial=partial)

            if not serializer.is_valid():
                  return error_response(
                        code="VALIDATION_ERROR",
                        message="Validation failed",
                        details=serializer_error_response(
                              serializer.errors
                        ),
                        status_code=status.HTTP_400_BAD_REQUEST
                  )

            serializer.save()

            return Response(serializer.data)

      def destroy(self, request, *args, **kwargs):
            try:
                  instance = self.get_object()
            except Http404:
                  return error_response(
                        code="NOT_FOUND",
                        message="Task not found",
                        details=[
                              {
                                    "field": "id",
                                    "issue": "task does not exist"
                              }
                        ],
                        status_code=status.HTTP_404_NOT_FOUND
                  )

            instance.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
      
