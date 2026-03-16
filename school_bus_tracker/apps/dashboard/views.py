from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count, Q

from apps.buses.models import Bus, BusTrip, StudentPickup, Student
from apps.notifications.models import NotificationLog


def landing_page(request):
    if request.user.is_authenticated:
        return redirect_by_role(request.user)
    if request.session.get('bus_login'):
        return redirect('buses:staff_dashboard')
    return render(request, 'landing/index.html')


def redirect_by_role(user):
    if user.is_school_admin:
        return redirect('dashboard:school_dashboard')
    elif user.is_parent:
        return redirect('dashboard:parent_dashboard')
    return redirect('/')


@login_required
def school_dashboard(request):
    if not request.user.is_school_admin:
        return redirect('/')

    school = request.user.school
    today = timezone.localdate()

    total_buses = Bus.objects.filter(school=school, status=Bus.STATUS_ACTIVE).count()
    total_students = Student.objects.filter(school=school, is_active=True).count()

    today_trips = BusTrip.objects.filter(
        bus__school=school,
        trip_date=today
    ).select_related('bus').order_by('-created_at')

    active_trips = today_trips.filter(status__in=[BusTrip.STATUS_STARTED, BusTrip.STATUS_IN_PROGRESS])

    total_picked_today = StudentPickup.objects.filter(
        trip__bus__school=school,
        trip__trip_date=today,
        status=StudentPickup.STATUS_PICKED
    ).count()

    total_dropped_today = StudentPickup.objects.filter(
        trip__bus__school=school,
        trip__trip_date=today,
        status=StudentPickup.STATUS_DROPPED
    ).count()

    recent_notifications = NotificationLog.objects.filter(
        trip__bus__school=school
    ).order_by('-created_at')[:10]

    buses_with_status = []
    for bus in Bus.objects.filter(school=school, status=Bus.STATUS_ACTIVE):
        morning = BusTrip.objects.filter(bus=bus, trip_date=today, trip_type=BusTrip.TRIP_MORNING).first()
        afternoon = BusTrip.objects.filter(bus=bus, trip_date=today, trip_type=BusTrip.TRIP_AFTERNOON).first()
        buses_with_status.append({
            'bus': bus,
            'morning_trip': morning,
            'afternoon_trip': afternoon,
            'student_count': Student.objects.filter(bus=bus, is_active=True).count()
        })

    context = {
        'school': school,
        'today': today,
        'total_buses': total_buses,
        'total_students': total_students,
        'today_trips': today_trips,
        'active_trips': active_trips,
        'total_picked_today': total_picked_today,
        'total_dropped_today': total_dropped_today,
        'recent_notifications': recent_notifications,
        'buses_with_status': buses_with_status,
    }
    return render(request, 'dashboard/school_dashboard.html', context)


@login_required
def parent_dashboard(request):
    if not request.user.is_parent:
        return redirect('/')

    try:
        parent_profile = request.user.parent_profile
        children = Student.objects.filter(parent=parent_profile, is_active=True).select_related('bus', 'route_stop')
    except Exception:
        children = []
        parent_profile = None

    today = timezone.localdate()
    children_status = []

    for child in children:
        today_pickups = StudentPickup.objects.filter(
            student=child,
            trip__trip_date=today
        ).select_related('trip', 'trip__bus').order_by('-created_at')

        morning_pickup = today_pickups.filter(trip__trip_type=BusTrip.TRIP_MORNING).first()
        afternoon_pickup = today_pickups.filter(trip__trip_type=BusTrip.TRIP_AFTERNOON).first()

        recent_notifications = NotificationLog.objects.filter(
            student=child
        ).order_by('-created_at')[:5]

        children_status.append({
            'child': child,
            'morning_pickup': morning_pickup,
            'afternoon_pickup': afternoon_pickup,
            'recent_notifications': recent_notifications,
        })

    context = {
        'parent_profile': parent_profile,
        'children_status': children_status,
        'today': today,
    }
    return render(request, 'dashboard/parent_dashboard.html', context)
