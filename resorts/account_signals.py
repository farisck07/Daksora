from django.contrib.auth.signals import user_logged_in
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import Booking, PackageEnquiry, Notification, Profile


def login_notification(user):
    profile,_=Profile.objects.get_or_create(user=user)
    if profile.login_alerts:
        Notification.objects.create(user=user,title='Welcome back to Daksora',message='A new sign-in to your account was recorded. Your next journey is waiting.',notification_type='system')


@receiver(user_logged_in)
def signed_in(sender, user, **kwargs):
    login_notification(user)


@receiver(pre_save, sender=Booking)
@receiver(pre_save, sender=PackageEnquiry)
def remember_status(sender, instance, raw=False, **kwargs):
    if raw:return
    if instance.pk:
        fields=['status','payment_status','cancellation_status'] if sender is Booking else ['status','operator_response']
        instance._previous_account_values=sender.objects.filter(pk=instance.pk).values(*fields).first() or {}


@receiver(post_save, sender=Booking)
def booking_update(sender, instance, created, raw=False, **kwargs):
    if raw:return
    previous=getattr(instance,'_previous_account_values',{})
    reference=f'{instance.resort.name} · {instance.check_in:%d %b %Y}. Reference: {instance.booking_reference}.'
    if created or previous.get('status',instance.status)!=instance.status:
        Notification.objects.create(user=instance.user,title='Stay request received' if created else 'Booking '+instance.get_status_display().lower(),message=f'{reference} Status: {instance.get_status_display()}.',notification_type='booking')
    if not created and previous.get('payment_status',instance.payment_status)!=instance.payment_status:
        Notification.objects.create(user=instance.user,title='Payment '+instance.get_payment_status_display().lower(),message=f'{reference} Payment status: {instance.get_payment_status_display()}. Check your booking for the latest amount and invoice.',notification_type='payment')
    if not created and previous.get('cancellation_status',instance.cancellation_status)!=instance.cancellation_status:
        Notification.objects.create(user=instance.user,title='Cancellation '+instance.get_cancellation_status_display().lower(),message=f'{reference} Cancellation: {instance.get_cancellation_status_display()}. Open My bookings for details.',notification_type='booking')


@receiver(post_save, sender=PackageEnquiry)
def package_update(sender, instance, created, raw=False, **kwargs):
    if raw:return
    previous=getattr(instance,'_previous_account_values',{})
    if created or any(previous.get(k,getattr(instance,k))!=getattr(instance,k) for k in ['status','operator_response']):
        Notification.objects.create(user=instance.user,title='Package request received' if created else 'Your package request has an update',message=f'{instance.package.name} · {instance.short_reference}. {instance.get_status_display()}. Open My package requests for the latest operator response.',notification_type='booking')
