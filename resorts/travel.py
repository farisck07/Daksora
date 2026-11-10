from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.db.models import Q, Min
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from .models import State, Profile, TouristPlace, Resort
from .forms import CustomUserCreationForm, ResortSearchForm

def selected_state(request):
    if hasattr(request, '_travel_state'):
        return request._travel_state
    slug = request.GET.get('state') or request.session.get('state_slug')
    state = State.objects.filter(slug=slug, is_active=True).first() if slug else None
    if state and request.GET.get('state'):
        request.session['state_slug'] = state.slug
    if not state and request.user.is_authenticated:
        profile, _ = Profile.objects.get_or_create(user=request.user)
        state = profile.selected_state if profile.selected_state_id else None
        if state and not state.is_active:
            state = None
    request._travel_state = state
    return state

def context(request):
    return {'current_state': selected_state(request), 'travel_states': State.objects.filter(is_active=True),
            'stay_types': Resort.STAY_TYPES}

def safe_next(request, value):
    return value if value and url_has_allowed_host_and_scheme(value, allowed_hosts={request.get_host()}, require_https=request.is_secure()) else ''

def choose_state(request):
    if request.method == 'POST':
        state = get_object_or_404(State, slug=request.POST.get('state'), is_active=True)
        request.session['state_slug'] = state.slug
        if request.user.is_authenticated:
            profile, _ = Profile.objects.get_or_create(user=request.user)
            profile.selected_state = state
            profile.save(update_fields=['selected_state'])
        next_url = safe_next(request, request.session.pop('after_state_next', ''))
        return redirect(next_url or 'home')
    return render(request, 'travel/choose_state.html')

def login_view(request):
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        request.session['after_state_next'] = safe_next(request, request.POST.get('next') or request.GET.get('next'))
        return redirect('choose_state')
    return render(request, 'travel/auth.html', {'form': form, 'register': False, 'next': safe_next(request, request.GET.get('next'))})

def register_view(request):
    form = CustomUserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.save())
        return redirect('choose_state')
    return render(request, 'travel/auth.html', {'form': form, 'register': True})

@require_POST
def logout_view(request):
    logout(request)
    return redirect('home')

def stays_for(request):
    qs = Resort.objects.filter(is_active=True).select_related('district__state').prefetch_related('room_types','facilities')
    state = selected_state(request)
    if request.GET.get('state') and not State.objects.filter(slug=request.GET['state'], is_active=True).exists():
        return qs.none()
    if state:
        qs = qs.filter(district__state=state)
    return qs

def places_for(request):
    qs = TouristPlace.objects.filter(is_active=True).select_related('state').prefetch_related('photos')
    state = selected_state(request)
    if request.GET.get('state') and not State.objects.filter(slug=request.GET['state'], is_active=True).exists():
        return qs.none()
    return qs.filter(state=state) if state else qs

def home(request):
    state = selected_state(request)
    if request.user.is_authenticated and not state:
        return redirect('choose_state')
    stays = stays_for(request).annotate(price_from=Min('room_types__price_per_night', filter=Q(room_types__is_available=True)))
    places = places_for(request)
    return render(request, 'travel/home.html', {'stays': stays[:3], 'places': places[:3], 'stay_count': stays.count(), 'place_count': places.count()})

def stay_list(request):
    stays = stays_for(request).annotate(price_from=Min('room_types__price_per_night', filter=Q(room_types__is_available=True)))
    form = ResortSearchForm(request.GET)
    if form.is_valid():
        data = form.cleaned_data
        if data['search']:
            stays = stays.filter(Q(name__icontains=data['search']) | Q(district__name__icontains=data['search']) | Q(short_description__icontains=data['search']))
        for field, lookup in [('min_price','price_from__gte'),('max_price','price_from__lte'),('min_rating','rating__gte')]:
            if data.get(field) is not None:
                stays = stays.filter(**{lookup: data[field]})
        if data.get('category'):
            stays = stays.filter(category=data['category'])
        if data.get('district'):
            stays = stays.filter(district_id=data['district']) if str(data['district']).isdigit() else stays.none()
    else:
        stays = stays.none()
    kind = request.GET.get('type', '')
    if kind:
        stays = stays.filter(stay_type=kind)
    order = request.GET.get('sort','-rating')
    if order in ['name','-rating','price_from','-price_from']:
        stays = stays.order_by(order)
    return render(request, 'travel/stays.html', {'stays': stays, 'form': form, 'selected_type': kind})

def place_list(request):
    places = places_for(request)
    search = request.GET.get('search','').strip()
    if search:
        places = places.filter(Q(name__icontains=search)|Q(city__icontains=search)|Q(category__icontains=search))
    return render(request, 'travel/places.html', {'places': places, 'search': search})

def place_detail(request, slug):
    place = get_object_or_404(TouristPlace.objects.select_related('state').prefetch_related('photos'), slug=slug, is_active=True)
    return render(request, 'travel/place_detail.html', {'place': place, 'current_state': place.state, 'map_points': [place_point(place)] if place.has_coordinates else []})

def place_point(p):
    from django.urls import reverse
    return {'name':p.name,'lat':float(p.latitude),'lng':float(p.longitude),'kind':'Place','url':reverse('place_detail',args=[p.slug])}

def map_view(request):
    from django.urls import reverse
    points = [place_point(p) for p in places_for(request) if p.has_coordinates]
    for stay in stays_for(request):
        if stay.latitude is not None and stay.longitude is not None:
            points.append({'name':stay.name,'lat':float(stay.latitude),'lng':float(stay.longitude),'kind':stay.get_stay_type_display(),'url':reverse('resort_detail',args=[stay.slug])})
    return render(request, 'travel/map.html', {'map_points':points})
