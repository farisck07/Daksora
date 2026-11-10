from django.shortcuts import get_object_or_404
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.urls import reverse
from django.conf import settings
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import AnonRateThrottle
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from .models import State, Profile, Resort, TouristPlace, Booking
from .serializers import StateSerializer, ResortSerializer, PlaceSerializer
from . import booking_service as service

class LoginThrottle(AnonRateThrottle):
    scope='login'

@api_view(['GET'])
def states(request):
    return Response({'states':StateSerializer(State.objects.filter(is_active=True),many=True).data})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def select_state(request):
    if not isinstance(request.data.get('state'), str):
        return Response({'message': 'Choose a state.'}, status=400)
    state=get_object_or_404(State,slug=request.data.get('state'),is_active=True)
    profile,_=Profile.objects.get_or_create(user=request.user)
    profile.selected_state=state
    profile.save(update_fields=['selected_state'])
    return Response({'success':True,'state':StateSerializer(state).data})

def filter_state(request,qs,field):
    slug=request.query_params.get('state')
    if not slug and request.user.is_authenticated:
        profile,_=Profile.objects.get_or_create(user=request.user)
        slug=profile.selected_state.slug if profile.selected_state else None
    return qs.filter(**{field:slug}) if slug else qs

@api_view(['GET'])
def stays(request):
    qs=Resort.objects.filter(is_active=True).select_related('district__state').prefetch_related('room_types','facilities')
    qs=filter_state(request,qs,'district__state__slug')
    if request.query_params.get('type'):
        qs=qs.filter(stay_type=request.query_params['type'])
    return Response({'count':qs.count(),'resorts':ResortSerializer(qs,many=True).data})

@api_view(['GET'])
def stay_detail(request,slug):
    obj=get_object_or_404(Resort.objects.select_related('district__state').prefetch_related('room_types','facilities'),slug=slug,is_active=True)
    return Response(ResortSerializer(obj).data)

@api_view(['GET'])
def places(request):
    qs=filter_state(request,TouristPlace.objects.filter(is_active=True).select_related('state').prefetch_related('photos'),'state__slug')
    return Response({'places':PlaceSerializer(qs,many=True).data})

@api_view(['GET'])
def place_detail(request,slug):
    return Response(PlaceSerializer(get_object_or_404(TouristPlace,slug=slug,is_active=True)).data)

def tokens(user):
    refresh=RefreshToken.for_user(user)
    profile,_=Profile.objects.get_or_create(user=user)
    return {'success':True,'access':str(refresh.access_token),'refresh':str(refresh),'username':user.username,
            'email':user.email,'selected_state':StateSerializer(profile.selected_state).data if profile.selected_state else None}

@api_view(['POST'])
@throttle_classes([LoginThrottle])
def login(request):
    if not all(isinstance(request.data.get(key), str) and request.data[key] for key in ('username', 'password')):
        return Response({'success': False, 'message': 'Enter a username and password.'}, status=400)
    user=authenticate(username=request.data.get('username'),password=request.data.get('password'))
    if user:
        from .account_signals import login_notification
        login_notification(user)
        return Response(tokens(user))
    return Response({'success':False,'message':'Invalid username or password.'},status=401)

@api_view(['POST'])
@throttle_classes([LoginThrottle])
def register(request):
    if not all(isinstance(request.data.get(key), str) for key in ('username', 'email', 'password')):
        return Response({'success': False, 'message': 'Username, email and password must be text.'}, status=400)
    username=str(request.data.get('username','')).strip()
    email=str(request.data.get('email','')).strip()
    password=request.data.get('password','')
    user=User(username=username,email=email)
    try:
        if not username or not email or not isinstance(password,str):
            raise ValidationError('Username, email and password are required.')
        validate_email(email)
        validate_password(password,user)
        user.full_clean(exclude=['password'])
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('An account already uses this email.')
        user.set_password(password)
        user.save()
    except (ValidationError,IntegrityError) as exc:
        return Response({'success':False,'message':' '.join(exc.messages) if isinstance(exc,ValidationError) else 'Account already exists.'},status=400)
    return Response(tokens(user),status=201)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile(request):
    p,_=Profile.objects.get_or_create(user=request.user)
    return Response({'username':request.user.username,'email':request.user.email,
        'selected_state':StateSerializer(p.selected_state).data if p.selected_state else None})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_booking(request):
    try:
        booking=service.create_booking(request.user,request.data)
    except service.BookingError as exc:
        return Response({'success':False,'message':str(exc)},status=400)
    from urllib.parse import urlencode
    link=reverse('checkout',args=[booking.pk])+'?'+urlencode({'token':service.checkout_token(booking)})
    return Response({'success':True,'booking_id':booking.pk,'booking_reference':booking.booking_reference,
        'status':'pending','payment_status':'pending','total_price':str(booking.total_price),
        'final_amount':str(booking.final_amount),'amount_paid':'0.00','remaining_amount':str(booking.remaining_amount),
        'checkout_url':request.build_absolute_uri(link),'payments_enabled':settings.PAYMENTS_ENABLED,
        'message':'Request created. Payment is required to confirm this booking.'},status=201)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_booking(request,pk):
    from . import finance_service
    booking=get_object_or_404(Booking,pk=pk,user=request.user)
    try:
        account=finance_service.request_cancel(finance_service.for_booking(booking),request.data.get('reason','Cancellation requested from app.'))
    except service.BookingError as exc:
        return Response({'success':False,'message':str(exc)},status=400)
    return Response({'success':True,'message':'Cancellation requested. Staff will review the refund.' if account.cancellation_status=='requested' else 'Unpaid request cancelled.'})
