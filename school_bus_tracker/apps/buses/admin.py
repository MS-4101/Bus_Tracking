# apps/buses/admin.py
from django.contrib import admin
from .models import Bus, BusStaff, Route, RouteStop, Student, BusTrip, StudentPickup

@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ['bus_name', 'bus_number', 'school', 'status', 'login_id']
    list_filter = ['school', 'status']

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'student_id', 'class_name', 'bus', 'parent_name', 'parent_whatsapp']
    list_filter = ['school', 'bus', 'is_active']
    search_fields = ['first_name', 'last_name', 'student_id', 'parent_whatsapp']

@admin.register(BusTrip)
class BusTripAdmin(admin.ModelAdmin):
    list_display = ['bus', 'trip_type', 'trip_date', 'status', 'departure_time']
    list_filter = ['trip_type', 'status', 'trip_date']

@admin.register(StudentPickup)
class StudentPickupAdmin(admin.ModelAdmin):
    list_display = ['student', 'trip', 'status', 'pickup_time', 'drop_time', 'notification_sent_pickup']
    list_filter = ['status', 'notification_sent_pickup']

admin.site.register(BusStaff)
admin.site.register(Route)
admin.site.register(RouteStop)
