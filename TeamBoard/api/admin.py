from django.contrib import admin
from .models import Company, KBEntry, QueryLog


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
      list_display = (
            'id',
            'company_name',
            'user',
            'role',
            'created_at'
      )
      search_fields = ('company_name', 'user__username')
      list_filter = ('role',)


@admin.register(KBEntry)
class KBEntryAdmin(admin.ModelAdmin):
      list_display = ('id', 'question', 'category', 'created_at')
      search_fields = ('question', 'answer')
      list_filter = ('category',)


@admin.register(QueryLog)
class QueryLogAdmin(admin.ModelAdmin):
      list_display = (
            'id',
            'company',
            'search_query',
            'results_count',
            'queried_at'
      )
      search_fields = ('search_query', 'company__company_name')
      list_filter = ('queried_at',)
