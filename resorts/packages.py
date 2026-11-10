from urllib.parse import urlencode
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from . import package_service as service
from .models import TourGuide, PackageEnquiry
from .travel import selected_state
from .travel_api import filter_state


def package_list(request):
    rows = service.catalog()
    state = selected_state(request)
    if request.GET.get('state') == 'all':
        state = None
    elif state:
        rows = rows.filter(state=state)
    elif request.GET.get('state'):
        rows = rows.none()
    return render(request,'travel/packages.html',{'packages':[service.package_data(p) for p in rows], 'current_state':state})


def form_data(params):
    return {**params.dict(), 'guided_days':params.getlist('guided_days')}


def package_detail(request, slug):
    package = get_object_or_404(service.catalog(),slug=slug)
    data = form_data(request.POST) if request.method == 'POST' else (form_data(request.GET) if 'travellers' in request.GET else service.default_input(package))
    error, quote = '', None
    try:
        quote = service.estimate(package,data)
        if request.method == 'POST':
            if not request.user.is_authenticated:
                return redirect(reverse('login')+'?'+urlencode({'next':request.path}))
            enquiry = service.create_enquiry(request.user,package,data)
            messages.success(request,'Quote request saved. Your guide and travel services are awaiting operator confirmation. No payment has been taken.')
            return redirect('package_request_detail',pk=enquiry.pk)
    except service.PackageError as exc:
        error = str(exc)
    guides = [g for g in package.guides.all() if g.is_active and g.state_id == package.state_id]
    selected_guide = next((g for g in guides if str(g.pk)==str(data.get('guide'))),None)
    view = {'package':package,'itinerary':service.itinerary(package),'quote':quote,'error':error,'inputs':data,
            'guides':guides,'guide_json':[service.guide_data(g) for g in guides],'selected_guide':selected_guide,
            'selected_days':[str(d) for d in data.get('guided_days',[])], 'current_state':package.state,'today':timezone.localdate().isoformat()}
    return render(request,'travel/package_detail.html',view,status=400 if error else 200)


def guide_list(request):
    guides = TourGuide.objects.filter(is_active=True,state__is_active=True).select_related('state').prefetch_related('packages')
    state = selected_state(request)
    if state:
        guides = guides.filter(state=state)
    return render(request,'travel/guides.html',{'guides':guides})


@login_required
def package_requests(request):
    enquiries=PackageEnquiry.objects.filter(user=request.user).select_related('package','payment_account')
    return render(request,'travel/package_requests.html',{'enquiries':enquiries})


@login_required
def package_request_detail(request,pk):
    enquiry=get_object_or_404(PackageEnquiry.objects.select_related('package','payment_account'),user=request.user,pk=pk)
    return render(request,'travel/package_request_detail.html',{'enquiry':enquiry,'quote':enquiry.estimate})


@api_view(['GET'])
def api_packages(request):
    rows=filter_state(request,service.catalog(),'state__slug')
    return Response({'packages':[service.package_data(p) for p in rows]})


@api_view(['GET'])
def api_package_detail(request,slug):
    return Response(service.package_data(get_object_or_404(service.catalog(),slug=slug),detail=True))


@api_view(['POST'])
def api_estimate(request,slug):
    package=get_object_or_404(service.catalog(),slug=slug)
    try:
        return Response(service.estimate(package,request.data))
    except service.PackageError as exc:
        return Response({'message':str(exc)},status=400)


@api_view(['GET'])
def api_guides(request):
    guides=filter_state(request,TourGuide.objects.filter(is_active=True,state__is_active=True),'state__slug')
    return Response({'guides':[service.guide_data(g) for g in guides]})


@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def api_requests(request):
    if request.method=='GET':
        return Response({'requests':[service.enquiry_data(e,request) for e in PackageEnquiry.objects.filter(user=request.user)]})
    package=get_object_or_404(service.catalog(),slug=request.data.get('package'))
    try:
        enquiry=service.create_enquiry(request.user,package,request.data)
    except service.PackageError as exc:
        return Response({'message':str(exc)},status=400)
    return Response(service.enquiry_data(enquiry,request),status=201)
