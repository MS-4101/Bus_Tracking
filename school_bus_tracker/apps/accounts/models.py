from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    ROLE_SCHOOL = 'school'
    ROLE_BUS_STAFF = 'bus_staff'
    ROLE_PARENT = 'parent'

    ROLE_CHOICES = [
        (ROLE_SCHOOL, 'School Admin'),
        (ROLE_BUS_STAFF, 'Bus Staff'),
        (ROLE_PARENT, 'Parent/Guardian'),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_PARENT)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    whatsapp_number = models.CharField(max_length=15, blank=True, null=True, help_text="With country code e.g. +919876543210")
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"

    @property
    def is_school_admin(self):
        return self.role == self.ROLE_SCHOOL

    @property
    def is_bus_staff(self):
        return self.role == self.ROLE_BUS_STAFF

    @property
    def is_parent(self):
        return self.role == self.ROLE_PARENT


class School(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    admin_user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='school')
    logo = models.ImageField(upload_to='school_logos/', blank=True, null=True)
    school_start_time = models.TimeField(default='08:00')
    school_end_time = models.TimeField(default='14:00')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ParentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='parent_profile')
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='parents')
    alternate_phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True)
    receive_whatsapp = models.BooleanField(default=True)
    receive_sms = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name()} - Parent"
