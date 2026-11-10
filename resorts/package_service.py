"""One server-side pricing and validation path for web and mobile packages."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from math import ceil
from django.utils import timezone
from .models import TravelPackage, PackageEnquiry


class PackageError(ValueError):
    pass


def catalog():
    return TravelPackage.objects.filter(is_active=True, state__is_active=True).select_related('state').prefetch_related('guides', 'days__stops')


def money(value):
    return str(Decimal(value).quantize(Decimal('.01'), rounding=ROUND_HALF_UP))


def integer(value, low, high, label):
    if isinstance(value, bool) or not str(value).isdigit():
        raise PackageError(f'{label} must be a whole number between {low} and {high}.')
    number = int(value)
    if not low <= number <= high:
        raise PackageError(f'{label} must be between {low} and {high}.')
    return number


def guide_data(guide):
    return {'id': guide.id, 'name': guide.name, 'state': guide.state_id, 'description': guide.description,
            'languages': guide.language_choices, 'daily_rate': money(guide.daily_rate),
            'max_group_size': guide.max_group_size, 'is_demo': guide.is_demo}


def itinerary(package):
    return [{'day': day.day, 'title': day.title, 'route': day.route, 'overnight': day.overnight,
             'description': day.description, 'stops': [{'name': stop.name, 'location': stop.location,
             'description': stop.description, 'source_url': stop.source_url, 'directions_url': stop.directions_url}
             for stop in day.stops.all()]} for day in package.days.all()]


def estimate(package, data):
    travellers = integer(data.get('travellers', 2), 1, 12, 'Travellers')
    guide_id = data.get('guide', '')
    guide = None
    guided_days = []
    language = ''
    if guide_id not in (None, '', '0', 0):
        guide_id = integer(guide_id, 1, 2147483647, 'Guide')
        guide = next((g for g in package.guides.all() if g.pk == guide_id and g.is_active and g.state_id == package.state_id), None)
        if not guide:
            raise PackageError('Choose an active guide assigned to this package.')
        if travellers > guide.max_group_size:
            raise PackageError(f'This guide supports at most {guide.max_group_size} travellers.')
        raw = data.get('guided_days', [])
        if isinstance(raw, str):
            raw = [s.strip() for s in raw.split(',') if s.strip()]
        if not isinstance(raw, list) or len(raw) > package.duration_days:
            raise PackageError('Choose valid guiding days from this itinerary.')
        guided_days = sorted(set(integer(v, 1, package.duration_days, 'Guiding day') for v in raw))
        if not guided_days:
            raise PackageError('Select at least one day for your guide, or choose self-guided.')
        language = str(data.get('language', '')).strip()
        if language not in guide.language_choices:
            raise PackageError('Choose one of the languages offered by this guide.')
    rooms = ceil(travellers / 2)
    vehicles = ceil(travellers / package.vehicle_capacity)
    rows = []
    def add(key, label, units, rate, basis):
        amount = (Decimal(units) * rate).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        rows.append({'key': key, 'label': label, 'units': units, 'rate': money(rate), 'basis': basis, 'amount': money(amount)})
        return amount
    total = add('transport', 'Transport, driver & fuel', vehicles * package.duration_days, package.vehicle_rate, f'{vehicles} vehicle(s) × {package.duration_days} days')
    total += add('stay', 'Accommodation', rooms * package.nights, package.room_rate, f'{rooms} twin-sharing room(s) × {package.nights} nights')
    total += add('meals', 'Meals allowance', travellers * package.duration_days, package.meals_rate, f'{travellers} travellers × {package.duration_days} days')
    total += add('entry', 'Entry & included activities allowance', travellers, package.entry_budget, f'{travellers} travellers · whole route')
    total += add('parking', 'Tolls, parking & permits allowance', vehicles, package.parking_budget, f'{vehicles} vehicle(s) · whole route')
    total += add('guide', 'Guide service', len(guided_days), guide.daily_rate if guide else Decimal(0), f'{len(guided_days)} selected day(s) · per group')
    total += add('service', 'Trip planning & service', travellers, package.service_fee, f'{travellers} travellers')
    subtotal = total
    allowance = (subtotal * package.buffer_percent / 100).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    rows.append({'key':'buffer','label':'Tax & contingency planning allowance','units':1,'rate':money(allowance),
                 'basis': f'{package.buffer_percent:g}% of subtotal · not a statutory tax rate','amount':money(allowance)})
    total += allowance
    return {'currency':'INR','is_estimate':True,'travellers':travellers,'rooms':rooms,'vehicles':vehicles,
            'duration_days':package.duration_days,'nights':package.nights,'guide':guide_data(guide) if guide else None,
            'guided_days':guided_days,'language':language,'rows':rows,'subtotal':money(subtotal),
            'total':money(total),'per_person':money(total / travellers), 'pricing_notes':package.pricing_notes,
            'pickup':package.pickup_details,'dropoff':package.dropoff_details,
            'exclusions':'Travel to the pickup city and from the drop-off city, flights/trains, shopping, alcohol, optional activities and personal expenses.'}


def default_input(package):
    guide = next((g for g in package.guides.all() if g.is_active and g.state_id == package.state_id and g.language_choices and g.max_group_size >= 2), None)
    return {'travellers':2,'guide':guide.pk if guide else '', 'guided_days':list(range(1,package.duration_days+1)) if guide else [],
            'language':guide.language_choices[0] if guide else ''}


def package_data(package, detail=False):
    default = default_input(package)
    quote = estimate(package, default)
    result = {'id':package.pk,'slug':package.slug,'name':package.name,'summary':package.summary,
              'state':{'name':package.state.name,'slug':package.state.slug,'primary_color':package.state.primary_color},
              'photo_url':package.state.hero_image_url,'image_credit':package.state.image_credit,'image_source':package.state.image_source,
              'start_city':package.start_city,'end_city':package.end_city,'duration_days':package.duration_days,'nights':package.nights,
              'stop_count':package.stop_count,'default_quote':quote,'default_input':default}
    if detail:
        result.update(itinerary=itinerary(package), guides=[guide_data(g) for g in package.guides.all() if g.is_active and g.state_id == package.state_id],
                      pickup_details=package.pickup_details,dropoff_details=package.dropoff_details,pricing_notes=package.pricing_notes)
    return result


def create_enquiry(user, package, data):
    quote = estimate(package, data)
    try:
        start = date.fromisoformat(str(data.get('start_date', '')))
    except ValueError:
        raise PackageError('Choose a valid start date.')
    today = timezone.localdate()
    if not today <= start <= today + timedelta(days=730):
        raise PackageError('Start date must be today or within the next two years.')
    notes = str(data.get('notes', '')).strip()
    if len(notes) > 2000:
        raise PackageError('Keep your request under 2,000 characters.')
    quote.update(package_name=package.name, state=package.state.name, itinerary=itinerary(package),
                 start_date=start.isoformat(),end_date=(start+timedelta(days=package.duration_days-1)).isoformat())
    return PackageEnquiry.objects.create(user=user, package=package, guide_id=quote['guide']['id'] if quote['guide'] else None,
        start_date=start,travellers=quote['travellers'],guided_days=quote['guided_days'],language=quote['language'],notes=notes,estimate=quote)


def enquiry_data(enquiry, request=None):
    from .finance_views import account_data
    account = getattr(enquiry, 'payment_account', None)
    return {'payment':account_data(account,request) if account else None,'id':enquiry.pk,'reference':enquiry.short_reference,'status':enquiry.get_status_display(),
            'estimate':enquiry.estimate,'notes':enquiry.notes,'operator_response':enquiry.operator_response,
            'created_at':enquiry.created_at.isoformat()}
