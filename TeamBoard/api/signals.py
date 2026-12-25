import secrets
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User

from .models import Company

@receiver(post_save, sender=User)
def create_company_Profile(sender, instance, created, **kwargs):
      if created:
            Company.objects.create(user=instance, company_name=f"{instance.username}'s Company", api_key=secrets.token_urlsafe(32))

            