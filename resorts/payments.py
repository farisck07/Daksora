from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core import signing
from django.conf import settings
from django.http import HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.urls import reverse
from django.utils import timezone
from .models import Resort, Booking
from . import booking_service as service

@login_required
def book_resort(request, slug):
    resort = get_object_or_404(Resort,slug=slug,is_active=True)
    if request.method == 'POST':
        try:
            booking = service.create_booking(request.user,request.POST,resort)
            return redirect('checkout',pk=booking.pk)
        except service.BookingError as exc:
            messages.error(request,str(exc))
    return render(request,'travel/book.html',{'resort':resort,'room_types':resort.room_types.filter(is_available=True),
        'today':timezone.localdate().isoformat(),'payments_enabled':settings.PAYMENTS_ENABLED})

def authorized_booking(request, pk):
    token = request.POST.get('checkout_token') or request.GET.get('token','')
    if token:
        try:
            data = signing.loads(token,salt='daksora-checkout',max_age=900)
            if data['booking'] != pk:
                raise signing.BadSignature()
            return get_object_or_404(Booking,pk=pk,user_id=data['user']), token
        except (signing.BadSignature, KeyError):
            return None, ''
    if request.user.is_authenticated:
        return get_object_or_404(Booking,pk=pk,user=request.user), ''
    return None, ''

def checkout(request,pk):
    booking, token = authorized_booking(request,pk)
    if not booking:
        return HttpResponseBadRequest('Payment link expired. Sign in or refresh the link in the app.')
    from . import finance_service, finance_views
    account = finance_service.for_booking(booking)
    if token:
        # Upgrade the existing mobile bearer link to the shared checkout scope.
        query = request.GET.copy()
        query['token'] = finance_views.token_for(account)
        request.GET = query
        if request.method == 'POST':
            post = request.POST.copy()
            post['checkout_token'] = query['token']
            request.POST = post
    return finance_views.payment_page(request, account.pk)

@require_POST
def verify_payment(request):
    try:
        pk=int(request.POST.get('booking',0))
    except (ValueError,TypeError):
        return HttpResponseBadRequest('Invalid booking.')
    booking, token=authorized_booking(request,pk)
    if not booking:
        return HttpResponseBadRequest('Payment link expired. Sign in to verify this booking.')
    try:
        service.verify(booking,request.POST)
    except service.BookingError as exc:
        messages.error(request,str(exc))
    except Exception:
        messages.error(request,'Payment could not be verified. No paid status has been set. Retry verification or contact support with your payment ID.')
    from urllib.parse import urlencode
    url=reverse('checkout',args=[booking.pk])
    return redirect(url+('?' + urlencode({'token':token}) if token else ''))

@login_required
@require_POST
def cancel_booking(request,pk):
    booking=get_object_or_404(Booking,pk=pk,user=request.user)
    if booking.is_paid:
        return redirect('request_cancellation',pk=pk)
    from . import finance_service
    try:
        finance_service.request_cancel(finance_service.for_booking(booking), 'Unpaid booking cancelled by customer.')
    except service.BookingError as exc:
        messages.error(request,str(exc))
    return redirect('my_bookings')
