"""Authoritative INR payments. Provider balances are never online debts to Daksora."""
from datetime import timedelta, date
from decimal import Decimal
import uuid
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import (Booking, RoomType, PackageEnquiry, TravelPackage, Notification, PaymentAccount, PaymentOrder,
                     PaymentTransaction, PaymentEvent, PartnerSettlement, PaymentRefund)
from .booking_service import BookingError, money

RATE = Decimal('0.10')
ZERO = Decimal('0.00')


def split(total):
    total = money(total)
    platform = money(total * RATE)
    return platform, money(total - platform)


def event(account, kind, reference='', message=''):
    PaymentEvent.objects.create(account=account, kind=kind, reference=reference[:120], message=message[:300])


def gateway():
    from .booking_service import payment_client
    return payment_client()


@transaction.atomic
def for_booking(booking):
    booking = Booking.objects.select_for_update().select_related('resort','room_type','user').get(pk=booking.pk)
    account = PaymentAccount.objects.filter(booking=booking).first()
    if account:
        return account
    # Early migrations left final_amount=0 on otherwise priced, unpaid bookings.
    # Derive the snapshot without silently rewriting those historical records.
    final = money(booking.final_amount if booking.final_amount > 0 else booking.total_price-booking.discount_amount)
    if final <= 0:
        raise BookingError('This historical booking needs a valid final amount before payment.')
    platform, provider = split(final)
    paid = booking.is_paid or booking.payment_status in ('paid','advance_paid','paid_in_full','refunded')
    status = ('refunded' if booking.payment_status == 'refunded' else
              ('advance_paid' if booking.payment_type == 'advance' else 'paid_in_full')) if paid else booking.payment_status
    account = PaymentAccount.objects.create(booking=booking,user=booking.user,provider=booking.resort.manager,
        provider_name=booking.resort.name,reference=booking.booking_reference,title=booking.resort.name,
        details={'room':booking.room_type.name,'start_date':str(booking.check_in),'end_date':str(booking.check_out),
                 'guests':f'{booking.adults} adults, {booking.children} children','nights':booking.total_nights,
                 'coupon':booking.coupon_code,'terms':'Pay the resort directly at checkout for any Due at Resort amount.'},
        base_amount=booking.total_price,discount_amount=booking.discount_amount,final_amount=final,
        platform_amount=platform,provider_amount=provider,payment_type=booking.payment_type,
        status=booking.status,payment_status=status,amount_paid=booking.amount_paid,
        due_to_provider=max(ZERO,money(final-booking.amount_paid)) if paid and booking.status != 'cancelled' else ZERO,
        expires_at=booking.created_at+timedelta(minutes=15),paid_at=booking.paid_at,
        cancellation_status=booking.cancellation_status,cancellation_reason=booking.cancellation_reason,
        refund_amount=booking.refund_amount,legacy=paid or bool(booking.razorpay_order_id) or booking.final_amount <= 0,
        billing={'full_name':booking.user.get_full_name() or booking.user.username,'email':booking.user.email} if paid else {})
    order = None
    if booking.razorpay_order_id:
        order = PaymentOrder.objects.create(account=account,razorpay_order_id=booking.razorpay_order_id,
            amount=booking.amount_paid if paid else account.online_amount,payment_type=account.payment_type,billing=account.billing)
    if paid:
        tx = PaymentTransaction.objects.create(account=account,order=order,razorpay_order_id=booking.razorpay_order_id or '',
            razorpay_payment_id=booking.razorpay_payment_id or None,amount=booking.amount_paid,payment_type=booking.payment_type,
            status='refunded' if status=='refunded' else 'captured',paid_at=booking.paid_at)
        if booking.payment_type == 'full':
            PartnerSettlement.objects.create(account=account,amount=provider,status='held',note='Historical payment: reconcile previous payouts and refunds before releasing.')
        if booking.razorpay_refund_id:
            PaymentRefund.objects.create(account=account,transaction=tx,amount=booking.refund_amount,
                receipt='legacy-'+uuid.uuid4().hex[:24],razorpay_refund_id=booking.razorpay_refund_id,
                status='processed' if booking.refund_status=='success' else 'review',processed_at=booking.refunded_at)
        event(account,'legacy_import',message='Original amounts preserved. Historical settlements require reconciliation.')
    return account


@transaction.atomic
def approve_package(enquiry, cleaned, actor):
    enquiry = PackageEnquiry.objects.select_for_update().select_related('package','user').get(pk=enquiry.pk)
    package = TravelPackage.objects.select_for_update().get(pk=enquiry.package_id)
    enquiry.package = package
    if not (actor.is_staff or package.provider_id == actor.pk):
        raise BookingError('Only the assigned provider or staff can approve this package.')
    if not package.is_active or enquiry.start_date < timezone.localdate() or enquiry.status == 'closed':
        raise BookingError('This request is not available for booking.')
    if PaymentAccount.objects.filter(package_enquiry=enquiry).exists():
        raise BookingError('A confirmed quote already exists. Its commercial snapshot cannot be overwritten.')
    from .forms import PackageQuoteForm
    form = PackageQuoteForm(cleaned, enquiry=enquiry, actor=actor)
    if not form.is_valid():
        raise BookingError(' '.join(e for errors in form.errors.values() for e in errors))
    data = form.cleaned_data
    if not package.provider_id:
        provider_account=data.get('provider')
        if not provider_account:
            raise BookingError('An administrator must assign a package manager before accepting this request.')
        package.provider=provider_account
        package.save(update_fields=['provider'])
    total = money(data['base_amount'] - data['discount_amount'])
    platform, provider = split(total)
    guide = data.get('guide')
    snapshot = dict(enquiry.estimate)
    snapshot.update(guests=f'{enquiry.travellers} travellers',terms=data['operator_response'],
                    guide_name=guide.name if guide else 'Self-guided',guided_days=enquiry.guided_days,language=enquiry.language)
    account = PaymentAccount.objects.create(package_enquiry=enquiry,user=enquiry.user,provider=package.provider,
        provider_name=package.provider.get_full_name() or package.provider.username,
        reference='DKP-'+enquiry.reference.hex[:16].upper(),title=package.name,details=snapshot,
        base_amount=data['base_amount'],discount_amount=data['discount_amount'],final_amount=total,
        platform_amount=platform,provider_amount=provider,expires_at=data['valid_until'])
    enquiry.status='quoted'; enquiry.operator_response=data['operator_response']; enquiry.guide=guide
    enquiry.save(update_fields=['status','operator_response','guide'])
    event(account,'quote_approved',message=f'Approved by account {actor.pk}; services and guide confirmed by provider.')
    Notification.objects.create(user=enquiry.user,notification_type='booking',title='Package request accepted',
        message=f'{package.name} ({enquiry.short_reference}) is ready for payment. Open My package requests to pay 10% advance or the full amount. Your booking is confirmed after payment verification.')
    return account


@transaction.atomic
def save_billing(account, data):
    account = PaymentAccount.objects.select_for_update().get(pk=account.pk)
    if account.status != 'pending' or PaymentOrder.objects.filter(account=account).exists():
        raise BookingError('Billing is locked after a payment order is created.')
    from .forms import BillingForm
    form = BillingForm(data)
    if not form.is_valid():
        raise BookingError('Please complete all required billing details.')
    account.billing = form.cleaned_data
    account.save(update_fields=['billing'])
    return account


def sync_booking(account, tx=None):
    if not account.booking_id:
        return
    booking = Booking.objects.get(pk=account.booking_id)
    booking.status=account.status; booking.payment_status=account.payment_status
    booking.payment_type=account.payment_type; booking.amount_paid=account.amount_paid
    booking.remaining_amount=account.due_to_provider if account.amount_paid else account.final_amount
    if account.status == 'cancelled':
        booking.remaining_amount=ZERO
        booking.cancelled_at=booking.cancelled_at or timezone.now()
    booking.is_paid=account.payment_status in ('advance_paid','paid_in_full','refunded')
    booking.paid_at=account.paid_at
    booking.cancellation_status=account.cancellation_status; booking.cancellation_reason=account.cancellation_reason
    booking.refund_amount=account.refund_amount
    if tx:
        booking.razorpay_order_id=tx.razorpay_order_id; booking.razorpay_payment_id=tx.razorpay_payment_id
        booking.razorpay_signature=tx.signature
    booking.save()


@transaction.atomic
def start_order(account, payment_type):
    account = PaymentAccount.objects.select_for_update().get(pk=account.pk)
    if payment_type not in ('advance','full'):
        raise BookingError('Choose Pay 10% Advance or Pay Full Amount.')
    if account.amount_paid or account.payment_status in ('advance_paid','paid_in_full','refunded','review') or account.status != 'pending':
        raise BookingError('This booking cannot accept another online payment.')
    if timezone.now() > account.expires_at:
        raise BookingError('This quote or room hold has expired. Make a new request; do not reuse this payment link.')
    if account.booking_id and Booking.objects.get(pk=account.booking_id).status != 'pending':
        raise BookingError('This booking is no longer pending.')
    existing = PaymentOrder.objects.filter(account=account).first()
    if existing:
        if existing.payment_type != payment_type:
            raise BookingError('The selected plan is locked to an existing payment order. Resume that payment to avoid a duplicate charge.')
        return existing
    from .forms import BillingForm
    if not BillingForm(account.billing).is_valid():
        raise BookingError('Complete billing details before payment.')
    # Write before contacting the provider, serializing concurrent requests on SQLite too.
    account.payment_type=payment_type
    account.save(update_fields=['payment_type'])
    amount = account.online_amount
    if amount < Decimal('1.00'):
        raise BookingError('The selected online payment must be at least INR 1.')
    result = gateway().order.create(data={'amount':int(amount*100),'currency':'INR','receipt':account.reference,
                                        'notes':{'reference':account.reference,'plan':payment_type}})
    if not isinstance(result.get('id'),str) or not result['id'].startswith('order_'):
        raise BookingError('The payment provider returned an invalid order. Contact support before retrying.')
    order=PaymentOrder.objects.create(account=account,razorpay_order_id=result['id'],amount=amount,
                                     payment_type=payment_type,billing=account.billing)
    if account.booking_id:
        Booking.objects.filter(pk=account.booking_id).update(payment_type=payment_type,razorpay_order_id=order.razorpay_order_id)
    event(account,'order_created',order.razorpay_order_id)
    return order


def verify_signature(account, data):
    order = PaymentOrder.objects.filter(account=account,razorpay_order_id=str(data.get('order_id',''))).first()
    pid = str(data.get('payment_id',''))[:100]
    signature = str(data.get('signature',''))[:255]
    if not order or not pid or not signature:
        raise BookingError('The payment does not match this booking.')
    client=gateway()
    try:
        client.utility.verify_payment_signature({'razorpay_order_id':order.razorpay_order_id,
            'razorpay_payment_id':pid,'razorpay_signature':signature})
    except Exception as exc:
        raise BookingError('The payment signature could not be verified.') from exc
    existing=PaymentTransaction.objects.filter(razorpay_payment_id=pid,status__in=['captured','refunded','review']).first()
    if existing:
        if existing.account_id != account.pk:
            raise BookingError('This payment belongs to another booking.')
        return PaymentAccount.objects.get(pk=account.pk)
    payment=client.payment.fetch(pid)
    if payment.get('status') != 'captured':
        if payment.get('status') == 'failed':
            record_payment(order,payment)
        raise BookingError('Payment has not been captured. Use Check payment status shortly; do not pay again if money was debited.')
    return record_payment(order,payment,signature,expected_id=pid)


@transaction.atomic
def record_payment(order, payment, signature='', expected_id=None):
    account = PaymentAccount.objects.select_for_update().get(pk=order.account_id)
    pid=payment.get('id')
    if not pid or (expected_id and pid != expected_id) or payment.get('order_id') != order.razorpay_order_id or payment.get('currency') != 'INR' or payment.get('amount') != int(order.amount*100):
        raise BookingError('Gateway order, currency or amount does not match the stored payment.')
    previous=PaymentTransaction.objects.filter(razorpay_payment_id=pid).first()
    if previous and previous.account_id != account.pk:
        raise BookingError('Payment is already linked to another booking.')
    if previous and (previous.status in ('captured','refunded','review') or (previous.status == 'failed' and payment.get('status') == 'failed')):
        return account
    status=payment.get('status')
    if status not in ('captured','failed'):
        return account
    tx=previous or PaymentTransaction(account=account,order=order,razorpay_order_id=order.razorpay_order_id,
        razorpay_payment_id=pid,amount=order.amount,payment_type=order.payment_type)
    tx.signature=signature or tx.signature
    tx.method=str(payment.get('method') or 'razorpay')[:30]
    tx.status=status
    if status=='failed':
        tx.save()
        if not account.amount_paid and account.status=='pending':
            account.payment_status='failed'; account.save(update_fields=['payment_status']); sync_booking(account)
        event(account,'payment_failed',pid)
        return account
    tx.paid_at=timezone.now()
    manual = account.status != 'pending' or bool(account.amount_paid)
    if account.booking_id:
        booking=Booking.objects.select_for_update().get(pk=account.booking_id)
        room=RoomType.objects.select_for_update().get(pk=booking.room_type_id)
        confirmed=Booking.objects.filter(room_type=room,status__in=['confirmed','completed'],check_in__lt=booking.check_out,check_out__gt=booking.check_in).exclude(pk=booking.pk).count()
        manual = manual or booking.status != 'pending' or confirmed >= room.total_rooms or booking.check_in < timezone.localdate()
    elif date.fromisoformat(account.details['start_date']) < timezone.localdate():
        manual=True
    if manual:
        tx.status='review'; tx.save()
        # Preserve the first successful booking; record any extra charge separately.
        if not account.amount_paid:
            account.payment_status='review'; account.amount_paid=order.amount
            account.paid_at=tx.paid_at; account.save(); sync_booking(account,tx)
        event(account,'payment_review',pid,'Captured funds need manual reconciliation. Do not charge the customer again.')
        return account
    tx.save()
    account.payment_type=order.payment_type
    account.billing=order.billing
    account.amount_paid=order.amount
    account.due_to_provider=account.provider_amount if order.payment_type=='advance' else ZERO
    account.payment_status='advance_paid' if order.payment_type=='advance' else 'paid_in_full'
    account.status='confirmed'; account.paid_at=tx.paid_at
    account.save()
    if order.payment_type=='full':
        PartnerSettlement.objects.get_or_create(account=account,defaults={'amount':account.provider_amount})
    event(account,'payment_captured',pid)
    sync_booking(account,tx)
    if account.package_enquiry_id:
        # Package confirmation is also available in the account payment history.
        from .models import Notification, Profile
        prefs,_=Profile.objects.get_or_create(user=account.user)
        if prefs.booking_updates:
            Notification.objects.create(user=account.user,title='Package booking confirmed',message=f'{account.reference} · {account.title}. {account.get_payment_status_display()}. {account.due_label}: INR {account.due_to_provider}.',notification_type='payment')
    return account


def reconcile(account):
    order=PaymentOrder.objects.filter(account=account).first()
    if not order:
        raise BookingError('No payment order has been created for this booking.')
    payments=gateway().order.payments(order.razorpay_order_id)
    for payment in payments.get('items',[]):
        if payment.get('status') in ('captured','failed'):
            record_payment(order,payment)
    return PaymentAccount.objects.get(pk=account.pk)


@transaction.atomic
def request_cancel(account, reason):
    account=PaymentAccount.objects.select_for_update().get(pk=account.pk)
    if account.status not in ('pending','confirmed') or account.cancellation_status=='requested':
        raise BookingError('This booking cannot accept another cancellation request.')
    if account.payment_status=='review':
        raise BookingError('Contact support to reconcile this payment before cancellation.')
    reason=str(reason).strip()[:2000]
    if not reason:
        raise BookingError('Enter a cancellation reason.')
    account.cancellation_reason=reason
    if account.amount_paid or account.verified:
        account.cancellation_status='requested'
        PartnerSettlement.objects.filter(account=account,status='pending').update(status='held',note='Cancellation under review.')
    else:
        account.status='cancelled'; account.cancellation_status='approved'
    account.save(); sync_booking(account)
    event(account,'cancellation_requested',message=reason)
    return account


def approve_cancel(account):
    # Preserve the existing policy: staff review, full online amount eligible within 24 hours.
    with transaction.atomic():
        account=PaymentAccount.objects.select_for_update().get(pk=account.pk)
        if account.cancellation_status!='requested':
            raise BookingError('No cancellation request is awaiting review.')
        settlement=PartnerSettlement.objects.filter(account=account).first()
        if settlement and settlement.status=='settled':
            raise BookingError('A partner payout was recorded. Reconcile that payout before refunding; no refund was sent.')
        if PaymentRefund.objects.filter(account=account).exists():
            raise BookingError('A refund already exists. Check its status; never submit a second refund.')
        eligible=bool(account.paid_at and timezone.now() <= account.paid_at+timedelta(hours=24))
        account.status='cancelled'; account.cancellation_status='approved'; account.due_to_provider=ZERO
        account.save(); sync_booking(account)
        if settlement:
            settlement.status='held'; settlement.note='Cancellation: reconcile refund or retained provider entitlement.'; settlement.save()
        if not eligible or not account.amount_paid:
            if account.booking_id:
                Booking.objects.filter(pk=account.booking_id).update(refund_status='not_eligible')
            event(account,'cancellation_approved',message='Outside existing 24-hour online refund window, or no online payment.')
            return account
        tx=account.transactions.filter(status='captured').first()
        if not tx or not tx.razorpay_payment_id:
            raise BookingError('Payment ID is missing; reconcile this legacy booking before approving a refund.')
        refund=PaymentRefund.objects.create(account=account,transaction=tx,amount=tx.amount,
            receipt='DKR-'+uuid.uuid4().hex[:28])
    # Reservation is committed before the external request. Ambiguous responses are not retried.
    try:
        result=gateway().payment.refund(tx.razorpay_payment_id,{'amount':int(refund.amount*100),'receipt':refund.receipt,
            'notes':{'daksora_refund':refund.receipt}})
        apply_refund(refund,result)
    except Exception:
        PaymentRefund.objects.filter(pk=refund.pk,status='processing',razorpay_refund_id__isnull=True).update(status='review')
        event(account,'refund_review',refund.receipt,'Provider response uncertain. Reconcile by receipt before any further refund action.')
    return PaymentAccount.objects.get(pk=account.pk)


@transaction.atomic
def apply_refund(refund, result):
    refund=PaymentRefund.objects.select_for_update().get(pk=refund.pk)
    account=PaymentAccount.objects.select_for_update().get(pk=refund.account_id)
    if (result.get('payment_id') != refund.transaction.razorpay_payment_id or result.get('amount') != int(refund.amount*100)
        or not result.get('id') or (refund.razorpay_refund_id and result['id'] != refund.razorpay_refund_id)):
        raise BookingError('Refund details do not match the original payment.')
    if refund.status=='processed':
        return account
    refund.razorpay_refund_id=result['id']
    refund.status={'processed':'processed','failed':'failed','pending':'processing'}.get(result.get('status'),'review')
    if refund.status=='processed':
        refund.processed_at=timezone.now()
        account.refund_amount=refund.amount; account.payment_status='refunded'
        account.status='cancelled'; account.cancellation_status='refunded'; account.due_to_provider=ZERO
        account.save()
        PaymentTransaction.objects.filter(pk=refund.transaction_id).update(status='refunded')
        PartnerSettlement.objects.filter(account=account).exclude(status='settled').update(status='cancelled',note='Online payment refunded.')
        sync_booking(account)
    refund.save()
    if account.booking_id:
        Booking.objects.filter(pk=account.booking_id).update(razorpay_refund_id=refund.razorpay_refund_id,
            refund_status='success' if refund.status=='processed' else refund.status,refunded_at=refund.processed_at)
    event(account,'refund_'+refund.status,refund.razorpay_refund_id)
    return account


def reconcile_refund(account):
    refund=PaymentRefund.objects.filter(account=account).first()
    if not refund:
        raise BookingError('No refund request exists.')
    client=gateway()
    if refund.razorpay_refund_id:
        return apply_refund(refund,client.refund.fetch(refund.razorpay_refund_id))
    result=client.payment.fetch_multiple_refund(refund.transaction.razorpay_payment_id)
    matches=[r for r in result.get('items',[]) if r.get('receipt')==refund.receipt or (r.get('notes') or {}).get('daksora_refund')==refund.receipt]
    if len(matches)!=1:
        raise BookingError('Refund not identified unambiguously. Review the Razorpay dashboard using the stored receipt; no new refund was sent.')
    return apply_refund(refund,matches[0])


@transaction.atomic
def reject_cancel(account):
    account=PaymentAccount.objects.select_for_update().get(pk=account.pk)
    if account.cancellation_status!='requested' or PaymentRefund.objects.filter(account=account).exists():
        raise BookingError('This cancellation cannot be rejected.')
    account.cancellation_status='rejected'; account.save(update_fields=['cancellation_status'])
    PartnerSettlement.objects.filter(account=account,status='held',note='Cancellation under review.').update(status='pending',note='')
    sync_booking(account); event(account,'cancellation_rejected')
    return account


@transaction.atomic
def record_settlement(account, actor, reference):
    account=PaymentAccount.objects.select_for_update().get(pk=account.pk)
    reference=str(reference).strip()
    if not actor.is_staff or not reference or len(reference)>120:
        raise BookingError('Staff access and a valid transfer reference are required.')
    row=PartnerSettlement.objects.select_for_update().filter(account=account).first()
    if not row or row.status!='pending' or account.payment_status!='paid_in_full' or account.status not in ('confirmed','completed') or account.cancellation_status=='requested':
        raise BookingError('This settlement is not eligible to be recorded as paid.')
    row.status='settled'; row.reference=reference; row.settled_at=timezone.now(); row.recorded_by=actor; row.save()
    event(account,'settlement_recorded',reference,f'Recorded by staff account {actor.pk}. External transfer completed separately.')
    return row
