from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
import json

from .models import Bus, BusTrip, StudentPickup, Student, BusStaff, Route, RouteStop
from apps.accounts.models import School
from apps.notifications.services import (
    notify_bus_departed, notify_student_picked,
    notify_student_dropped, notify_trip_completed
)


# ─── Bus Staff Middleware Decorator ───────────────────────────────────────────
def bus_login_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.session.get('bus_login') or not request.session.get('bus_id'):
            messages.error(request, 'Please login with your Bus ID first.')
            return redirect('accounts:login')
        try:
            bus = Bus.objects.get(id=request.session['bus_id'], status=Bus.STATUS_ACTIVE)
            request.bus = bus
        except Bus.DoesNotExist:
            request.session.flush()
            messages.error(request, 'Bus not found or inactive.')
            return redirect('accounts:login')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


# ─── Bus Staff Views ──────────────────────────────────────────────────────────
@bus_login_required
def staff_dashboard(request):
    bus = request.bus
    today = timezone.localdate()

    morning_trip = BusTrip.objects.filter(bus=bus, trip_date=today, trip_type=BusTrip.TRIP_MORNING).first()
    afternoon_trip = BusTrip.objects.filter(bus=bus, trip_date=today, trip_type=BusTrip.TRIP_AFTERNOON).first()
    total_students = Student.objects.filter(bus=bus, is_active=True).count()

    context = {
        'bus': bus,
        'today': today,
        'morning_trip': morning_trip,
        'afternoon_trip': afternoon_trip,
        'total_students': total_students,
    }
    return render(request, 'buses/staff_dashboard.html', context)


@bus_login_required
@require_POST
def start_trip(request):
    bus = request.bus
    today = timezone.localdate()
    trip_type = request.POST.get('trip_type')

    if trip_type not in [BusTrip.TRIP_MORNING, BusTrip.TRIP_AFTERNOON]:
        messages.error(request, 'Invalid trip type.')
        return redirect('buses:staff_dashboard')

    # Check if trip already exists
    trip, created = BusTrip.objects.get_or_create(
        bus=bus,
        trip_date=today,
        trip_type=trip_type,
        defaults={'status': BusTrip.STATUS_STARTED, 'departure_time': timezone.now()}
    )

    if not created and trip.status == BusTrip.STATUS_COMPLETED:
        messages.error(request, f'This trip is already completed.')
        return redirect('buses:staff_dashboard')

    if created or trip.status == BusTrip.STATUS_PENDING:
        trip.status = BusTrip.STATUS_STARTED
        trip.departure_time = timezone.now()
        trip.save()

        # Create StudentPickup records for all students on this bus
        students = Student.objects.filter(bus=bus, is_active=True)
        for student in students:
            StudentPickup.objects.get_or_create(
                trip=trip,
                student=student,
                defaults={
                    'status': StudentPickup.STATUS_PENDING,
                    'pickup_location': student.pickup_location,
                    'drop_location': student.pickup_location,
                }
            )

        # Send WhatsApp notifications
        try:
            notify_bus_departed(trip)
            messages.success(request, f'Trip started! Notifications sent to parents.')
        except Exception as e:
            messages.warning(request, f'Trip started but notifications failed: {str(e)}')
    else:
        messages.info(request, 'Trip already in progress.')

    return redirect('buses:trip_detail', trip_id=trip.id)


@bus_login_required
def trip_detail(request, trip_id):
    bus = request.bus
    trip = get_object_or_404(BusTrip, id=trip_id, bus=bus)
    pickups = StudentPickup.objects.filter(trip=trip).select_related('student').order_by('student__first_name')

    pending = pickups.filter(status=StudentPickup.STATUS_PENDING)
    picked = pickups.filter(status=StudentPickup.STATUS_PICKED)
    dropped = pickups.filter(status=StudentPickup.STATUS_DROPPED)
    absent = pickups.filter(status=StudentPickup.STATUS_ABSENT)

    context = {
        'bus': bus,
        'trip': trip,
        'pickups': pickups,
        'pending_count': pending.count(),
        'picked_count': picked.count(),
        'dropped_count': dropped.count(),
        'absent_count': absent.count(),
        'total_count': pickups.count(),
    }
    return render(request, 'buses/trip_detail.html', context)


@bus_login_required
@require_POST
def mark_pickup(request, pickup_id):
    bus = request.bus
    pickup = get_object_or_404(StudentPickup, id=pickup_id, trip__bus=bus)
    action = request.POST.get('action')

    if action == 'picked':
        pickup.status = StudentPickup.STATUS_PICKED
        pickup.pickup_time = timezone.now()
        pickup.pickup_location = request.POST.get('location', pickup.student.pickup_location)
        pickup.save()

        try:
            notify_student_picked(pickup)
            pickup.notification_sent_pickup = True
            pickup.save(update_fields=['notification_sent_pickup'])
        except Exception as e:
            pass

        return JsonResponse({
            'success': True,
            'message': f'{pickup.student.full_name} marked as picked up',
            'status': 'picked',
            'time': timezone.localtime(pickup.pickup_time).strftime('%I:%M %p')
        })

    elif action == 'dropped':
        pickup.status = StudentPickup.STATUS_DROPPED
        pickup.drop_time = timezone.now()
        pickup.drop_location = request.POST.get('location', pickup.student.pickup_location)
        pickup.save()

        try:
            notify_student_dropped(pickup)
            pickup.notification_sent_drop = True
            pickup.save(update_fields=['notification_sent_drop'])
        except Exception as e:
            pass

        return JsonResponse({
            'success': True,
            'message': f'{pickup.student.full_name} marked as dropped',
            'status': 'dropped',
            'time': timezone.localtime(pickup.drop_time).strftime('%I:%M %p')
        })

    elif action == 'absent':
        pickup.status = StudentPickup.STATUS_ABSENT
        pickup.save()
        return JsonResponse({
            'success': True,
            'message': f'{pickup.student.full_name} marked as absent',
            'status': 'absent'
        })

    return JsonResponse({'success': False, 'message': 'Invalid action'}, status=400)


@bus_login_required
@require_POST
def complete_trip(request, trip_id):
    bus = request.bus
    trip = get_object_or_404(BusTrip, id=trip_id, bus=bus)

    if trip.status == BusTrip.STATUS_COMPLETED:
        messages.info(request, 'Trip already completed.')
        return redirect('buses:staff_dashboard')

    trip.status = BusTrip.STATUS_COMPLETED
    trip.arrival_time = timezone.now()
    trip.save()

    try:
        notify_trip_completed(trip)
        messages.success(request, 'Trip completed! Parents notified.')
    except Exception as e:
        messages.warning(request, f'Trip completed but notifications failed: {str(e)}')

    return redirect('buses:staff_dashboard')


# ─── School Admin Bus Management ─────────────────────────────────────────────
@login_required
def manage_buses(request):
    if not request.user.is_school_admin:
        messages.error(request, 'Access denied.')
        return redirect('/')

    school = request.user.school
    buses = Bus.objects.filter(school=school).prefetch_related('staff', 'students')

    context = {'school': school, 'buses': buses}
    return render(request, 'buses/manage_buses.html', context)


@login_required
@require_http_methods(["GET", "POST"])
def add_bus(request):
    if not request.user.is_school_admin:
        return redirect('/')

    school = request.user.school

    if request.method == 'POST':
        bus_number = request.POST.get('bus_number')
        bus_name = request.POST.get('bus_name')
        capacity = request.POST.get('capacity', 40)
        login_id = request.POST.get('login_id')
        login_password = request.POST.get('login_password')
        model = request.POST.get('model', '')

        if Bus.objects.filter(login_id=login_id).exists():
            messages.error(request, 'Bus Login ID already exists. Choose a different one.')
        elif Bus.objects.filter(bus_number=bus_number, school=school).exists():
            messages.error(request, 'Bus number already registered.')
        else:
            bus = Bus.objects.create(
                school=school,
                bus_number=bus_number,
                bus_name=bus_name,
                capacity=capacity,
                model=model,
                login_id=login_id,
                login_password=make_password(login_password)
            )

            # Add staff members
            for i in range(1, 3):  # Up to 2 staff
                staff_name = request.POST.get(f'staff_name_{i}')
                staff_phone = request.POST.get(f'staff_phone_{i}')
                staff_role = request.POST.get(f'staff_role_{i}', 'driver')
                if staff_name and staff_phone:
                    BusStaff.objects.create(
                        bus=bus,
                        name=staff_name,
                        phone_number=staff_phone,
                        role=staff_role
                    )

            messages.success(request, f'Bus {bus_name} added successfully!')
            return redirect('buses:manage_buses')

    return render(request, 'buses/add_bus.html', {'school': school})


@login_required
@require_http_methods(["GET", "POST"])
def manage_students(request):
    if not request.user.is_school_admin:
        return redirect('/')

    school = request.user.school
    students = Student.objects.filter(school=school, is_active=True).select_related('bus')
    buses = Bus.objects.filter(school=school, status=Bus.STATUS_ACTIVE)

    context = {'school': school, 'students': students, 'buses': buses}
    return render(request, 'buses/manage_students.html', context)


@login_required
@require_http_methods(["GET", "POST"])
def add_student(request):
    if not request.user.is_school_admin:
        return redirect('/')

    school = request.user.school
    buses = Bus.objects.filter(school=school, status=Bus.STATUS_ACTIVE)

    if request.method == 'POST':
        bus_id = request.POST.get('bus_id')
        bus = Bus.objects.filter(id=bus_id, school=school).first() if bus_id else None

        student = Student.objects.create(
            school=school,
            bus=bus,
            student_id=request.POST.get('student_id'),
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name'),
            class_name=request.POST.get('class_name'),
            section=request.POST.get('section', ''),
            gender=request.POST.get('gender', 'M'),
            address=request.POST.get('address'),
            pickup_location=request.POST.get('pickup_location'),
            parent_name=request.POST.get('parent_name'),
            parent_phone=request.POST.get('parent_phone'),
            parent_whatsapp=request.POST.get('parent_whatsapp'),
            guardian_name=request.POST.get('guardian_name', ''),
            guardian_phone=request.POST.get('guardian_phone', ''),
            guardian_whatsapp=request.POST.get('guardian_whatsapp', ''),
        )

        if request.FILES.get('photo'):
            student.photo = request.FILES['photo']
            student.save()

        messages.success(request, f'Student {student.full_name} added successfully!')
        return redirect('buses:manage_students')

    return render(request, 'buses/add_student.html', {'school': school, 'buses': buses})


@login_required
def trip_history(request):
    if not request.user.is_school_admin:
        return redirect('/')

    school = request.user.school
    trips = BusTrip.objects.filter(bus__school=school).select_related('bus').order_by('-trip_date', '-created_at')[:50]

    context = {'school': school, 'trips': trips}
    return render(request, 'buses/trip_history.html', context)
