from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from apps.buses.models import Bus
from django.contrib.auth.hashers import check_password


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect_by_role(request.user)

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        role = request.POST.get('role', '')

        # Check if it's a bus login
        if role == 'bus_staff':
            try:
                bus = Bus.objects.get(login_id=username, school__is_active=True)
                if check_password(password, bus.login_password):
                    # Store bus session
                    request.session['bus_id'] = bus.id
                    request.session['bus_login'] = True
                    request.session['bus_name'] = bus.bus_name
                    request.session['bus_number'] = bus.bus_number
                    request.session['school_name'] = bus.school.name
                    messages.success(request, f'Welcome! {bus.bus_name} logged in successfully.')
                    return redirect('buses:staff_dashboard')
                else:
                    messages.error(request, 'Invalid Bus ID or Password.')
            except Bus.DoesNotExist:
                messages.error(request, 'Invalid Bus ID or Password.')
        else:
            user = authenticate(request, username=username, password=password)
            if user is not None and user.is_active:
                if role == 'school' and not user.is_school_admin:
                    messages.error(request, 'Access denied. Not a school admin account.')
                elif role == 'parent' and not user.is_parent:
                    messages.error(request, 'Access denied. Not a parent account.')
                else:
                    login(request, user)
                    return redirect_by_role(user)
            else:
                messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')


def redirect_by_role(user):
    if user.is_school_admin:
        return redirect('dashboard:school_dashboard')
    elif user.is_parent:
        return redirect('dashboard:parent_dashboard')
    else:
        return redirect('/')


def logout_view(request):
    if 'bus_login' in request.session:
        request.session.flush()
    else:
        logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('accounts:login')


def bus_logout_view(request):
    request.session.flush()
    messages.success(request, 'Bus session ended successfully.')
    return redirect('accounts:login')
