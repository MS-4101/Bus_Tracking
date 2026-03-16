from django.contrib import admin
from .models import NotificationLog

@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ['notification_type', 'recipient_name', 'recipient_phone', 'status', 'created_at']
    list_filter = ['status', 'notification_type']
    readonly_fields = ['created_at', 'sent_at']
