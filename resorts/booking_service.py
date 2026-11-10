from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Q
from django.conf import settings
from django.utils import timezone
from django.core import signing
from .models import Booking, RoomType, Coupon
import razorpay
import requests

class BookingError(ValueError):
    pass

def money(value):
    return Decimal(value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

def whole_number(value):
    text = str(value)
    if isinstance(value, bool) or not text.isascii() or not text.isdecimal() or len(text) > 19:
        raise ValueError('Expected a whole number.')
    number = int(text)
    if number > 9223372036854775807:
        raise ValueError('Number is too large.')
    return number

class GatewaySession(requests.Session):
    def request(self, method, url, **kwargs):
        kwargs.setdefault('timeout', (5, 20))
        return super().request(method, url, **kwargs)


def payment_client():
    if not settings.PAYMENTS_ENABLED:
        raise BookingError('Online payments are not configured. Your request remains unpaid.')
    return razorpay.Client(session=GatewaySession(), auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

def due(booking):
    return money(booking.final_amount * (Decimal('0.10') if booking.payment_type == 'advance' else Decimal('1')))

def occupied(room, ci, co):
    cutoff = timezone.now() - timedelta(minutes=15)
    return Booking.objects.filter(room_type=room, check_in__lt=co, check_out__gt=ci).filter(
        Q(status='confirmed') | Q(status='pending', created_at__gte=cutoff)).count()

@transaction.atomic
def create_booking(user, data, resort=None):
    try:
        ci = date.fromisoformat(str(data.get('check_in','')))
        co = date.fromisoformat(str(data.get('check_out','')))
        adults = whole_number(data.get('adults', 1))
        children = whole_number(data.get('children', 0))
        room_id = whole_number(data.get('room_type_id', data.get('room_type', 0)))
        resort_id = resort.pk if resort else whole_number(data.get('resort_id',0))
    except (ValueError, TypeError):
        raise BookingError('Enter valid dates, a room, and whole-number guest counts.')
    if ci < timezone.localdate() or co <= ci or (co-ci).days > 60:
        raise BookingError('Choose a future check-in and a later check-out, up to 60 nights.')
    try:
        room = RoomType.objects.select_for_update().select_related('resort').get(pk=room_id, resort_id=resort_id, is_available=True, resort__is_active=True)
    except RoomType.DoesNotExist:
        raise BookingError('This room is not available at the selected stay.')
    if adults < 1 or adults > room.max_adults or children < 0 or children > room.max_children:
        raise BookingError(f'This room allows up to {room.max_adults} adults and {room.max_children} children.')
    if room.resort.is_demo:
        raise BookingError('This is a sample listing and cannot accept bookings.')
    if occupied(room, ci, co) >= room.total_rooms:
        raise BookingError('This room is fully booked for your dates.')
    total = money(room.price_per_night * (co-ci).days)
    if total <= 0:
        raise BookingError('This room needs a valid nightly rate before booking.')
    discount = Decimal('0.00')
    code = str(data.get('coupon_code','')).strip().upper()
    if code:
        coupon = Coupon.objects.filter(code=code, is_active=True, valid_from__lte=timezone.now(), valid_to__gte=timezone.now(), minimum_amount__lte=total).first()
        if not coupon:
            raise BookingError('This coupon is invalid, expired, or below its minimum amount.')
        discount = money(max(Decimal('0'),min(total, total*coupon.discount_value/100 if coupon.discount_type == 'percentage' else coupon.discount_value)))
    final = money(total-discount)
    if final <= 0:
        raise BookingError('This coupon leaves no payable amount. Contact the property to arrange this booking.')
    payment_type = data.get('payment_type','full')
    if payment_type not in ['full','advance']:
        raise BookingError('Select full payment or a 10% advance.')
    # Client-supplied status, totals, payment IDs, and discounts are never trusted.
    return Booking.objects.create(user=user,resort=room.resort,room_type=room,check_in=ci,check_out=co,
        adults=adults,children=children,total_price=total,final_amount=final,discount_amount=discount,
        coupon_code=code,payment_type=payment_type,amount_paid=0,remaining_amount=final,
        status='pending',payment_status='pending',is_paid=False,payment_method='razorpay',
        special_requests=str(data.get('special_requests',''))[:2000])

def start_payment(booking):
    from . import finance_service
    account = finance_service.for_booking(booking)
    finance_service.start_order(account, booking.payment_type)
    return Booking.objects.get(pk=booking.pk)


def verify(booking, data):
    from . import finance_service
    account = finance_service.for_booking(booking)
    finance_service.verify_signature(account, data)
    return Booking.objects.get(pk=booking.pk)


def checkout_token(booking):
    return signing.dumps({'booking':booking.pk,'user':booking.user_id},salt='daksora-checkout')
