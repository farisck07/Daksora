from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid


class State(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(unique=True)
    local_name = models.CharField(max_length=100, blank=True)
    tagline = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    culture = models.TextField(blank=True)
    highlights = models.JSONField(default=list, blank=True)
    primary_color = models.CharField(max_length=7, default='#12554c')
    accent_color = models.CharField(max_length=7, default='#d7a34a')
    motif = models.CharField(max_length=40, default='waves')
    hero_image_url = models.CharField(max_length=800, blank=True)
    image_credit = models.CharField(max_length=300, blank=True)
    image_source = models.URLField(blank=True)
    latitude = models.FloatField(default=10.5)
    longitude = models.FloatField(default=76.3)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name

    def clean(self):
        import re
        from django.core.exceptions import ValidationError
        for field in ['primary_color', 'accent_color']:
            if not re.fullmatch(r'#[0-9a-fA-F]{6}', getattr(self, field)):
                raise ValidationError({field: 'Use a six-digit hex colour, e.g. #12554c.'})


class District(models.Model):
    state = models.ForeignKey(State, on_delete=models.PROTECT, related_name='destinations', null=True, blank=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    image_url = models.URLField(blank=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class Facility(models.Model):
    FACILITY_ICONS = [
        ('wifi', 'WiFi'),
        ('pool', 'Swimming Pool'),
        ('spa', 'Spa'),
        ('restaurant', 'Restaurant'),
        ('gym', 'Fitness Center'),
        ('parking', 'Parking'),
        ('ac', 'Air Conditioning'),
        ('bar', 'Bar/Lounge'),
        ('beach', 'Beach Access'),
        ('ayurveda', 'Ayurveda Center'),
        ('yoga', 'Yoga Center'),
        ('kids', 'Kids Club'),
        ('laundry', 'Laundry'),
        ('boating', 'Boating'),
        ('trekking', 'Trekking'),
        ('elephant', 'Elephant Safari'),
        ('houseboat', 'Houseboat'),
        ('fishing', 'Fishing'),
    ]

    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, choices=FACILITY_ICONS, default='wifi')
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = 'Facilities'
        ordering = ['name']


class Resort(models.Model):
    STAY_TYPES = [('resort', 'Resort'), ('hotel', 'Hotel'), ('homestay', 'Homestay'), ('apartment', 'Apartment / Flat')]
    stay_type = models.CharField(max_length=20, choices=STAY_TYPES, default='resort')
    is_demo = models.BooleanField(default=False, help_text='Sample listing, not a live bookable partner.')
    CATEGORY_CHOICES = [
        ('luxury', 'Luxury'),
        ('premium', 'Premium'),
        ('budget', 'Budget'),
        ('eco', 'Eco Resort'),
        ('heritage', 'Heritage'),
        ('wellness', 'Wellness'),
        ('adventure', 'Adventure'),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)

    district = models.ForeignKey(
        District,
        on_delete=models.CASCADE,
        related_name='resorts'
    )

    manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_resorts'
    )

    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='premium')
    description = models.TextField()
    short_description = models.CharField(max_length=300)
    address = models.TextField()

    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)

    phone = models.CharField(max_length=20)
    email = models.EmailField()
    website = models.URLField(blank=True)
    image_url = models.URLField(blank=True)

    rating = models.DecimalField(max_digits=3, decimal_places=1, default=4.0)
    total_reviews = models.IntegerField(default=0)

    facilities = models.ManyToManyField(Facility, blank=True)

    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-is_featured', '-rating', 'name']


class WebsitePaymentSettings(models.Model):
    company_name = models.CharField(max_length=200, default='Daksora')

    upi_id = models.CharField(max_length=100)
    upi_qr_code = models.ImageField(upload_to='payment_qr/', blank=True, null=True)

    bank_name = models.CharField(max_length=150)
    account_holder = models.CharField(max_length=150)
    account_number = models.CharField(max_length=100)
    ifsc_code = models.CharField(max_length=50)

    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if self.is_active:
            WebsitePaymentSettings.objects.exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.company_name

    class Meta:
        verbose_name = 'Website Payment Setting'
        verbose_name_plural = 'Website Payment Settings'


class RoomType(models.Model):
    resort = models.ForeignKey(
        Resort,
        on_delete=models.CASCADE,
        related_name='room_types'
    )

    name = models.CharField(max_length=100)
    description = models.TextField()
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)

    max_adults = models.IntegerField(default=2)
    max_children = models.IntegerField(default=1)

    total_rooms = models.IntegerField(default=10)
    available_rooms = models.IntegerField(default=10)

    image = models.ImageField(upload_to='room_images/', blank=True, null=True)
    video = models.FileField(upload_to='room_videos/', blank=True, null=True)
    image_url = models.URLField(blank=True)

    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.resort.name} - {self.name}"

    class Meta:
        ordering = ['price_per_night']


class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    PAYMENT_TYPE_CHOICES = [
        ('full', 'Full Payment'),
        ('advance', '10% Advance Payment'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('razorpay', 'Razorpay'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid (legacy)'),
        ('advance_paid', 'Advance Paid'),
        ('paid_in_full', 'Paid in Full'),
        ('review', 'Payment under review'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]

    CANCELLATION_STATUS_CHOICES = [
        ('none', 'None'),
        ('requested', 'Requested'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('refunded', 'Refunded'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    resort = models.ForeignKey(Resort, on_delete=models.CASCADE, related_name='bookings')
    room_type = models.ForeignKey(RoomType, on_delete=models.CASCADE, related_name='bookings')

    check_in = models.DateField()
    check_out = models.DateField()

    adults = models.IntegerField(default=2)
    children = models.IntegerField(default=0)

    total_nights = models.IntegerField(default=1)

    total_price = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    coupon_code = models.CharField(
        max_length=50,
        blank=True
    )

    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    final_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    payment_type = models.CharField(
        max_length=20,
        choices=PAYMENT_TYPE_CHOICES,
        default='full'
    )

    amount_paid = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    remaining_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    payment_method = models.CharField(
        max_length=30,
        choices=PAYMENT_METHOD_CHOICES,
        default='razorpay'
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default='pending'
    )

    is_paid = models.BooleanField(default=False)

    razorpay_order_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    razorpay_payment_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    razorpay_signature = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    paid_at = models.DateTimeField(
        blank=True,
        null=True
    )

    cancellation_status = models.CharField(
        max_length=20,
        choices=CANCELLATION_STATUS_CHOICES,
        default='none'
    )

    cancellation_reason = models.TextField(blank=True)

    refund_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    refund_status = models.CharField(
        max_length=20,
        default='none'
    )

    razorpay_refund_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    cancelled_at = models.DateTimeField(
        blank=True,
        null=True
    )

    refunded_at = models.DateTimeField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    special_requests = models.TextField(blank=True)

    booking_reference = models.CharField(
        max_length=20,
        unique=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Booking {self.booking_reference} - {self.resort.name}"

    def save(self, *args, **kwargs):
        if not self.booking_reference:
            import uuid
            self.booking_reference = 'DK' + uuid.uuid4().hex[:16].upper()

        if self.check_in and self.check_out:
            self.total_nights = (self.check_out - self.check_in).days

        if not self.final_amount:
            self.final_amount = self.total_price - self.discount_amount

        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-created_at']
        
class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    resort = models.ForeignKey(Resort, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    title = models.CharField(max_length=200)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review by {self.user.username} for {self.resort.name}"

    class Meta:
        ordering = ['-created_at']
        unique_together = ['user', 'resort']


class Profile(models.Model):
    THEME_CHOICES = [('system', 'System'), ('light', 'Light'), ('dark', 'Dark')]
    theme_preference = models.CharField(max_length=10, choices=THEME_CHOICES, default='system')
    bio = models.CharField(max_length=240, blank=True)
    home_city = models.CharField(max_length=80, blank=True)
    avatar = models.ImageField(upload_to='profiles/%Y/%m/', blank=True)
    selected_state = models.ForeignKey(State, on_delete=models.SET_NULL, null=True, blank=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    country_code = models.CharField(max_length=10, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    phone_verified = models.BooleanField(default=False)

    # Booking alert settings
    booking_reminder = models.BooleanField(default=True)
    cancellation_alerts = models.BooleanField(default=True)
    checkin_notifications = models.BooleanField(default=True)
    offer_alerts = models.BooleanField(default=False)

    # Notification settings
    booking_updates = models.BooleanField(default=True)
    offer_notifications = models.BooleanField(default=False)
    email_alerts = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=False)

    # Privacy settings
    profile_visibility = models.BooleanField(default=True)
    show_booking_history = models.BooleanField(default=True)
    allow_email_contact = models.BooleanField(default=True)
    login_alerts = models.BooleanField(default=True)
    two_step_verification = models.BooleanField(default=False)
    hide_email = models.BooleanField(default=False)
    auto_logout = models.BooleanField(default=False)

    #email verification
    email_verified = models.BooleanField(default=False)

    def __str__(self):
        return self.user.username
    
class OTPVerification(models.Model):
    PURPOSE_CHOICES = (
        ('email', 'Email Verification'),
        ('phone', 'Phone Verification'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    otp = models.CharField(max_length=128)
    recipient = models.CharField(max_length=254, blank=True, default='')
    purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES)
    is_used = models.BooleanField(default=False)
    attempts = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_expired(self):
        from django.utils import timezone
        from datetime import timedelta
        return timezone.now() > self.created_at + timedelta(minutes=10)

    def __str__(self):
        return f"{self.user.username} - {self.purpose}"
    
class Notification(models.Model):

    NOTIFICATION_TYPES = [
        ('booking', 'Booking'),
        ('payment', 'Payment'),
        ('system', 'System'),
        ('offer', 'Travel offer'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )

    title = models.CharField(max_length=255)

    message = models.TextField()

    notification_type = models.CharField(
        max_length=20,
        choices=NOTIFICATION_TYPES,
        default='system'
    )

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.user.username} - {self.title}"

    class Meta:
        ordering = ['-created_at']

class Coupon(models.Model):
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]

    code = models.CharField(max_length=50, unique=True)
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.code

class TouristPlace(models.Model):
    state = models.ForeignKey(State, on_delete=models.PROTECT, related_name='places')
    name = models.CharField(max_length=160)
    slug = models.SlugField(unique=True)
    city = models.CharField(max_length=100)
    category = models.CharField(max_length=80, default='Nature')
    summary = models.CharField(max_length=300)
    description = models.TextField()
    address = models.TextField(blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    image = models.ImageField(upload_to='places/', blank=True)
    image_url = models.CharField(max_length=800, blank=True)
    image_credit = models.CharField(max_length=300, blank=True)
    image_source = models.URLField(blank=True)
    ticket_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    ticket_label = models.CharField(max_length=180, default='Check current entry fees')
    ticket_notes = models.TextField(blank=True)
    ticket_source = models.URLField(blank=True)
    ticket_checked_on = models.DateField(null=True, blank=True)
    opening_hours = models.CharField(max_length=300, blank=True)
    visit_duration = models.CharField(max_length=100, blank=True)
    official_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)

    @property
    def photo_url(self):
        return self.image.url if self.image else self.image_url

    @property
    def has_coordinates(self):
        return self.latitude is not None and self.longitude is not None

    class Meta:
        ordering = ['name']

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.ticket_price is not None and self.ticket_price < 0:
            raise ValidationError({'ticket_price': 'Price cannot be negative.'})
        if self.ticket_price is not None and (not self.ticket_source or not self.ticket_checked_on):
            raise ValidationError('A published ticket price needs a source and a checked date.')
        for field, limit in [('latitude', 90), ('longitude', 180)]:
            value = getattr(self, field)
            if value is not None and not -limit <= value <= limit:
                raise ValidationError({field: 'Coordinate is outside its valid range.'})

    def __str__(self):
        return self.name


class PlacePhoto(models.Model):
    place = models.ForeignKey(TouristPlace, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField(upload_to='places/gallery/', blank=True)
    image_url = models.URLField(blank=True)
    caption = models.CharField(max_length=240, blank=True)
    credit = models.CharField(max_length=300, blank=True)
    source_url = models.URLField(blank=True)

    @property
    def photo_url(self):
        return self.image.url if self.image else self.image_url


class TourGuide(models.Model):
    state = models.ForeignKey(State, on_delete=models.PROTECT, related_name='guides')
    name = models.CharField(max_length=160)
    description = models.TextField()
    languages = models.CharField(max_length=240, help_text='Comma-separated languages, e.g. English, Malayalam')
    daily_rate = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    max_group_size = models.PositiveSmallIntegerField(default=12, validators=[MinValueValidator(1), MaxValueValidator(12)])
    phone = models.CharField(max_length=30, blank=True, help_text='Internal contact; never exposed in the public catalog.')
    is_demo = models.BooleanField(default=True, help_text='An unassigned sample service, not a verified person or available guide.')
    is_active = models.BooleanField(default=True)

    @property
    def language_choices(self):
        return [s.strip() for s in self.languages.split(',') if s.strip()]

    def __str__(self):
        return self.name


class TravelPackage(models.Model):
    provider = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True, related_name='provided_packages', help_text='Account responsible for fulfilling approved package bookings.')
    state = models.ForeignKey(State, on_delete=models.PROTECT, related_name='packages')
    name = models.CharField(max_length=180)
    slug = models.SlugField(unique=True)
    summary = models.TextField()
    start_city = models.CharField(max_length=100)
    end_city = models.CharField(max_length=100)
    pickup_details = models.CharField(max_length=300)
    dropoff_details = models.CharField(max_length=300)
    duration_days = models.PositiveSmallIntegerField(validators=[MinValueValidator(2), MaxValueValidator(30)])
    guides = models.ManyToManyField(TourGuide, blank=True, related_name='packages')
    room_rate = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text='INR per twin-sharing room per night.')
    vehicle_rate = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text='INR per vehicle per day, including driver and fuel.')
    vehicle_capacity = models.PositiveSmallIntegerField(default=4, validators=[MinValueValidator(1), MaxValueValidator(12)])
    meals_rate = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text='INR per traveller per day; all meals budget.')
    entry_budget = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text='Whole-route entry/activity allowance per traveller, not verified ticket prices.')
    parking_budget = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text='Whole-route tolls, parking and permit allowance per vehicle.')
    service_fee = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text='Planning/service fee per traveller.')
    buffer_percent = models.DecimalField(max_digits=5, decimal_places=2, default=10, validators=[MinValueValidator(0), MaxValueValidator(100)], help_text='Planning allowance for taxes and contingencies; this is not a statutory tax rate.')
    pricing_notes = models.TextField(default='Illustrative planning rates, not a live operator offer. Final rates, taxes, availability and entry charges must be confirmed for your dates.')
    is_active = models.BooleanField(default=True)

    @property
    def nights(self):
        return self.duration_days - 1

    @property
    def stop_count(self):
        return sum(len(day.stops.all()) for day in self.days.all())

    def __str__(self):
        return self.name


class PackageDay(models.Model):
    package = models.ForeignKey(TravelPackage, on_delete=models.CASCADE, related_name='days')
    day = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    title = models.CharField(max_length=180)
    route = models.CharField(max_length=300)
    overnight = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['day']
        constraints = [models.UniqueConstraint(fields=['package', 'day'], name='unique_package_day')]

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.package_id and self.day > self.package.duration_days:
            raise ValidationError({'day': 'Day must be within the package duration.'})

    def __str__(self):
        return f'{self.package.name} · Day {self.day}'


class PackageStop(models.Model):
    day = models.ForeignKey(PackageDay, on_delete=models.CASCADE, related_name='stops')
    position = models.PositiveSmallIntegerField(default=1)
    name = models.CharField(max_length=180)
    location = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    source_url = models.URLField(blank=True)

    class Meta:
        ordering = ['position', 'id']

    @property
    def directions_url(self):
        from urllib.parse import urlencode
        return 'https://www.google.com/maps/search/?' + urlencode({'api': 1, 'query': f'{self.name}, {self.location}'})

    def __str__(self):
        return self.name


class PackageEnquiry(models.Model):
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='package_enquiries')
    package = models.ForeignKey(TravelPackage, on_delete=models.PROTECT, related_name='enquiries')
    guide = models.ForeignKey(TourGuide, on_delete=models.SET_NULL, null=True, blank=True)
    start_date = models.DateField()
    travellers = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    guided_days = models.JSONField(default=list)
    language = models.CharField(max_length=80, blank=True)
    notes = models.TextField(blank=True, max_length=2000)
    estimate = models.JSONField(help_text='Immutable server-calculated estimate and itinerary snapshot.')
    status = models.CharField(max_length=20, default='requested', choices=[('requested','Quote requested'),('reviewing','Being reviewed'),('quoted','Operator quote ready'),('closed','Closed')])
    operator_response = models.TextField(blank=True, help_text='Visible to the traveller. Confirm guide, pickup and final inclusions here.')
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def short_reference(self):
        return f'DKP-{str(self.reference)[:8].upper()}'

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.short_reference


class PaymentAccount(models.Model):
    """Immutable commercial snapshot shared by a stay or an approved package quote."""
    booking = models.OneToOneField(Booking, on_delete=models.PROTECT, null=True, blank=True, related_name='payment_account')
    package_enquiry = models.OneToOneField(PackageEnquiry, on_delete=models.PROTECT, null=True, blank=True, related_name='payment_account')
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='payment_accounts')
    provider = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True, related_name='provider_payment_accounts')
    provider_name = models.CharField(max_length=200)
    reference = models.CharField(max_length=40, unique=True)
    title = models.CharField(max_length=200)
    details = models.JSONField(default=dict)
    base_amount = models.DecimalField(max_digits=12, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    final_amount = models.DecimalField(max_digits=12, decimal_places=2)
    platform_amount = models.DecimalField(max_digits=12, decimal_places=2)
    provider_amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_type = models.CharField(max_length=12, choices=Booking.PAYMENT_TYPE_CHOICES, default='advance')
    status = models.CharField(max_length=20, choices=Booking.STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, choices=Booking.PAYMENT_STATUS_CHOICES, default='pending')
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_to_provider = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    billing = models.JSONField(default=dict, blank=True)
    expires_at = models.DateTimeField()
    paid_at = models.DateTimeField(null=True, blank=True)
    cancellation_status = models.CharField(max_length=20, choices=Booking.CANCELLATION_STATUS_CHOICES, default='none')
    cancellation_reason = models.TextField(blank=True)
    refund_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    legacy = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(condition=(models.Q(booking__isnull=False, package_enquiry__isnull=True) | models.Q(booking__isnull=True, package_enquiry__isnull=False)), name='payment_exactly_one_booking'),
            models.CheckConstraint(condition=models.Q(final_amount__gt=0, platform_amount__gte=0, provider_amount__gte=0, amount_paid__gte=0, due_to_provider__gte=0), name='payment_nonnegative_amounts'),
            models.CheckConstraint(condition=models.Q(final_amount=models.functions.Round(models.F('platform_amount') + models.F('provider_amount'), precision=2)), name='payment_shares_equal_total'),
        ]

    @property
    def due_label(self):
        return 'Due at Resort' if self.booking_id else 'Due to Provider'

    @property
    def online_amount(self):
        return self.platform_amount if self.payment_type == 'advance' else self.final_amount

    @property
    def verified(self):
        return self.payment_status in ('advance_paid', 'paid_in_full') and self.status in ('confirmed', 'completed')

    def __str__(self):
        return self.reference


class PaymentOrder(models.Model):
    # Keep the chosen plan locked once its order exists; retry the same order.
    account = models.OneToOneField(PaymentAccount, on_delete=models.PROTECT, related_name='payment_order')
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_type = models.CharField(max_length=12, choices=Booking.PAYMENT_TYPE_CHOICES)
    billing = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)


class PaymentTransaction(models.Model):
    account = models.ForeignKey(PaymentAccount, on_delete=models.PROTECT, related_name='transactions')
    order = models.ForeignKey(PaymentOrder, on_delete=models.PROTECT, null=True, blank=True, related_name='transactions')
    razorpay_order_id = models.CharField(max_length=100, blank=True)
    razorpay_payment_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    signature = models.CharField(max_length=255, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_type = models.CharField(max_length=12, choices=Booking.PAYMENT_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=[('captured','Captured'),('failed','Failed'),('refunded','Refunded'),('review','Manual review')])
    method = models.CharField(max_length=30, default='razorpay')
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class PaymentEvent(models.Model):
    """Append-only audit events. No card data or unfiltered gateway payloads."""
    account = models.ForeignKey(PaymentAccount, on_delete=models.PROTECT, related_name='events')
    kind = models.CharField(max_length=40)
    reference = models.CharField(max_length=120, blank=True)
    message = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class PartnerSettlement(models.Model):
    account = models.OneToOneField(PaymentAccount, on_delete=models.PROTECT, related_name='settlement')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, default='pending', choices=[('pending','Pending'),('settled','Settled'),('held','On hold'),('cancelled','Cancelled')])
    settled_at = models.DateTimeField(null=True, blank=True)
    reference = models.CharField(max_length=120, blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True)
    note = models.CharField(max_length=300, blank=True)


class PaymentRefund(models.Model):
    account = models.OneToOneField(PaymentAccount, on_delete=models.PROTECT, related_name='refund')
    transaction = models.ForeignKey(PaymentTransaction, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    receipt = models.CharField(max_length=40, unique=True)
    razorpay_refund_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    status = models.CharField(max_length=20, default='processing', choices=[('processing','Processing'),('processed','Processed'),('failed','Failed'),('review','Manual review')])
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
