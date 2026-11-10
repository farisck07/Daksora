from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Profile, Booking, Notification, PackageEnquiry, State
from .account_forms import AccountForm
from .serializers import StateSerializer

PREFERENCES = {
    'notifications': [('booking_updates','Booking updates','Show stay and payment updates in your inbox.'), ('login_alerts','Sign-in activity','Add a notification when you sign in.'), ('offer_notifications','Travel inspiration','Show travel offers when they are available.')],
    'booking-alerts': [('booking_reminder','Upcoming stay card','Show your next confirmed stay on the dashboard.'), ('checkin_notifications','Check-in countdown','Show how many days remain before your next stay.'), ('cancellation_alerts','Cancellation updates','Include cancellation notifications in your inbox.')],
    'privacy': [('hide_email','Mask my email','Hide your full email address in the profile overview.'), ('show_booking_history','Recent bookings on dashboard','Keep your recent stays visible on your overview. All bookings remain in My bookings.')],
}

def get_profile(user):
    return Profile.objects.get_or_create(user=user)[0]

def inbox(user, profile=None):
    profile = profile or get_profile(user)
    rows = Notification.objects.filter(user=user)
    if not profile.booking_updates:
        rows = rows.exclude(notification_type__in=['booking','payment'])
    if not profile.cancellation_alerts:
        rows = rows.exclude(title__icontains='cancel')
    if not profile.offer_notifications:
        rows = rows.exclude(notification_type='offer')
    return rows.order_by('-created_at','-pk')

def profile_initial(user, profile):
    data = {key:getattr(user,key) for key in ['username','first_name','last_name','email']}
    data.update({key:getattr(profile,key) for key in ['country_code','phone','home_city','bio']})
    return data

def profile_data(user, request=None):
    p = get_profile(user)
    avatar = p.avatar.url if p.avatar else ''
    if avatar and request: avatar = request.build_absolute_uri(avatar)
    return {**profile_initial(user,p), 'full_name':user.get_full_name() or user.username,
            'avatar_url':avatar,'theme_preference':p.theme_preference,
            'email_verified':p.email_verified,'phone_verified':p.phone_verified,
            'joined':user.date_joined.date().isoformat(),
            'selected_state':StateSerializer(p.selected_state).data if p.selected_state else None,
            'preferences':{key:getattr(p,key) for group in PREFERENCES.values() for key,_,_ in group}}

@transaction.atomic
def save_account(user, profile, data):
    old_email, old_phone = user.email, (profile.country_code,profile.phone)
    for key in ['username','first_name','last_name','email']: setattr(user,key,data[key])
    user.save(update_fields=['username','first_name','last_name','email'])
    for key in ['country_code','phone','home_city','bio']: setattr(profile,key,data[key])
    from .models import OTPVerification
    if old_email != user.email:
        profile.email_verified=False
        OTPVerification.objects.filter(user=user, purpose='email', is_used=False).update(is_used=True)
    if old_phone != (profile.country_code,profile.phone):
        profile.phone_verified=False
        OTPVerification.objects.filter(user=user, purpose='phone', is_used=False).update(is_used=True)
    if data.get('remove_avatar'): profile.avatar=''
    if data.get('avatar'): profile.avatar=data['avatar']
    profile.save()

def dashboard_data(user, request=None):
    p = get_profile(user)
    bookings = Booking.objects.filter(user=user).select_related('resort','room_type').order_by('-created_at')
    today = timezone.localdate()
    upcoming = bookings.filter(status='confirmed',check_out__gt=today).order_by('check_in')
    trip = upcoming.first()
    rows = inbox(user,p)
    return {'profile':p,'booking_total':bookings.count(),'upcoming_total':upcoming.count(),
            'package_total':PackageEnquiry.objects.filter(user=user).count(),'unread_total':rows.filter(is_read=False).count(),
            'recent_bookings':bookings[:4] if p.show_booking_history else [],'next_trip':trip if p.booking_reminder else None,
            'days_to_trip':max(0,(trip.check_in-today).days) if trip and p.checkin_notifications else None,
            'recent_updates':rows[:3], 'recent_requests':PackageEnquiry.objects.filter(user=user).select_related('package')[:3],
            'profile_completion':round(sum(bool(v) for v in [user.first_name,user.last_name,user.email,p.phone,p.home_city,p.avatar]) / 6 * 100)}

@login_required
def dashboard(request):
    return render(request,'account/dashboard.html',dashboard_data(request.user,request))

@login_required
def profile_view(request):
    data=dashboard_data(request.user,request)
    email=request.user.email
    data['display_email']=(email[:2]+'•••@'+email.split('@')[-1]) if data['profile'].hide_email and '@' in email else email
    return render(request,'account/profile.html',data)

@login_required
def edit_profile(request):
    p=get_profile(request.user)
    form=AccountForm(request.user,request.POST or None,request.FILES or None,initial=profile_initial(request.user,p))
    if request.method=='POST' and form.is_valid():
        save_account(request.user,p,form.cleaned_data)
        messages.success(request,'Your profile has been updated.')
        return redirect('profile')
    return render(request,'account/edit_profile.html',{'profile':p,'form':form},status=400 if request.method=='POST' else 200)

@login_required
def settings_view(request):
    if request.method=='POST': return edit_profile(request)
    return render(request,'account/settings.html',{'profile':get_profile(request.user)})

@login_required
def theme_preferences(request):
    p=get_profile(request.user)
    if request.method=='POST':
        theme=request.POST.get('theme')
        if theme not in dict(Profile.THEME_CHOICES):
            if request.headers.get('X-Requested-With')=='XMLHttpRequest':return JsonResponse({'message':'Choose light, dark or system.'},status=400)
            messages.error(request,'Choose light, dark or system.')
        else:
            p.theme_preference=theme;p.save(update_fields=['theme_preference'])
            if request.headers.get('X-Requested-With')=='XMLHttpRequest': return JsonResponse({'theme':theme})
            messages.success(request,'Appearance saved to your account.')
            return redirect('theme_preferences')
    return render(request,'account/appearance.html',{'profile':p})

@login_required
def preferences(request, section):
    p=get_profile(request.user)
    fields=PREFERENCES[section]
    if request.method=='POST':
        for key,_,_ in fields: setattr(p,key,request.POST.get(key)=='on')
        p.save(update_fields=[key for key,_,_ in fields])
        messages.success(request,'Your preferences have been saved.')
        return redirect(request.path)
    labels={'notifications':('Notification preferences','Choose the updates you want in your inbox.'),'booking-alerts':('Booking alerts','Keep your next journey close at hand.'),'privacy':('Privacy & display','Control what appears in your account overview.')}
    heading,description=labels[section]
    return render(request,'account/preferences.html',{'profile':p,'heading':heading,'description':description,'options':[{'name':key,'label':label,'description':desc,'enabled':getattr(p,key)} for key,label,desc in fields]})

@login_required
def notifications(request):
    rows=inbox(request.user)
    category=request.GET.get('filter','all')
    if category=='unread':rows=rows.filter(is_read=False)
    elif category in ['booking','payment','system']:rows=rows.filter(notification_type=category)
    else:category='all'
    return render(request,'account/notifications.html',{'notifications':Paginator(rows,15).get_page(request.GET.get('page')),'active_filter':category,'inbox_unread':inbox(request.user).filter(is_read=False).count()})

@login_required
@require_POST
def notification_action(request, pk=None):
    if pk is None: inbox(request.user).filter(is_read=False).update(is_read=True)
    else:
        note=get_object_or_404(Notification,pk=pk,user=request.user)
        note.is_read=request.POST.get('action')!='unread';note.save(update_fields=['is_read'])
    return redirect('notifications')

@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def api_profile(request):
    if request.method=='POST':
        if not isinstance(request.data,dict):return Response({'message':'Send profile fields as an object.'},status=400)
        p=get_profile(request.user)
        data={**profile_initial(request.user,p),**{k:v for k,v in request.data.items() if k in AccountForm.base_fields}}
        form=AccountForm(request.user,data,request.FILES)
        if not form.is_valid():return Response({'message':' '.join(err for values in form.errors.values() for err in values),'errors':form.errors},status=400)
        save_account(request.user,p,form.cleaned_data)
    return Response(profile_data(request.user,request))

@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def api_preferences(request):
    p=get_profile(request.user)
    if request.method=='POST':
        allowed={key for fields in PREFERENCES.values() for key,_,_ in fields}
        values=request.data
        if not isinstance(values,dict):return Response({'message':'Invalid preferences.'},status=400)
        if 'theme_preference' in values and (not isinstance(values['theme_preference'],str) or values['theme_preference'] not in dict(Profile.THEME_CHOICES)):return Response({'message':'Choose light, dark or system.'},status=400)
        for key in allowed & values.keys():
            if not isinstance(values[key],bool):return Response({'message':'Preferences must be true or false.'},status=400)
        for key in allowed & values.keys():setattr(p,key,values[key])
        if 'theme_preference' in values:p.theme_preference=values['theme_preference']
        p.save()
    return Response(profile_data(request.user,request))

@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def api_notifications(request):
    if request.method=='POST':
        if not isinstance(request.data,dict) or request.data.get('action') not in ['read','unread','read_all']:return Response({'message':'Choose a valid notification action.'},status=400)
        if request.data.get('action')=='read_all':inbox(request.user).filter(is_read=False).update(is_read=True)
        else:
            pk=request.data.get('id')
            if not isinstance(pk,int):return Response({'message':'Choose a notification.'},status=400)
            note=get_object_or_404(Notification,user=request.user,pk=pk)
            note.is_read=request.data.get('action')!='unread';note.save(update_fields=['is_read'])
    rows=inbox(request.user)
    if request.query_params.get('filter')=='unread':rows=rows.filter(is_read=False)
    try:page_number=int(request.query_params.get('page',1))
    except (ValueError,TypeError):page_number=1
    page=Paginator(rows,30).get_page(page_number)
    return Response({'unread_count':inbox(request.user).filter(is_read=False).count(),'has_next':page.has_next(),'page':page.number,'notifications':[{'id':n.pk,'title':n.title,'message':n.message,'type':n.notification_type,'is_read':n.is_read,'created_at':n.created_at.isoformat()} for n in page]})

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_dashboard(request):
    d=dashboard_data(request.user,request)
    trip=d['next_trip']
    return Response({'profile':profile_data(request.user,request), 'bookings':d['booking_total'],'upcoming':d['upcoming_total'],'requests':d['package_total'],'unread':d['unread_total'],'completion':d['profile_completion'],
        'next_trip':{'name':trip.resort.name,'check_in':trip.check_in.isoformat(),'check_out':trip.check_out.isoformat(),'reference':trip.booking_reference,'days_away':d['days_to_trip']} if trip else None})

@login_required
def change_password(request):
    """Validate first, then confirm with a short-lived code; never store raw passwords."""
    import secrets
    from django.contrib.auth import update_session_auth_hash
    from django.contrib.auth.forms import PasswordChangeForm
    from django.contrib.auth.hashers import make_password, check_password
    from django.core.mail import send_mail
    from django.utils.crypto import salted_hmac, constant_time_compare
    form = PasswordChangeForm(request.user)
    key = 'daksora_password_change'
    # Remove legacy session data that contained plaintext passwords.
    request.session.pop('password_change_data', None)
    request.session.pop('password_change_otp', None)
    pending = request.session.get(key)
    fingerprint = salted_hmac('daksora-password', request.user.password).hexdigest()
    if pending and (pending['expires'] < timezone.now().timestamp() or pending['attempts'] >= 5 or not constant_time_compare(pending['fingerprint'],fingerprint)):
        request.session.pop(key,None); pending=None
        messages.info(request,'The verification code expired. Please start again.')
    if request.method == 'POST':
        if request.POST.get('action') == 'send_otp':
            form = PasswordChangeForm(request.user,request.POST)
            if form.is_valid():
                if not request.user.email:
                    messages.error(request,'Add an email address to your profile first.')
                    return redirect('edit_profile')
                otp = f'{secrets.randbelow(1000000):06d}'
                try:
                    send_mail('Confirm your Daksora password change',f'Your Daksora verification code is {otp}. It expires in 10 minutes. Do not share this code.',None,[request.user.email],fail_silently=False)
                except Exception:
                    messages.error(request,'We could not send the code. Please try again later.')
                else:
                    request.session[key]={'code_hash':make_password(otp),'password_hash':make_password(form.cleaned_data['new_password1']),'fingerprint':fingerprint,'expires':timezone.now().timestamp()+600,'attempts':0}
                    messages.success(request,'A verification code has been sent to your email.')
                    return redirect('change_password')
        elif request.POST.get('action') == 'verify_otp':
            if not pending:
                messages.error(request,'Request a new verification code to continue.')
            elif not check_password(request.POST.get('otp','').strip(),pending['code_hash']):
                pending['attempts']+=1;request.session[key]=pending
                if pending['attempts']>=5:
                    request.session.pop(key,None);pending=None
                    messages.error(request,'Too many attempts. Please request a new code.')
                else:messages.error(request,'That code is not correct. Please try again.')
            else:
                request.user.password=pending['password_hash'];request.user.save(update_fields=['password'])
                request.session.pop(key,None)
                update_session_auth_hash(request,request.user)
                Notification.objects.create(user=request.user,title='Password updated',message='Your account password was changed successfully.',notification_type='system')
                messages.success(request,'Your password has been changed.')
                return redirect('settings')
    return render(request,'resorts/change_password.html',{'form':form,'otp_sent':bool(pending)})
