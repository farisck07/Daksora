from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.db.models import Q, Avg, Sum
from django.http import JsonResponse
from datetime import date
import random
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.core.mail import send_mail
from .models import Resort, District, Facility, RoomType, Booking, Review
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .serializers import ResortSerializer
from django.contrib.auth import authenticate
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import permission_classes
from django.contrib.auth.models import User
from decimal import Decimal
from .models import Notification
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Count
from .models import Booking
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
from .models import Profile, OTPVerification
import requests
import razorpay
from io import BytesIO
from django.core.mail import EmailMessage
from django.contrib.admin.views.decorators import staff_member_required
import csv
from django.db.models.functions import TruncMonth
from .models import (Resort,District,Facility,RoomType,Booking,Review,Coupon)
from .forms import ReviewForm, RoomCreateForm, RoomUpdateForm
from django.db import transaction


def generate_invoice_pdf(booking):
    from .finance_service import for_booking
    from .finance_views import receipt_pdf
    return receipt_pdf(for_booking(booking)).content


def send_booking_confirmation_email(booking):

    user_email = booking.user.email

    if not user_email:
        return

    customer_name = (
        booking.user.get_full_name()
        or booking.user.username
    )

    payment_text = booking.get_payment_status_display()

    if booking.discount_amount > 0:
        coupon_text = f"""
Coupon Code: {booking.coupon_code}
Discount Amount: ₹{booking.discount_amount}
Final Amount: ₹{booking.final_amount}
"""
    else:
        coupon_text = f"""
Final Amount: ₹{booking.total_price}
"""

    subject = f"Booking Confirmation - {booking.booking_reference}"

    message = f"""
Hello {customer_name},

Thank you for booking with Daksora Premium Resorts.

Your booking has been confirmed successfully.

Booking Details
-------------------------
Booking Reference: {booking.booking_reference}
Resort: {booking.resort.name}
Room Type: {booking.room_type.name}

Check-in: {booking.check_in}
Check-out: {booking.check_out}
Total Nights: {booking.total_nights}

Guests: {booking.adults} Adults, {booking.children} Children

Payment Details
-------------------------
Total Amount: ₹{booking.total_price}
{coupon_text}
Amount Paid: ₹{booking.amount_paid}
Due at Resort (pay directly): ₹{booking.remaining_amount}
Payment Method: {booking.get_payment_method_display()}
Payment Status: {payment_text}

Booking Status: {booking.get_status_display()}

You can download your invoice from your booking confirmation page.

Thank you,
Daksora Premium Resorts
"""

    send_mail(
        subject=subject,
        message=message,
        from_email=None,
        recipient_list=[user_email],
        fail_silently=True,
    )


def home(request):
    featured_resorts = Resort.objects.filter(is_featured=True, is_active=True).prefetch_related('facilities', 'district', 'room_types')[:6]
    districts = District.objects.all()[:8]
    context = {
        'featured_resorts': featured_resorts,
        'districts': districts,
        'total_resorts': Resort.objects.filter(is_active=True).count(),
        'total_districts': District.objects.count(),
        'categories': Resort.CATEGORY_CHOICES,
    }
    return render(request, 'resorts/home.html', context)


def resort_list(request):
    resorts = Resort.objects.filter(is_active=True).prefetch_related('facilities', 'district', 'room_types')
    districts = District.objects.all()
    facilities = Facility.objects.all()
    district_id = request.GET.get('district')
    category = request.GET.get('category')
    search = request.GET.get('search', '').strip()
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    min_rating = request.GET.get('min_rating')
    facility_ids = request.GET.getlist('facilities')
    if district_id:
        resorts = resorts.filter(district_id=district_id)
    if category:
        resorts = resorts.filter(category=category)
    if search:
        resorts = resorts.filter(Q(name__icontains=search)|Q(district__name__icontains=search)|Q(short_description__icontains=search))
    if min_rating:
        resorts = resorts.filter(rating__gte=min_rating)
    if facility_ids:
        for fid in facility_ids:
            resorts = resorts.filter(facilities__id=fid)
    if min_price or max_price:
        ids = []
        for r in resorts:
            rt = r.room_types.filter(is_available=True).order_by('price_per_night').first()
            if rt:
                p = float(rt.price_per_night)
                if min_price and p < float(min_price): continue
                if max_price and p > float(max_price): continue
                ids.append(r.id)
        resorts = Resort.objects.filter(id__in=ids).prefetch_related('facilities','district','room_types')
    sort = request.GET.get('sort', '-rating')
    if sort in ['-rating','name','-created_at']:
        resorts = resorts.order_by(sort)
    context = {
        'resorts': resorts, 'districts': districts, 'facilities': facilities,
        'categories': Resort.CATEGORY_CHOICES, 'selected_district': district_id,
        'selected_category': category, 'search': search, 'sort': sort,
    }
    return render(request, 'resorts/resort_list.html', context)


def resort_detail(request, slug):
    resort = get_object_or_404(Resort, slug=slug, is_active=True)
    room_types = resort.room_types.filter(is_available=True)
    reviews = resort.reviews.select_related('user').order_by('-created_at')[:10]
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or resort.rating
    similar_resorts = Resort.objects.filter(district=resort.district, is_active=True).exclude(id=resort.id)[:3]
    user_review = None
    if request.user.is_authenticated:
        try:
            user_review = Review.objects.get(user=request.user, resort=resort)
        except Review.DoesNotExist:
            pass
    return render(request, 'resorts/resort_detail.html', {
        'resort': resort, 'room_types': room_types, 'reviews': reviews,
        'avg_rating': avg_rating, 'similar_resorts': similar_resorts, 'user_review': user_review,
    })





@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).select_related('resort','room_type').order_by('-created_at')
    from .finance_service import for_booking
    for booking in bookings:
        if booking.final_amount > 0 or booking.total_price > booking.discount_amount:
            for_booking(booking)
    return render(request, 'resorts/my_bookings.html', {'bookings': bookings})




@login_required
@require_POST
@transaction.atomic
def add_review(request, slug):
    resort = get_object_or_404(Resort.objects.select_for_update(), slug=slug, is_active=True)
    form = ReviewForm(request.POST, instance=Review.objects.filter(user=request.user, resort=resort).first())
    if form.is_valid():
        review = form.save(commit=False)
        review.user, review.resort = request.user, resort
        review.save()
        summary = Review.objects.filter(resort=resort).aggregate(average=Avg('rating'), count=Count('pk'))
        resort.rating = round(summary['average'], 1)
        resort.total_reviews = summary['count']
        resort.save(update_fields=['rating', 'total_reviews'])
        messages.success(request, 'Review submitted!')
    else:
        messages.error(request, ' '.join(str(error) for errors in form.errors.values() for error in errors))
    return redirect('resort_detail', slug=slug)


def district_resorts(request, pk):
    district = get_object_or_404(District, pk=pk)
    resorts = Resort.objects.filter(district=district, is_active=True).prefetch_related('room_types')
    return render(request, 'resorts/district_resorts.html', {'district': district, 'resorts': resorts})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    form = UserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Welcome, {user.username}!')
        return redirect('home')
    return render(request, 'resorts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    form = AuthenticationForm(data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, f'Welcome back, {user.username}!')
        return redirect(request.GET.get('next', 'home'))
    return render(request, 'resorts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')


# ── REST API ──────────────────────────────────────────────────────────────────

def api_resorts(request):
    resorts = []
    for r in Resort.objects.filter(is_active=True).select_related('district').prefetch_related('room_types'):
        cheapest = r.room_types.filter(is_available=True).order_by('price_per_night').first()
        resorts.append({
            'id': r.id, 'name': r.name, 'slug': r.slug, 'category': r.category,
            'category_display': r.get_category_display(), 'rating': str(r.rating),
            'total_reviews': r.total_reviews, 'district': r.district.name,
            'short_description': r.short_description, 'address': r.address,
            'phone': r.phone, 'image_url': r.image_url, 'is_featured': r.is_featured,
            'price_from': str(cheapest.price_per_night) if cheapest else None,
        })
    return JsonResponse({'count': len(resorts), 'resorts': resorts})


def api_resort_detail(request, slug):
    resort = get_object_or_404(Resort, slug=slug, is_active=True)
    return JsonResponse({
        'id': resort.id, 'name': resort.name, 'slug': resort.slug,
        'category': resort.category, 'category_display': resort.get_category_display(),
        'rating': str(resort.rating), 'total_reviews': resort.total_reviews,
        'description': resort.description, 'short_description': resort.short_description,
        'address': resort.address, 'phone': resort.phone, 'email': resort.email,
        'website': resort.website, 'image_url': resort.image_url, 'is_featured': resort.is_featured,
        'district': {'id': resort.district.id, 'name': resort.district.name},
        'facilities': list(resort.facilities.values('id', 'name', 'icon')),
        'room_types': [
            {'id': rt.id, 'name': rt.name, 'description': rt.description,
             'price_per_night': str(rt.price_per_night), 'max_adults': rt.max_adults,
             'max_children': rt.max_children, 'is_available': rt.is_available}
            for rt in resort.room_types.filter(is_available=True)
        ],
        'reviews': [
            {'user': rv.user.username, 'rating': rv.rating, 'title': rv.title,
             'comment': rv.comment, 'date': rv.created_at.strftime('%Y-%m-%d')}
            for rv in resort.reviews.select_related('user').order_by('-created_at')[:5]
        ],
    })


def api_districts(request):
    return JsonResponse({'districts': [
        {'id': d.id, 'name': d.name, 'description': d.description,
         'resort_count': d.resorts.filter(is_active=True).count()}
        for d in District.objects.all()
    ]})

@login_required
def profile_view(request):
    return render(request, "resorts/profile.html")

@login_required
def settings_view(request):
    if request.method == "POST":
        user = request.user
        user.username = request.POST.get("username")
        user.email = request.POST.get("email")
        user.first_name = request.POST.get("first_name")
        user.last_name = request.POST.get("last_name")
        user.save()

        messages.success(request, "Profile updated successfully")
        return redirect("profile")

    return render(request, "resorts/settings.html")

@login_required
def change_password_view(request):
    """
    Password change with email OTP verification.
    """

    if request.method == "POST":

        action = request.POST.get("action")

        if action == "send_otp":

            form = PasswordChangeForm(request.user, request.POST)

            if form.is_valid():

                if not request.user.email:
                    messages.error(
                        request,
                        "Your account does not have an email address. Please add an email first."
                    )
                    return redirect("change_password")

                otp = str(random.randint(100000, 999999))

                request.session["password_change_otp"] = otp
                request.session["password_change_data"] = {
                    "old_password": request.POST.get("old_password"),
                    "new_password1": request.POST.get("new_password1"),
                    "new_password2": request.POST.get("new_password2"),
                }

                send_mail(
                    subject="Your Password Change OTP - Daksora",
                    message=f"""
Hello {request.user.get_full_name() or request.user.username},

Your OTP for changing your password is:

{otp}

Do not share this OTP with anyone.

Thank you,
Daksora Premium Resorts
""",
                    from_email=None,
                    recipient_list=[request.user.email],
                    fail_silently=False,
                )

                messages.success(
                    request,
                    "OTP sent to your registered email address."
                )

                return redirect("change_password")

            messages.error(
                request,
                "Please enter valid old password and new password before sending OTP."
            )

        elif action == "verify_otp":

            entered_otp = request.POST.get("otp", "").strip()
            session_otp = request.session.get("password_change_otp")
            saved_data = request.session.get("password_change_data")

            if not session_otp or not saved_data:
                messages.error(
                    request,
                    "OTP expired or missing. Please send OTP again."
                )
                return redirect("change_password")

            if entered_otp != session_otp:
                messages.error(
                    request,
                    "Invalid OTP. Please check your email and try again."
                )
                return redirect("change_password")

            form = PasswordChangeForm(request.user, saved_data)

            if form.is_valid():
                user = form.save()
                update_session_auth_hash(request, user)

                request.session.pop("password_change_otp", None)
                request.session.pop("password_change_data", None)

                messages.success(
                    request,
                    "Password changed successfully."
                )

                return redirect("settings")

            messages.error(
                request,
                "Password details are invalid. Please try again."
            )

    else:
        form = PasswordChangeForm(request.user)

    otp_sent = bool(request.session.get("password_change_otp"))

    return render(
        request,
        "resorts/change_password.html",
        {
            "form": form,
            "otp_sent": otp_sent,
        }
    )

@login_required
def edit_profile(request):
    profile, created = Profile.objects.get_or_create(user=request.user)

    countries = [
        {"code": "IN", "dial_code": "+91"},
        {"code": "AE", "dial_code": "+971"},
        {"code": "SA", "dial_code": "+966"},
        {"code": "QA", "dial_code": "+974"},
        {"code": "KW", "dial_code": "+965"},
        {"code": "OM", "dial_code": "+968"},
        {"code": "BH", "dial_code": "+973"},
        {"code": "US", "dial_code": "+1"},
        {"code": "GB", "dial_code": "+44"},
        {"code": "AU", "dial_code": "+61"},
        {"code": "PK", "dial_code": "+92"},
        {"code": "BD", "dial_code": "+880"},
        {"code": "LK", "dial_code": "+94"},
        {"code": "NP", "dial_code": "+977"},
        {"code": "MY", "dial_code": "+60"},
        {"code": "SG", "dial_code": "+65"},
        {"code": "DE", "dial_code": "+49"},
        {"code": "FR", "dial_code": "+33"},
        {"code": "IT", "dial_code": "+39"},
        {"code": "JP", "dial_code": "+81"},
        {"code": "CN", "dial_code": "+86"},
    ]

    if request.method == "POST":
        user = request.user

        old_email = user.email
        old_phone = profile.phone
        old_country_code = profile.country_code

        new_email = request.POST.get("email", user.email).strip()
        new_phone = request.POST.get("phone", profile.phone).strip()
        new_country_code = request.POST.get(
            "country_code",
            profile.country_code
        ).strip()

        user.username = request.POST.get("username", user.username).strip()
        user.email = new_email
        user.first_name = request.POST.get("first_name", user.first_name).strip()
        user.last_name = request.POST.get("last_name", user.last_name).strip()
        user.save()

        profile.country_code = new_country_code
        profile.phone = new_phone

        if new_email != old_email:
            profile.email_verified = False

        if new_phone != old_phone or new_country_code != old_country_code:
            profile.phone_verified = False

        profile.save()

        messages.success(request, "Profile updated successfully")
        return redirect("profile")

    return render(request, "resorts/edit_profile.html", {
        "profile": profile,
        "countries": countries,
    })

@login_required
def notification_settings(request):

    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":

        profile.booking_updates = bool(
            request.POST.get("booking_updates")
        )

        profile.offer_notifications = bool(
            request.POST.get("offer_notifications")
        )

        profile.email_alerts = bool(
            request.POST.get("email_alerts")
        )

        profile.push_notifications = bool(
            request.POST.get("push_notifications")
        )

        profile.save()

        messages.success(
            request,
            "Notification preferences updated successfully"
        )

        return redirect("settings")

    return render(
        request,
        "resorts/notification_settings.html",
        {
            "profile": profile
        }
    )

@login_required
def theme_preferences(request):

    if request.method == "POST":

        # save theme preference later

        return redirect('settings')

    return render(request, 'resorts/theme_preferences.html')


@login_required
def privacy_settings(request):

    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":

        profile.profile_visibility = bool(
            request.POST.get("profile_visibility")
        )

        profile.show_booking_history = bool(
            request.POST.get("show_booking_history")
        )

        profile.allow_email_contact = bool(
            request.POST.get("allow_email_contact")
        )

        profile.login_alerts = bool(
            request.POST.get("login_alerts")
        )

        profile.two_step_verification = bool(
            request.POST.get("two_step_verification")
        )

        profile.hide_email = bool(
            request.POST.get("hide_email")
        )

        profile.auto_logout = bool(
            request.POST.get("auto_logout")
        )

        profile.save()

        messages.success(
            request,
            "Privacy settings updated successfully"
        )

        return redirect("settings")

    return render(
        request,
        "resorts/privacy_settings.html",
        {
            "profile": profile
        }
    )

@login_required
def booking_alerts(request):

    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":

        profile.booking_reminder = bool(
            request.POST.get("booking_reminder")
        )

        profile.cancellation_alerts = bool(
            request.POST.get("cancellation_alerts")
        )

        profile.checkin_notifications = bool(
            request.POST.get("checkin_notifications")
        )

        profile.offer_alerts = bool(
            request.POST.get("offer_alerts")
        )

        profile.save()

        messages.success(
            request,
            "Booking alert preferences updated successfully"
        )

        return redirect("settings")

    return render(
        request,
        "resorts/booking_alerts.html",
        {
            "profile": profile
        }
    )

@login_required
def manager_bookings(request):
    managed_resorts = Resort.objects.filter(manager=request.user)

    if not managed_resorts.exists():
        return render(request, 'resorts/manager_no_access.html')

    bookings = Booking.objects.filter(
        resort__manager=request.user
    ).select_related(
        'resort',
        'room_type',
        'user'
    ).order_by('-created_at')

    room_types = RoomType.objects.filter(
        resort__manager=request.user
    ).select_related(
        'resort'
    ).order_by(
        'resort__name',
        'name'
    )

    from .finance_service import for_booking
    for booking in bookings:
        if booking.final_amount > 0 or booking.total_price > booking.discount_amount:
            for_booking(booking)

    total_revenue = bookings.filter(
        status__in=['confirmed', 'completed']
    ).aggregate(
        total=Sum('final_amount')
    )['total'] or 0

    pending_count = bookings.filter(status='pending').count()
    confirmed_count = bookings.filter(status='confirmed').count()
    cancelled_count = bookings.filter(status='cancelled').count()

    return render(request, 'resorts/manager_bookings.html', {
        'bookings': bookings,
        'managed_resorts': managed_resorts,
        'room_types': room_types,
        'total_revenue': total_revenue,
        'pending_count': pending_count,
        'confirmed_count': confirmed_count,
        'cancelled_count': cancelled_count,
    })


@login_required
@require_POST
def manager_update_room(request, pk):
    room = get_object_or_404(
        RoomType,
        pk=pk,
        resort__manager=request.user
    )

    form = RoomUpdateForm(request.POST, instance=room)
    if form.is_valid():
        form.save()
        messages.success(request, 'Room price and availability updated successfully.')
    else:
        messages.error(request, ' '.join(str(error) for errors in form.errors.values() for error in errors))

    return redirect("manager_bookings")



@login_required
def add_room_type(request):
    managed_resorts = Resort.objects.filter(manager=request.user)
    form = RoomCreateForm(request.POST if request.method == 'POST' else None, manager=request.user)
    if request.method == 'POST' and form.is_valid():
        room = form.save(commit=False)
        room.available_rooms = room.total_rooms
        room.is_available = True
        room.save()
        messages.success(request, 'New room type added successfully.')
        return redirect("manager_bookings")
    return render(request, 'resorts/add_room_type.html', {'managed_resorts': managed_resorts, 'form': form},
                  status=400 if request.method == 'POST' else 200)


#API Views

@api_view(['GET'])
def resort_api(request):
    resorts = Resort.objects.filter(is_active=True).select_related('district').prefetch_related('room_types')
    serializer = ResortSerializer(resorts, many=True)

    return Response({
        "count": resorts.count(),
        "resorts": serializer.data
    })

@api_view(['POST'])
def api_login(request):

    username = request.data.get('username')
    password = request.data.get('password')

    user = authenticate(
        username=username,
        password=password
    )

    if user is not None:

        refresh = RefreshToken.for_user(user)

        return Response({
            'success': True,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'username': user.username,
            'email': user.email,
        })

    return Response({
        'success': False,
        'message': 'Invalid username or password'
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_profile(request):

    return Response({
        'username': request.user.username,
        'email': request.user.email,
    })



@api_view(['POST'])
def api_register(request):

    username = request.data.get('username')
    email = request.data.get('email')
    password = request.data.get('password')

    if User.objects.filter(username=username).exists():

        return Response({
            'success': False,
            'message': 'Username already exists'
        })

    if User.objects.filter(email=email).exists():

        return Response({
            'success': False,
            'message': 'Email already exists'
        })

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password
    )

    refresh = RefreshToken.for_user(user)

    return Response({
        'success': True,
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'username': user.username,
        'email': user.email,
    })


@login_required
def notifications(request):
    notifications = Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'resorts/notifications.html', {
        'notifications': notifications
    })

from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required



@login_required
def download_my_data(request):

    profile, created = Profile.objects.get_or_create(user=request.user)

    bookings = Booking.objects.filter(user=request.user)

    data = {
        "downloaded_at": timezone.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": {
            "username": request.user.username,
            "first_name": request.user.first_name,
            "last_name": request.user.last_name,
            "email": request.user.email,
            "date_joined": request.user.date_joined.strftime("%Y-%m-%d %H:%M:%S"),
        },
        "profile": {
            "theme_preference": profile.theme_preference,
            "home_city": profile.home_city,
            "bio": profile.bio,
            "country_code": profile.country_code,
            "phone": profile.phone,
            "phone_verified": profile.phone_verified,
            "profile_visibility": profile.profile_visibility,
            "show_booking_history": profile.show_booking_history,
            "allow_email_contact": profile.allow_email_contact,
            "login_alerts": profile.login_alerts,
            "two_step_verification": profile.two_step_verification,
            "hide_email": profile.hide_email,
            "auto_logout": profile.auto_logout,
        },
        "bookings": []
    }

    for booking in bookings:
        data["bookings"].append({
            "booking_reference": booking.booking_reference,
            "resort": booking.resort.name,
            "room_type": booking.room_type.name if booking.room_type else "",
            "check_in": str(booking.check_in),
            "check_out": str(booking.check_out),
            "adults": booking.adults,
            "children": booking.children,
            "total_price": str(booking.total_price),
            "status": booking.status,
            "created_at": booking.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        })

    response = JsonResponse(data, json_dumps_params={"indent": 4})
    response["Content-Disposition"] = 'attachment; filename="daksora_my_data.json"'

    return response

def _verification_recipient(user, profile, purpose):
    if purpose == 'email':
        return user.email.strip()
    import re
    return profile.country_code + ':' + re.sub(r'\D', '', profile.phone)


@transaction.atomic
def _send_contact_otp(request, purpose):
    import secrets
    from django.contrib.auth.hashers import make_password
    user = User.objects.select_for_update().get(pk=request.user.pk)
    profile, _ = Profile.objects.get_or_create(user=user)
    verify_route = 'verify_' + purpose + '_otp'
    if getattr(profile, purpose + '_verified'):
        messages.info(request, 'Your contact details are already verified.')
        return redirect('settings')
    if (purpose == 'email' and not user.email) or (purpose == 'phone' and not profile.phone):
        messages.error(request, 'Add your contact details before requesting a code.')
        return redirect('edit_profile')
    if purpose == 'phone' and profile.country_code != '+91':
        messages.error(request, 'Phone verification is currently available for Indian (+91) numbers only.')
        return redirect('edit_profile')
    last = OTPVerification.objects.filter(user=user, purpose=purpose).order_by('-created_at', '-pk').first()
    if last and timezone.now() < last.created_at + timedelta(seconds=60):
        messages.error(request, 'Please wait 60 seconds before requesting another code.')
        return redirect(verify_route)
    code = f'{secrets.randbelow(1000000):06d}'
    OTPVerification.objects.filter(user=user, purpose=purpose, is_used=False).update(is_used=True)
    record = OTPVerification.objects.create(user=user, purpose=purpose, otp=make_password(code),
        recipient=_verification_recipient(user, profile, purpose))
    try:
        if purpose == 'email':
            sent = send_mail('Daksora Email Verification OTP',
                f'Your Daksora email verification OTP is {code}. This OTP is valid for 10 minutes.',
                settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
        else:
            sent = send_sms_otp(record.recipient.split(':', 1)[1], code)
        if not sent:
            raise ValueError('Delivery was not accepted.')
    except Exception:
        record.is_used = True
        record.save(update_fields=['is_used'])
        messages.error(request, 'We could not send the code. Please try again later.')
        return redirect('settings')
    messages.success(request, 'A verification code has been sent.')
    return redirect(verify_route)


@transaction.atomic
def _verify_contact_otp(request, purpose):
    from django.contrib.auth.hashers import check_password
    if request.method == 'POST':
        user = User.objects.select_for_update().get(pk=request.user.pk)
        profile, _ = Profile.objects.get_or_create(user=user)
        record = OTPVerification.objects.select_for_update().filter(user=user, purpose=purpose, is_used=False).order_by('-created_at', '-pk').first()
        if not record:
            messages.error(request, 'Request a new verification code to continue.')
        elif record.is_expired() or record.attempts >= 3 or not record.recipient or record.recipient != _verification_recipient(user, profile, purpose):
            record.is_used = True
            record.save(update_fields=['is_used'])
            messages.error(request, 'This code is no longer valid. Please request a new code.')
        elif not check_password(request.POST.get('otp', '').strip(), record.otp):
            record.attempts += 1
            record.is_used = record.attempts >= 3
            record.save(update_fields=['attempts', 'is_used'])
            messages.error(request, 'Too many attempts. Request a new code.' if record.is_used else 'Invalid code. Please try again.')
        else:
            field = purpose + '_verified'
            setattr(profile, field, True)
            profile.save(update_fields=[field])
            record.is_used = True
            record.save(update_fields=['is_used'])
            messages.success(request, 'Contact details verified successfully.')
            return redirect('settings')
        return redirect('verify_' + purpose + '_otp')
    return render(request, 'resorts/verify_' + purpose + '_otp.html')


@login_required
@require_POST
def send_email_otp(request):
    return _send_contact_otp(request, 'email')


@login_required
def verify_email_otp(request):
    return _verify_contact_otp(request, 'email')


@login_required
@require_POST
def send_phone_otp(request):
    return _send_contact_otp(request, 'phone')


@login_required
def verify_phone_otp(request):
    return _verify_contact_otp(request, 'phone')


def send_sms_otp(phone_number, otp):
    import re
    if not settings.FAST2SMS_API_KEY or not re.fullmatch(r'[6-9][0-9]{9}', phone_number):
        return False
    response = requests.get('https://www.fast2sms.com/dev/bulkV2', params={
        'authorization': settings.FAST2SMS_API_KEY, 'route': 'q',
        'message': f'Your Daksora phone verification OTP is {otp}. Valid for 10 minutes.',
        'language': 'english', 'flash': 0, 'numbers': phone_number,
    }, timeout=15)
    if response.status_code != 200:
        return False
    result = response.json()
    return isinstance(result, dict) and result.get('return') is True


def send_cancellation_request_email(booking):
    if not booking.user.email:
        return

    subject = f"Cancellation Request Received - {booking.booking_reference}"

    message = f"""
Hello {booking.user.get_full_name() or booking.user.username},

Your cancellation request has been received.

Booking Reference: {booking.booking_reference}
Resort: {booking.resort.name}
Room: {booking.room_type.name}

Reason:
{booking.cancellation_reason}

Admin will review your request soon.

Thank you,
Daksora
"""

    send_mail(
        subject,
        message,
        None,
        [booking.user.email],
        fail_silently=True
    )


def send_refund_status_email(booking):
    if not booking.user.email:
        return

    if booking.refund_status == "success":
        refund_message = f"Refund of ₹{booking.refund_amount} has been processed."
    elif booking.refund_status == "not_eligible":
        refund_message = "Refund is not available because the 24-hour refund period has passed."
    elif booking.refund_status == "failed":
        refund_message = "Cancellation was approved, but refund processing failed. Admin will review it manually."
    elif booking.refund_status == "rejected":
        refund_message = "Your cancellation request was rejected by admin."
    else:
        refund_message = "Your cancellation request has been reviewed."

    subject = f"Cancellation Update - {booking.booking_reference}"

    message = f"""
Hello {booking.user.get_full_name() or booking.user.username},

Your cancellation request has been updated.

Booking Reference: {booking.booking_reference}
Resort: {booking.resort.name}
Room: {booking.room_type.name}

Booking Status: {booking.get_status_display()}
Cancellation Status: {booking.cancellation_status.title()}
Refund Status: {booking.refund_status.title()}

{refund_message}

Thank you,
Daksora
"""

    send_mail(
        subject,
        message,
        None,
        [booking.user.email],
        fail_silently=True
    )




@staff_member_required
def cancellation_requests(request):

    requests = Booking.objects.filter(
        cancellation_status='requested'
    ).select_related(
        'user',
        'resort',
        'room_type'
    ).order_by('-created_at')

    return render(
        request,
        'resorts/cancellation_requests.html',
        {
            'requests': requests
        }
    )





# Compatibility entry points: one authoritative payment and cancellation implementation.
@login_required
def booking_confirmation(request, pk):
    from . import finance_service, finance_views
    booking=get_object_or_404(Booking,pk=pk,user=request.user)
    return finance_views.payment_page(request,finance_service.for_booking(booking).pk)

@login_required
def download_invoice(request, pk):
    from . import finance_service, finance_views
    booking=get_object_or_404(Booking,pk=pk,user=request.user)
    return finance_views.receipt(request,finance_service.for_booking(booking).pk)

@login_required
def request_cancellation(request, pk):
    from . import finance_service
    booking=get_object_or_404(Booking,pk=pk,user=request.user)
    if request.method=='POST':
        try:
            finance_service.request_cancel(finance_service.for_booking(booking),request.POST.get('reason',''))
            send_cancellation_request_email(booking)
            messages.success(request,'Cancellation requested. Staff will review the booking and online refund.')
            return redirect('my_bookings')
        except finance_service.BookingError as exc:
            messages.error(request,str(exc))
    eligible=bool(booking.paid_at and timezone.now()<=booking.paid_at+timedelta(hours=24))
    return render(request,'resorts/request_cancellation.html',{'booking':booking,'refund_available':eligible})

@staff_member_required
@require_POST
def approve_cancellation(request, pk):
    from . import finance_service
    booking=get_object_or_404(Booking,pk=pk)
    try:
        finance_service.approve_cancel(finance_service.for_booking(booking))
        booking.refresh_from_db()
        send_refund_status_email(booking)
        messages.success(request,'Cancellation reviewed. Check the finance dashboard for the refund status.')
    except finance_service.BookingError as exc:
        messages.error(request,str(exc))
    return redirect('cancellation_requests')

@staff_member_required
@require_POST
def reject_cancellation(request, pk):
    from . import finance_service
    booking=get_object_or_404(Booking,pk=pk)
    try:
        finance_service.reject_cancel(finance_service.for_booking(booking))
        booking.refresh_from_db()
        send_refund_status_email(booking)
        messages.success(request,'Cancellation request rejected.')
    except finance_service.BookingError as exc:
        messages.error(request,str(exc))
    return redirect('cancellation_requests')

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_bookings(request):
    from . import finance_service, finance_views
    data=[]
    for b in Booking.objects.filter(user=request.user).select_related('resort','room_type'):
        row={'id':b.pk,'booking_reference':b.booking_reference,'resort':b.resort.name,'room_type':b.room_type.name,
             'check_in':b.check_in,'check_out':b.check_out,'total_nights':b.total_nights,'total_price':str(b.total_price),
             'status':b.status,'payment_status':b.payment_status}
        if b.final_amount>0 or b.total_price>b.discount_amount:
            a=finance_service.for_booking(b)
            row.update(payment=finance_views.account_data(a,request),amount_paid=str(a.amount_paid),
                       remaining_amount=str(a.due_to_provider),due_to_provider=str(a.due_to_provider),due_label=a.due_label,
                       final_amount=str(a.final_amount),payment_status=a.payment_status)
        data.append(row)
    return Response(data)
