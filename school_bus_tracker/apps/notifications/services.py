from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


def send_whatsapp_message(to_number, message):
    """
    Send WhatsApp message via Twilio.
    to_number: phone number with country code e.g. +919876543210
    Returns: (success: bool, sid_or_error: str)
    """
    try:
        from twilio.rest import Client
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)

        # Ensure number has whatsapp: prefix
        if not to_number.startswith('whatsapp:'):
            to_number = f'whatsapp:{to_number}'

        msg = client.messages.create(
            from_=settings.TWILIO_WHATSAPP_FROM,
            body=message,
            to=to_number
        )
        logger.info(f"WhatsApp sent to {to_number}: SID {msg.sid}")
        return True, msg.sid

    except ImportError:
        logger.error("Twilio not installed. Run: pip install twilio")
        return False, "Twilio not installed"
    except Exception as e:
        logger.error(f"WhatsApp send failed to {to_number}: {str(e)}")
        return False, str(e)


def notify_bus_departed(trip):
    """Notify all parents that bus has departed from school."""
    from apps.notifications.models import NotificationLog
    from apps.buses.models import StudentPickup

    bus = trip.bus
    school = bus.school
    trip_time = timezone.localtime(trip.departure_time).strftime('%I:%M %p')

    # Get all students on this bus for this trip
    pickups = StudentPickup.objects.filter(trip=trip).select_related('student')

    notifications_created = []
    for pickup in pickups:
        student = pickup.student
        message = (
            f"🚌 *School Bus Alert*\n\n"
            f"Bus *{bus.bus_name}* ({bus.bus_number}) has departed from "
            f"*{school.name}* at *{trip_time}*.\n\n"
            f"Student: *{student.full_name}* (Class {student.class_name})\n"
            f"The bus is on its way. You will receive a notification when the bus is approaching your stop.\n\n"
            f"_Powered by {school.name} Bus Tracking_"
        )

        recipients = []
        if student.parent_whatsapp:
            recipients.append((student.parent_name, student.parent_whatsapp))
        if student.guardian_whatsapp:
            recipients.append((student.guardian_name, student.guardian_whatsapp))

        for name, phone in recipients:
            log = NotificationLog.objects.create(
                trip=trip,
                student=student,
                notification_type=NotificationLog.TYPE_BUS_DEPARTED,
                recipient_name=name,
                recipient_phone=phone,
                message=message,
                status=NotificationLog.STATUS_PENDING
            )
            success, result = send_whatsapp_message(phone, message)
            if success:
                log.status = NotificationLog.STATUS_SENT
                log.twilio_sid = result
                log.sent_at = timezone.now()
            else:
                log.status = NotificationLog.STATUS_FAILED
                log.error_message = result
            log.save()
            notifications_created.append(log)

    return notifications_created


def notify_student_picked(student_pickup):
    """Notify parents when student is picked up."""
    from apps.notifications.models import NotificationLog

    student = student_pickup.student
    trip = student_pickup.trip
    bus = trip.bus
    pickup_time = timezone.localtime(student_pickup.pickup_time).strftime('%I:%M %p')
    location = student_pickup.pickup_location or student.pickup_location

    message = (
        f"✅ *Pickup Confirmation*\n\n"
        f"*{student.full_name}* has been picked up!\n\n"
        f"📍 Location: *{location}*\n"
        f"🕐 Time: *{pickup_time}*\n"
        f"🚌 Bus: *{bus.bus_name}* ({bus.bus_number})\n\n"
        f"Your child is safely on board. Have a great day!\n\n"
        f"_Powered by {bus.school.name} Bus Tracking_"
    )

    recipients = []
    if student.parent_whatsapp:
        recipients.append((student.parent_name, student.parent_whatsapp))
    if student.guardian_whatsapp:
        recipients.append((student.guardian_name, student.guardian_whatsapp))

    for name, phone in recipients:
        log = NotificationLog.objects.create(
            trip=trip,
            student=student,
            student_pickup=student_pickup,
            notification_type=NotificationLog.TYPE_STUDENT_PICKED,
            recipient_name=name,
            recipient_phone=phone,
            message=message,
            status=NotificationLog.STATUS_PENDING
        )
        success, result = send_whatsapp_message(phone, message)
        if success:
            log.status = NotificationLog.STATUS_SENT
            log.twilio_sid = result
            log.sent_at = timezone.now()
        else:
            log.status = NotificationLog.STATUS_FAILED
            log.error_message = result
        log.save()


def notify_student_dropped(student_pickup):
    """Notify parents when student is dropped off."""
    from apps.notifications.models import NotificationLog

    student = student_pickup.student
    trip = student_pickup.trip
    bus = trip.bus
    drop_time = timezone.localtime(student_pickup.drop_time).strftime('%I:%M %p')
    location = student_pickup.drop_location or student.pickup_location

    message = (
        f"🏠 *Drop Confirmation*\n\n"
        f"*{student.full_name}* has been safely dropped!\n\n"
        f"📍 Location: *{location}*\n"
        f"🕐 Time: *{drop_time}*\n"
        f"🚌 Bus: *{bus.bus_name}* ({bus.bus_number})\n\n"
        f"Your child has reached home safely. Have a great evening!\n\n"
        f"_Powered by {bus.school.name} Bus Tracking_"
    )

    recipients = []
    if student.parent_whatsapp:
        recipients.append((student.parent_name, student.parent_whatsapp))
    if student.guardian_whatsapp:
        recipients.append((student.guardian_name, student.guardian_whatsapp))

    for name, phone in recipients:
        log = NotificationLog.objects.create(
            trip=trip,
            student=student,
            student_pickup=student_pickup,
            notification_type=NotificationLog.TYPE_STUDENT_DROPPED,
            recipient_name=name,
            recipient_phone=phone,
            message=message,
            status=NotificationLog.STATUS_PENDING
        )
        success, result = send_whatsapp_message(phone, message)
        if success:
            log.status = NotificationLog.STATUS_SENT
            log.twilio_sid = result
            log.sent_at = timezone.now()
        else:
            log.status = NotificationLog.STATUS_FAILED
            log.error_message = result
        log.save()


def notify_trip_completed(trip):
    """Notify school admin that trip is completed / bus reached school."""
    from apps.notifications.models import NotificationLog

    bus = trip.bus
    school = bus.school
    arrival_time = timezone.localtime(trip.arrival_time).strftime('%I:%M %p')
    trip_type_label = "Morning" if trip.trip_type == 'morning' else "Afternoon"

    # Notify all parents that bus reached school (morning trip)
    if trip.trip_type == 'morning':
        from apps.buses.models import StudentPickup
        pickups = StudentPickup.objects.filter(
            trip=trip,
            status=StudentPickup.STATUS_PICKED
        ).select_related('student')

        for pickup in pickups:
            student = pickup.student
            message = (
                f"🏫 *Bus Arrived at School*\n\n"
                f"Bus *{bus.bus_name}* has safely arrived at *{school.name}* at *{arrival_time}*.\n\n"
                f"Student: *{student.full_name}* (Class {student.class_name})\n"
                f"Your child has reached school safely!\n\n"
                f"_Powered by {school.name} Bus Tracking_"
            )

            recipients = []
            if student.parent_whatsapp:
                recipients.append((student.parent_name, student.parent_whatsapp))
            if student.guardian_whatsapp:
                recipients.append((student.guardian_name, student.guardian_whatsapp))

            for name, phone in recipients:
                log = NotificationLog.objects.create(
                    trip=trip,
                    student=student,
                    notification_type=NotificationLog.TYPE_BUS_ARRIVED_SCHOOL,
                    recipient_name=name,
                    recipient_phone=phone,
                    message=message,
                    status=NotificationLog.STATUS_PENDING
                )
                success, result = send_whatsapp_message(phone, message)
                if success:
                    log.status = NotificationLog.STATUS_SENT
                    log.twilio_sid = result
                    log.sent_at = timezone.now()
                else:
                    log.status = NotificationLog.STATUS_FAILED
                    log.error_message = result
                log.save()
