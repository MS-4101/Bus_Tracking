from django.db import models
from django.utils import timezone
from apps.accounts.models import User, School, ParentProfile


class Bus(models.Model):
    STATUS_ACTIVE = 'active'
    STATUS_INACTIVE = 'inactive'
    STATUS_MAINTENANCE = 'maintenance'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_INACTIVE, 'Inactive'),
        (STATUS_MAINTENANCE, 'Under Maintenance'),
    ]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='buses')
    bus_number = models.CharField(max_length=20, help_text="e.g. UP07AB1234")
    bus_name = models.CharField(max_length=100, help_text="e.g. Bus-A, Route 1 Bus")
    capacity = models.PositiveIntegerField(default=40)
    model = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    login_id = models.CharField(max_length=50, unique=True, help_text="Unique login ID for bus staff")
    login_password = models.CharField(max_length=128)  # hashed
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.bus_name} ({self.bus_number}) - {self.school.name}"

    class Meta:
        verbose_name_plural = "Buses"


class BusStaff(models.Model):
    ROLE_DRIVER = 'driver'
    ROLE_ATTENDANT = 'attendant'
    ROLE_CHOICES = [
        (ROLE_DRIVER, 'Driver'),
        (ROLE_ATTENDANT, 'Attendant'),
    ]

    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='staff')
    name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_DRIVER)
    license_number = models.CharField(max_length=50, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.role}) - {self.bus.bus_name}"

    class Meta:
        verbose_name_plural = "Bus Staff"


class Route(models.Model):
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='routes')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.bus.bus_name}"


class RouteStop(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='stops')
    stop_name = models.CharField(max_length=200)
    stop_order = models.PositiveIntegerField()
    estimated_time = models.TimeField(blank=True, null=True, help_text="Estimated pickup time")
    landmark = models.CharField(max_length=200, blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, blank=True, null=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, blank=True, null=True)

    def __str__(self):
        return f"Stop {self.stop_order}: {self.stop_name}"

    class Meta:
        ordering = ['stop_order']


class Student(models.Model):
    GENDER_MALE = 'M'
    GENDER_FEMALE = 'F'
    GENDER_OTHER = 'O'
    GENDER_CHOICES = [
        (GENDER_MALE, 'Male'),
        (GENDER_FEMALE, 'Female'),
        (GENDER_OTHER, 'Other'),
    ]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='students')
    bus = models.ForeignKey(Bus, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    route_stop = models.ForeignKey(RouteStop, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')

    student_id = models.CharField(max_length=50, help_text="School's student ID/roll number")
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    class_name = models.CharField(max_length=20, help_text="e.g. 5A, 10B")
    section = models.CharField(max_length=10, blank=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, default=GENDER_MALE)
    date_of_birth = models.DateField(blank=True, null=True)
    photo = models.ImageField(upload_to='student_photos/', blank=True, null=True)
    address = models.TextField()
    pickup_location = models.CharField(max_length=300, help_text="Pickup/Drop location description")
    pickup_latitude = models.DecimalField(max_digits=10, decimal_places=7, blank=True, null=True)
    pickup_longitude = models.DecimalField(max_digits=10, decimal_places=7, blank=True, null=True)

    # Parent/Guardian info
    parent = models.ForeignKey(ParentProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='children')
    parent_name = models.CharField(max_length=100)
    parent_phone = models.CharField(max_length=15)
    parent_whatsapp = models.CharField(max_length=15, help_text="With country code +91XXXXXXXXXX")
    guardian_name = models.CharField(max_length=100, blank=True)
    guardian_phone = models.CharField(max_length=15, blank=True)
    guardian_whatsapp = models.CharField(max_length=15, blank=True, help_text="With country code +91XXXXXXXXXX")

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} (ID: {self.student_id})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class BusTrip(models.Model):
    TRIP_MORNING = 'morning'
    TRIP_AFTERNOON = 'afternoon'
    TRIP_TYPE_CHOICES = [
        (TRIP_MORNING, 'Morning (School to Students)'),
        (TRIP_AFTERNOON, 'Afternoon (Students to School)'),
    ]

    STATUS_PENDING = 'pending'
    STATUS_STARTED = 'started'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_STARTED, 'Started'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='trips')
    trip_type = models.CharField(max_length=20, choices=TRIP_TYPE_CHOICES)
    trip_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)

    departure_time = models.DateTimeField(blank=True, null=True)
    arrival_time = models.DateTimeField(blank=True, null=True)

    started_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='started_trips')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.bus.bus_name} - {self.trip_type} - {self.trip_date}"

    class Meta:
        unique_together = ['bus', 'trip_type', 'trip_date']
        ordering = ['-trip_date', '-created_at']


class StudentPickup(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_PICKED = 'picked'
    STATUS_DROPPED = 'dropped'
    STATUS_ABSENT = 'absent'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PICKED, 'Picked Up'),
        (STATUS_DROPPED, 'Dropped'),
        (STATUS_ABSENT, 'Absent'),
    ]

    trip = models.ForeignKey(BusTrip, on_delete=models.CASCADE, related_name='pickups')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='pickups')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)

    pickup_time = models.DateTimeField(blank=True, null=True)
    drop_time = models.DateTimeField(blank=True, null=True)

    pickup_location = models.CharField(max_length=300, blank=True)
    drop_location = models.CharField(max_length=300, blank=True)

    notification_sent_pickup = models.BooleanField(default=False)
    notification_sent_drop = models.BooleanField(default=False)

    marked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.student.full_name} - {self.status} - {self.trip}"

    class Meta:
        unique_together = ['trip', 'student']
        ordering = ['pickup_time']
