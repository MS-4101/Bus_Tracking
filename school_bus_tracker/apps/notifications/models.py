from django.db import models
from apps.accounts.models import User
from apps.buses.models import BusTrip, StudentPickup, Student


class NotificationLog(models.Model):
    TYPE_BUS_DEPARTED = 'bus_departed'
    TYPE_BUS_APPROACHING = 'bus_approaching'
    TYPE_STUDENT_PICKED = 'student_picked'
    TYPE_STUDENT_DROPPED = 'student_dropped'
    TYPE_BUS_ARRIVED_SCHOOL = 'bus_arrived_school'
    TYPE_TRIP_COMPLETED = 'trip_completed'
    TYPE_CUSTOM = 'custom'

    TYPE_CHOICES = [
        (TYPE_BUS_DEPARTED, 'Bus Departed from School'),
        (TYPE_BUS_APPROACHING, 'Bus Approaching Stop'),
        (TYPE_STUDENT_PICKED, 'Student Picked Up'),
        (TYPE_STUDENT_DROPPED, 'Student Dropped'),
        (TYPE_BUS_ARRIVED_SCHOOL, 'Bus Arrived at School'),
        (TYPE_TRIP_COMPLETED, 'Trip Completed'),
        (TYPE_CUSTOM, 'Custom Message'),
    ]

    STATUS_PENDING = 'pending'
    STATUS_SENT = 'sent'
    STATUS_FAILED = 'failed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_SENT, 'Sent'),
        (STATUS_FAILED, 'Failed'),
    ]

    trip = models.ForeignKey(BusTrip, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    student_pickup = models.ForeignKey(StudentPickup, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)

    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    recipient_name = models.CharField(max_length=100)
    recipient_phone = models.CharField(max_length=15)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    twilio_sid = models.CharField(max_length=100, blank=True)
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.notification_type} -> {self.recipient_name} ({self.status})"

    class Meta:
        ordering = ['-created_at']
