from django import forms
from decimal import Decimal
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import Booking, Review, TourGuide, Resort, RoomType


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'placeholder': 'your@email.com'}))
    first_name = forms.CharField(max_length=50, required=False, widget=forms.TextInput(attrs={'placeholder': 'First name'}))
    last_name = forms.CharField(max_length=50, required=False, widget=forms.TextInput(attrs={'placeholder': 'Last name'}))

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account already uses this email.')
        return email


class RoomUpdateForm(forms.ModelForm):
    price_per_night = forms.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))
    total_rooms = forms.IntegerField(min_value=0, max_value=2147483647)
    is_available = forms.TypedChoiceField(choices=[('true', 'Available'), ('false', 'Unavailable')], coerce=lambda value: value == 'true')

    class Meta:
        model = RoomType
        fields = ['price_per_night', 'total_rooms', 'is_available']


class RoomCreateForm(forms.ModelForm):
    price_per_night = forms.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))
    total_rooms = forms.IntegerField(min_value=1, max_value=2147483647)
    description = forms.CharField(required=False, max_length=5000, widget=forms.Textarea)

    class Meta:
        model = RoomType
        fields = ['resort', 'name', 'description', 'price_per_night', 'total_rooms']

    def __init__(self, *args, manager, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['resort'].queryset = Resort.objects.filter(manager=manager)


class CustomAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['check_in', 'check_out', 'adults', 'children', 'special_requests']
        widgets = {
            'check_in': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'check_out': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'adults': forms.Select(choices=[(i, f'{i} Adult{"s" if i > 1 else ""}') for i in range(1, 5)], attrs={'class': 'form-control'}),
            'children': forms.Select(choices=[(i, f'{i} Child{"ren" if i > 1 else ""}') for i in range(0, 4)], attrs={'class': 'form-control'}),
            'special_requests': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Any special requests?'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        from datetime import date
        if check_in and check_out:
            if check_out <= check_in:
                raise forms.ValidationError('Check-out date must be after check-in date.')
            if check_in < date.today():
                raise forms.ValidationError('Check-in date cannot be in the past.')
        return cleaned_data


class ReviewForm(forms.ModelForm):
    RATING_CHOICES = [(i, '★' * i) for i in range(1, 6)]
    rating = forms.ChoiceField(choices=RATING_CHOICES, widget=forms.RadioSelect(attrs={'class': 'star-input'}))

    class Meta:
        model = Review
        fields = ['rating', 'title', 'comment']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Summarize your experience'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Tell others about your stay...'}),
        }


class ResortSearchForm(forms.Form):
    search = forms.CharField(required=False, widget=forms.TextInput(attrs={'placeholder': 'Resort name, location...'}))
    district = forms.CharField(required=False)
    category = forms.ChoiceField(required=False, choices=[])
    min_price = forms.DecimalField(required=False, min_value=0)
    max_price = forms.DecimalField(required=False, min_value=0)
    min_rating = forms.DecimalField(required=False, min_value=1, max_value=5)

    def __init__(self, *args, **kwargs):
        from .models import Resort
        super().__init__(*args, **kwargs)
        self.fields['category'].choices = [('', 'All Categories')] + list(Resort.CATEGORY_CHOICES)


class BillingForm(forms.Form):
    full_name = forms.CharField(max_length=150)
    email = forms.EmailField(max_length=254)
    phone = forms.RegexField(r'^\+?[0-9 ()-]{7,25}$', max_length=25, help_text='Include your country code.')
    address = forms.CharField(max_length=400, widget=forms.Textarea(attrs={'rows':2}))
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=100)
    pin_code = forms.CharField(max_length=12, label='PIN / postal code')
    country = forms.CharField(max_length=80, initial='India')
    gst_number = forms.RegexField(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$', required=False, max_length=15, label='GST number (optional)')

    def clean_phone(self):
        import re
        value = self.cleaned_data['phone']
        if not 7 <= len(re.sub(r'\D', '', value)) <= 15:
            raise forms.ValidationError('Enter a phone number containing 7 to 15 digits.')
        return value

    def clean_gst_number(self):
        return self.cleaned_data['gst_number'].upper()

    def clean(self):
        import re
        data = super().clean()
        if data.get('country','').lower() in ('india','in') and not re.fullmatch(r'[1-9][0-9]{5}', data.get('pin_code','')):
            self.add_error('pin_code', 'Enter a valid six-digit Indian PIN code.')
        return data


class PackageQuoteForm(forms.Form):
    base_amount = forms.DecimalField(max_digits=12, decimal_places=2, min_value=10, label='Confirmed total before discount (INR)')
    discount_amount = forms.DecimalField(max_digits=12, decimal_places=2, min_value=0, initial=0)
    valid_until = forms.DateTimeField(widget=forms.DateTimeInput(attrs={'type':'datetime-local'}))
    operator_response = forms.CharField(max_length=2000, widget=forms.Textarea(attrs={'rows':4}), help_text='Confirm pickup, guide, inclusions, applicable fees, and balance collection terms.')
    guide = forms.ModelChoiceField(queryset=TourGuide.objects.none(), required=False)

    def __init__(self, *args, enquiry, actor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.enquiry = enquiry
        if actor and actor.is_staff and not enquiry.package.provider_id:
            self.fields['provider'] = forms.ModelChoiceField(
                queryset=User.objects.filter(is_active=True).order_by('username'),
                label='Assign package manager',
                help_text='Choose the actual provider account. This account manages the package and receives its 90% share.')
            self.order_fields(['provider','base_amount','discount_amount','valid_until','guide','operator_response'])
        self.fields['guide'].queryset = enquiry.package.guides.filter(is_active=True, is_demo=False, state=enquiry.package.state)
        self.fields['guide'].required = bool(enquiry.guided_days)

    def clean(self):
        from django.utils import timezone
        data = super().clean()
        if data.get('base_amount',0) - data.get('discount_amount',0) < 10:
            self.add_error('discount_amount', 'The final amount must be at least INR 10.')
        deadline = data.get('valid_until')
        if deadline and (deadline <= timezone.now() or timezone.localtime(deadline).date() > self.enquiry.start_date):
            self.add_error('valid_until','Choose a future deadline no later than the trip start date.')
        guide = data.get('guide')
        if guide and (not self.enquiry.guided_days or self.enquiry.travellers > guide.max_group_size or self.enquiry.language not in guide.language_choices):
            self.add_error('guide','Choose a guide who supports the requested group size, language and guiding days.')
        return data
