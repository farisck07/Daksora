from django.contrib import admin
from .models import Coupon

from .models import (
    Resort,
    District,
    Facility,
    RoomType,
    Booking,
    Review,
    Profile,
    WebsitePaymentSettings
)


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):

    list_display = ['name']

    search_fields = ['name']


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):

    list_display = [
        'name',
        'icon'
    ]

    list_filter = ['icon']

    search_fields = ['name']


class RoomTypeInline(admin.TabularInline):

    model = RoomType

    extra = 1


@admin.register(Resort)
class ResortAdmin(admin.ModelAdmin):

    list_display = [
        'name',
        'district',
        'manager',
        'category',
        'rating',
        'is_featured',
        'is_active'
    ]

    list_filter = [
        'district',
        'category',
        'is_featured',
        'is_active'
    ]

    search_fields = [
        'name',
        'description',
        'manager__username'
    ]

    prepopulated_fields = {
        'slug': ('name',)
    }

    filter_horizontal = ['facilities']

    inlines = [RoomTypeInline]

    list_editable = [
        'is_featured',
        'is_active'
    ]

    fieldsets = (

        ('Basic Information', {
            'fields': (
                'name',
                'slug',
                'district',
                'manager',
                'category',
                'description',
                'short_description',
            )
        }),

        ('Contact Details', {
            'fields': (
                'address',
                'phone',
                'email',
                'website',
            )
        }),

        ('Location', {
            'fields': (
                'latitude',
                'longitude',
            )
        }),

        ('Media & Rating', {
            'fields': (
                'image_url',
                'rating',
                'total_reviews',
                'facilities',
            )
        }),

        ('Status', {
            'fields': (
                'is_featured',
                'is_active',
            )
        }),

    )


@admin.register(WebsitePaymentSettings)
class WebsitePaymentSettingsAdmin(admin.ModelAdmin):

    list_display = [
        'company_name',
        'upi_id',
        'bank_name',
        'account_holder',
        'is_active'
    ]

    list_filter = [
        'is_active',
        'bank_name'
    ]

    search_fields = [
        'company_name',
        'upi_id',
        'bank_name',
        'account_holder',
        'account_number',
    ]

    fieldsets = (

        ('Company Details', {
            'fields': (
                'company_name',
                'is_active',
            )
        }),

        ('UPI Details', {
            'fields': (
                'upi_id',
                'upi_qr_code',
            )
        }),

        ('Bank Account Details', {
            'fields': (
                'bank_name',
                'account_holder',
                'account_number',
                'ifsc_code',
            )
        }),
    )


@admin.register(RoomType)
class RoomTypeAdmin(admin.ModelAdmin):

    list_display = [
        'name',
        'resort',
        'price_per_night',
        'max_adults',
        'is_available'
    ]

    list_filter = [
        'is_available',
        'resort'
    ]

    search_fields = [
        'name',
        'resort__name'
    ]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):

    list_display = [
        'booking_reference',
        'user',
        'resort',
        'room_type',
        'check_in',
        'check_out',
        'payment_type',
        'payment_method',
        'payment_status',
        'status',
        'total_price',
        'amount_paid',
        'remaining_amount',
    ]

    list_filter = [
        'status',
        'payment_status',
        'payment_method',
        'payment_type',
        'resort'
    ]

    search_fields = [
        'booking_reference',
        'user__username',
        'resort__name'
    ]

    readonly_fields = [
        'booking_reference',
        'total_nights',
        'total_price',
        'amount_paid',
        'remaining_amount',
        'created_at'
    ]

    fieldsets = (

        ('Booking Information', {
            'fields': (
                'booking_reference',
                'user',
                'resort',
                'room_type',
            )
        }),

        ('Stay Details', {
            'fields': (
                'check_in',
                'check_out',
                'adults',
                'children',
                'total_nights',
            )
        }),

        ('Payment Details', {
            'fields': (
                'payment_type',
                'payment_method',
                'payment_status',
                'total_price',
                'amount_paid',
                'remaining_amount',
            )
        }),

        ('Status', {
            'fields': (
                'status',
                'special_requests',
                'created_at',
            )
        }),

    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):

    list_display = [
        'user',
        'resort',
        'rating',
        'title',
        'created_at'
    ]

    list_filter = [
        'rating',
        'resort'
    ]

    search_fields = [
        'user__username',
        'resort__name',
        'title'
    ]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'home_city', 'selected_state', 'email_verified', 'theme_preference']
    list_filter = ['theme_preference', 'email_verified', 'selected_state']
    search_fields = ['user__username', 'user__email', 'user__first_name', 'phone', 'home_city']
    list_select_related = ['user', 'selected_state']
    fieldsets = [
        ('Personal information', {'fields':['user', 'avatar', 'bio', 'home_city', 'selected_state']}),
        ('Contact & verification', {'fields':['country_code', 'phone', 'phone_verified', 'email_verified']}),
        ('Appearance', {'fields':['theme_preference']}),
        ('Notifications', {'fields':['booking_updates', 'login_alerts', 'offer_notifications']}),
        ('Booking alerts', {'fields':['booking_reminder', 'checkin_notifications', 'cancellation_alerts']}),
        ('Privacy & display', {'fields':['hide_email', 'show_booking_history']}),
    ]

@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = [
        'code',
        'discount_type',
        'discount_value',
        'minimum_amount',
        'valid_from',
        'valid_to',
        'is_active',
    ]

    list_filter = [
        'discount_type',
        'is_active',
        'valid_from',
        'valid_to',
    ]

    search_fields = [
        'code',
    ]

    list_editable = [
        'is_active',
    ]

from .models import State, TouristPlace, PlacePhoto

@admin.register(State)
class StateAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'is_active']
    prepopulated_fields = {'slug': ('name',)}

class PlacePhotoInline(admin.TabularInline):
    model = PlacePhoto
    extra = 1

@admin.register(TouristPlace)
class TouristPlaceAdmin(admin.ModelAdmin):
    list_display = ['name','state','city','ticket_price','ticket_checked_on','is_active']
    list_filter = ['state','category','is_active']
    search_fields = ['name','city']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [PlacePhotoInline]

admin.site.site_header = 'Daksora administration'
admin.site.site_title = 'Daksora'
admin.site.index_title = 'Stays, places and travel content'

from .models import TourGuide, TravelPackage, PackageDay, PackageStop, PackageEnquiry

@admin.register(TourGuide)
class TourGuideAdmin(admin.ModelAdmin):
    list_display = ['name','state','languages','daily_rate','max_group_size','is_demo','is_active']
    list_filter = ['state','is_demo','is_active']
    search_fields = ['name','languages']

class PackageDayInline(admin.TabularInline):
    model = PackageDay
    extra = 0
    show_change_link = True

@admin.register(TravelPackage)
class TravelPackageAdmin(admin.ModelAdmin):
    class Media:
        css = {'all': ('css/package_admin.css',)}
    list_display = ['name','state','provider','duration_days','start_city','end_city','is_active']
    list_filter = ['state','is_active']
    prepopulated_fields = {'slug':('name',)}
    filter_horizontal = ['guides']
    inlines = [PackageDayInline]
    fieldsets = (
        ('Package & route',{'fields':('state','name','slug','provider','summary','start_city','end_city','pickup_details','dropoff_details','duration_days','is_active')}),
        ('Guide setup',{'fields':('guides',),'description':'Assign guides from this package’s state. Travellers choose language and guiding days. Cross-state or inactive guides are rejected by the quote service.'}),
        ('Cost assumptions (INR)',{'fields':('room_rate','vehicle_rate','vehicle_capacity','meals_rate','entry_budget','parking_budget','service_fee','buffer_percent','pricing_notes')}),
    )

class PackageStopInline(admin.TabularInline):
    model = PackageStop
    extra = 1

@admin.register(PackageDay)
class PackageDayAdmin(admin.ModelAdmin):
    class Media:
        css = {'all': ('css/package_admin.css',)}
    list_display = ['package','day','title','overnight']
    list_filter = ['package']
    inlines = [PackageStopInline]

@admin.register(PackageEnquiry)
class PackageEnquiryAdmin(admin.ModelAdmin):
    list_display = ['short_reference','user','package','start_date','travellers','guide','status','checkout_setup']
    list_filter = ['status','package__state']
    search_fields = ['user__username','reference','package__name']
    readonly_fields = ['reference','user','package','guide','start_date','travellers','guided_days','language','notes','estimate','created_at','checkout_setup']
    fields = readonly_fields + ['status','operator_response']

    @admin.display(description='Customer checkout')
    def checkout_setup(self,obj):
        if not obj:return 'Save a customer request first.'
        account=getattr(obj,'payment_account',None)
        if account:
            return format_html('{} · <a href="{}">Open finance</a>',account.get_payment_status_display(),reverse('admin_finance'))
        return format_html('<a href="{}">Review &amp; approve quote</a><br>Assign a provider and approve the final price to enable payment. Changing the request status alone does not enable checkout.',reverse('package_quote',args=[obj.pk]))

    def has_add_permission(self,request):
        return False

for model, fields in [(Resort, ('stay_type','is_demo')), (District, ('state',))]:
    model_admin = admin.site._registry.get(model)
    if model_admin:
        if model_admin.fieldsets:
            model_admin.fieldsets = tuple(model_admin.fieldsets) + (('Daksora travel', {'fields': fields}),)
        elif model_admin.fields:
            model_admin.fields = tuple(model_admin.fields) + fields

# Ledger values are derived from verified gateway events, never editable admin checkboxes.
from .models import PaymentAccount, PaymentOrder, PaymentTransaction, PaymentEvent, PartnerSettlement, PaymentRefund
from django.urls import reverse
from django.utils.html import format_html

class LedgerAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]
    def has_add_permission(self, request):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(PaymentAccount)
class PaymentAccountAdmin(LedgerAdmin):
    list_display=['reference','title','user','payment_type','payment_status','amount_paid','due_to_provider']
    list_filter=['payment_status','payment_type','status','legacy']
    search_fields=['reference','title','user__username']

@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(LedgerAdmin):
    list_display=['account','amount','status','payment_type','method','razorpay_payment_id','paid_at']
    list_filter=['status','payment_type','method']
    search_fields=['account__reference','razorpay_payment_id','razorpay_order_id']
    exclude=['signature']
    def get_readonly_fields(self,request,obj=None):
        return [f for f in super().get_readonly_fields(request,obj) if f!='signature']

@admin.register(PartnerSettlement)
class PartnerSettlementAdmin(LedgerAdmin):
    list_display=['account','amount','status','settled_at','reference']
    list_filter=['status']
    search_fields=['account__reference','reference']

for ledger_model in [PaymentOrder,PaymentEvent,PaymentRefund]:
    admin.site.register(ledger_model,LedgerAdmin)

# Keep legacy bookings visible while preventing manual forgery of financial records.
booking_admin = admin.site._registry[Booking]
booking_admin.readonly_fields = list(dict.fromkeys(list(booking_admin.readonly_fields) + [
    'user','resort','room_type','check_in','check_out','total_price','final_amount','discount_amount','coupon_code',
    'payment_type','amount_paid','remaining_amount','payment_method','payment_status','is_paid','paid_at',
    'razorpay_order_id','razorpay_payment_id','razorpay_signature','refund_amount','refund_status','razorpay_refund_id',
    'refunded_at','cancellation_status','cancelled_at','status']))
booking_admin.has_add_permission = lambda request: False
booking_admin.has_delete_permission = lambda request, obj=None: False
