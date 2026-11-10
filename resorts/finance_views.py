"""Customer, provider and staff surfaces over the same payment ledger."""
import csv
import hashlib
import hmac
import json
from datetime import timedelta
from urllib.parse import urlencode
from xml.sax.saxutils import escape
from django.conf import settings
from django.core import signing
from django.core.paginator import Paginator
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q, Sum
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Booking, PackageEnquiry, PaymentAccount, PaymentOrder, PartnerSettlement, PaymentRefund
from .forms import BillingForm, PackageQuoteForm
from . import finance_service as service


def token_for(account):
    return signing.dumps({'account':account.pk,'user':account.user_id},salt='daksora-payment-account')


def link(account,stage='summary',token=''):
    url=reverse('payment_'+stage,args=[account.pk])
    return url+('?' + urlencode({'token':token}) if token else '')


def authorize(request,pk,allow_provider=False):
    token=request.POST.get('checkout_token') or request.GET.get('token','')
    if token:
        try:
            data=signing.loads(token,salt='daksora-payment-account',max_age=1800)
            if data['account']!=pk:
                raise signing.BadSignature()
            return get_object_or_404(PaymentAccount,pk=pk,user_id=data['user']),token
        except (signing.BadSignature,KeyError):
            return None,''
    if not request.user.is_authenticated:
        return None,''
    scope=Q(user=request.user)
    if allow_provider:
        scope |= Q(provider=request.user) | Q(booking__resort__manager=request.user)
        if request.user.is_staff:
            scope=Q()
    return get_object_or_404(PaymentAccount.objects.filter(scope),pk=pk),''


def private(response):
    response['Cache-Control']='no-store'
    # Keep signed checkout URLs private from other origins, while allowing
    # same-site forms to pass Origin/Referer checks (including local HTTP).
    response['Referrer-Policy']='same-origin'
    return response


def payment_page(request,pk,stage='summary'):
    account,token=authorize(request,pk)
    if not account:
        return HttpResponseBadRequest('Payment link expired. Sign in or refresh the link in the app.')
    if account.verified or account.payment_status in ('refunded','review') or account.status=='cancelled':
        stage='confirmation'
    initial=account.billing or {'full_name':account.user.get_full_name() or account.user.username,
                              'email':account.user.email,'country':'India'}
    form=BillingForm(request.POST if request.method=='POST' and stage=='billing' else None,initial=initial)
    error=''
    if request.method=='POST':
        try:
            if stage=='billing' and form.is_valid():
                account=service.save_billing(account,form.cleaned_data)
                return redirect(link(account,'page',token))
            elif stage=='pay' and request.POST.get('action')=='start':
                service.start_order(account,request.POST.get('payment_type'))
                return redirect(link(account,'page',token))
        except service.BookingError as exc:
            error=str(exc)
        except Exception:
            error='The payment provider could not be reached. Use Check payment status if you were debited; contact support before retrying an uncertain payment.'
    account.refresh_from_db()
    order=PaymentOrder.objects.filter(account=account).first()
    options={}
    if order:
        options={'key':settings.RAZORPAY_KEY_ID,'order_id':order.razorpay_order_id,'amount':int(order.amount*100),
            'currency':'INR','name':'Daksora','description':account.reference,'theme':{'color':'#185b47'},
            'prefill':{'name':order.billing.get('full_name',''),'email':order.billing.get('email',''),'contact':order.billing.get('phone','')}}
    context={'account':account,'stage':stage,'billing_form':form,'checkout_token':token,'order':order,
        'options':options,'payments_enabled':settings.PAYMENTS_ENABLED,'error':error,
        'expired':timezone.now()>account.expires_at,
        'summary_url':link(account,'summary',token),'billing_url':link(account,'billing',token),
        'pay_url':link(account,'page',token),'receipt_url':link(account,'receipt',token),
        'transactions':account.transactions.all(),'refund':PaymentRefund.objects.filter(account=account).first()}
    return private(render(request,'payments/checkout.html',context))


@require_POST
def verify(request,pk):
    account,token=authorize(request,pk)
    if not account:
        return HttpResponseBadRequest('Payment link expired. Sign in to check your payment status.')
    try:
        service.verify_signature(account,request.POST)
    except service.BookingError as exc:
        messages.error(request,str(exc))
    except Exception:
        messages.error(request,'Verification is temporarily unavailable. Use Check payment status. Do not pay again if debited.')
    return redirect(link(account,'page',token))


@require_POST
def check_payment(request,pk):
    account,token=authorize(request,pk)
    if not account:
        return HttpResponseBadRequest('Payment link expired.')
    try:
        service.reconcile(account)
        messages.info(request,'Payment status refreshed from Razorpay.')
    except service.BookingError as exc:
        messages.error(request,str(exc))
    except Exception:
        messages.error(request,'Could not check the provider. Try again shortly; do not pay twice.')
    return redirect(link(account,'page',token))


@login_required
def history(request):
    # Import historical stay records on demand without rewriting original bookings.
    for booking in Booking.objects.filter(user=request.user,payment_account__isnull=True):
        if booking.final_amount>0 or booking.total_price>booking.discount_amount:
            service.for_booking(booking)
    rows=PaymentAccount.objects.filter(user=request.user).select_related('settlement').prefetch_related('transactions')
    return private(render(request,'payments/history.html',{'page_obj':Paginator(rows,20).get_page(request.GET.get('page'))}))


@login_required
@require_POST
def cancel(request,pk):
    account=get_object_or_404(PaymentAccount,pk=pk,user=request.user)
    try:
        service.request_cancel(account,request.POST.get('reason',''))
        messages.success(request,'Cancellation saved. Paid bookings are reviewed by staff.')
    except service.BookingError as exc:
        messages.error(request,str(exc))
    return redirect('payment_summary',pk=pk)


def receipt(request,pk):
    account,_=authorize(request,pk,allow_provider=True)
    if not account:
        return HttpResponseBadRequest('Receipt link expired. Sign in to download it.')
    if not account.transactions.filter(status__in=['captured','refunded']).exists():
        return HttpResponseBadRequest('A receipt is available after payment verification.')
    return receipt_pdf(account)


def receipt_pdf(account):
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
    from reportlab.lib.pagesizes import A4
    font_dir=settings.BASE_DIR / 'static' / 'fonts' / 'receipts'
    if 'DaksoraReceipt' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('DaksoraReceipt',str(font_dir/'DejaVuSans.ttf')))
        pdfmetrics.registerFont(TTFont('DaksoraReceiptBold',str(font_dir/'DejaVuSans-Bold.ttf')))
    ink=colors.HexColor('#183b31');green=colors.HexColor('#185b47');muted=colors.HexColor('#60746a')
    styles={
        'body':ParagraphStyle('body',fontName='DaksoraReceipt',fontSize=9,leading=13,textColor=ink,spaceAfter=4),
        'brand':ParagraphStyle('brand',fontName='DaksoraReceiptBold',fontSize=25,leading=32,textColor=green,spaceAfter=5),
        'heading':ParagraphStyle('heading',fontName='DaksoraReceiptBold',fontSize=12,leading=17,textColor=ink,spaceAfter=7),
        'small':ParagraphStyle('small',fontName='DaksoraReceipt',fontSize=8,leading=12,textColor=muted,spaceAfter=4),
        'amount':ParagraphStyle('amount',fontName='DaksoraReceiptBold',fontSize=10,leading=15,textColor=green,alignment=2),
    }
    def p(text,style='body'):
        return Paragraph(escape(str(text)).replace('\n','<br/>'),styles[style])
    response=HttpResponse(content_type='application/pdf')
    response['Content-Disposition']=f'attachment; filename="Daksora_{account.reference}_receipt.pdf"'
    story=[p('Daksora','brand'),p('Advance payment receipt' if account.payment_type=='advance' else 'Full payment invoice / receipt','heading'),
           p(f'{account.reference}  |  Booking: {account.get_status_display()}  |  {account.get_payment_status_display()}','small'),Spacer(1,14)]
    billing=account.billing
    billing_lines=[billing.get('full_name',''),billing.get('email',''),billing.get('phone',''),billing.get('address',''),
        ' '.join(str(billing.get(k,'')) for k in ['city','state','pin_code']).strip(),billing.get('country','')]
    if billing.get('gst_number'):billing_lines.append('GST: '+billing['gst_number'])
    if account.legacy:billing_lines.append('Historical record: original billing details only.')
    booking_lines=[account.title,f'Provider: {account.provider_name}']
    for key,label in [('room','Room'),('start_date','Start'),('end_date','End'),('guests','Guests'),('guide_name','Guide'),('language','Language')]:
        if account.details.get(key):booking_lines.append(f'{label}: {account.details[key]}')
    if account.details.get('guided_days'):booking_lines.append('Guiding days: '+', '.join(map(str,account.details['guided_days'])))
    info=Table([[[p('Billed to','heading'),p('\n'.join(v for v in billing_lines if v))],
                 [p('Booking details','heading'),p('\n'.join(booking_lines))]]],colWidths=[245,245])
    info.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#f0f4ee')),('LEFTPADDING',(0,0),(-1,-1),14),('RIGHTPADDING',(0,0),(-1,-1),14),('TOPPADDING',(0,0),(-1,-1),14),('BOTTOMPADDING',(0,0),(-1,-1),12)]))
    story.extend([info,Spacer(1,18)])
    rows=[['Base / agreed price',account.base_amount],['Discount',-account.discount_amount],['Final booking amount',account.final_amount]]
    if account.payment_type=='advance':rows.append(['Daksora 10% advance',account.platform_amount])
    rows.extend([['Paid online',account.amount_paid],[account.due_label,account.due_to_provider]])
    if account.refund_amount:rows.append(['Refund processed',account.refund_amount])
    table=Table([[p(label),p(f'INR {amount:,.2f}','amount')] for label,amount in rows],colWidths=[330,160])
    table.setStyle(TableStyle([('LINEBELOW',(0,0),(-1,-1),.4,colors.HexColor('#dce5d9')),('BOTTOMPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),8),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story.extend([table,Spacer(1,12)])
    note=(f'Pay INR {account.due_to_provider:,.2f} directly to the resort/provider under the booking terms. This is not an online balance payable to Daksora.' if account.due_to_provider else 'Paid in Full. No further amount is due from the customer for this booking.' if account.payment_status=='paid_in_full' and account.status!='cancelled' else 'See cancellation/refund status above. Original online payment details are preserved below.')
    story.extend([p(note),Spacer(1,12),p('Razorpay payment history','heading')])
    for tx in account.transactions.all():
        when=timezone.localtime(tx.paid_at or tx.created_at).strftime('%d %b %Y, %H:%M %Z')
        story.append(KeepTogether([p(f'{tx.get_status_display()} | INR {tx.amount:,.2f} | {tx.method.upper()} | {when}'),
            p(f'Payment: {tx.razorpay_payment_id or "Not recorded"}\nOrder: {tx.razorpay_order_id or "Not recorded"}','small')]))
    if account.refund_amount:story.append(p(f'Refund ID: {getattr(getattr(account,"refund",None),"razorpay_refund_id","")}','small'))
    story.extend([Spacer(1,12),p('Amounts follow the agreed booking price. No extra tax is calculated on this receipt. A statutory GST invoice, where applicable, is issued by the relevant supplier.','small')])
    def footer(canvas,doc):
        canvas.saveState();canvas.setFillColor(muted);canvas.setFont('DaksoraReceipt',8)
        canvas.drawString(48,28,'Daksora  |  Stay. Explore. South India.')
        canvas.drawRightString(A4[0]-48,28,f'{account.reference}  |  {doc.page}')
        canvas.restoreState()
    SimpleDocTemplate(response,pagesize=A4,rightMargin=48,leftMargin=48,topMargin=40,bottomMargin=46,title=f'Daksora {account.reference}').build(story,onFirstPage=footer,onLaterPages=footer)
    return private(response)


def provider_scope(user):
    return Q(provider=user) | Q(booking__resort__manager=user)


@login_required
def provider_dashboard(request):
    from .models import Resort, TravelPackage
    if not (request.user.is_staff or Resort.objects.filter(manager=request.user).exists() or TravelPackage.objects.filter(provider=request.user).exists()):
        return HttpResponseForbidden('Provider access required.')
    for booking in Booking.objects.filter(resort__manager=request.user,payment_account__isnull=True,total_price__gt=0):
        service.for_booking(booking)
    rows=PaymentAccount.objects.all() if request.user.is_staff else PaymentAccount.objects.filter(provider_scope(request.user))
    rows=rows.select_related('settlement','user').prefetch_related('transactions')
    enquiries=PackageEnquiry.objects.filter(package__provider=request.user,payment_account__isnull=True).exclude(status='closed')
    if request.user.is_staff:enquiries=PackageEnquiry.objects.filter(payment_account__isnull=True).exclude(status='closed')
    return private(render(request,'payments/provider.html',{'page_obj':Paginator(rows,20).get_page(request.GET.get('page')),
        'enquiries':enquiries.select_related('package','user')[:50],
        'collect_total':rows.filter(status__in=['confirmed','completed']).aggregate(v=Sum('due_to_provider'))['v'] or 0,
        'settlement_total':PartnerSettlement.objects.filter(account__in=rows,status='pending').aggregate(v=Sum('amount'))['v'] or 0}))


@login_required
def package_request_queue(request):
    from .models import TravelPackage
    if not (request.user.is_staff or TravelPackage.objects.filter(provider=request.user).exists()):
        return HttpResponseForbidden('Package manager access required.')
    rows=PackageEnquiry.objects.select_related('package__provider','user','guide','payment_account')
    if not request.user.is_staff:
        rows=rows.filter(package__provider=request.user)
    pending=rows.filter(payment_account__isnull=True).exclude(status='closed')
    accepted=rows.filter(payment_account__isnull=False)
    counts={'pending':pending.count(),'accepted':accepted.count()}
    status=request.GET.get('status','pending')
    if status not in ('pending','accepted','all'):status='pending'
    if status=='pending':rows=pending
    elif status=='accepted':rows=accepted
    search=request.GET.get('q','').strip()[:150]
    if search:
        rows=rows.filter(Q(package__name__icontains=search)|Q(user__username__icontains=search)|Q(user__first_name__icontains=search)|Q(user__last_name__icontains=search))
    return private(render(request,'payments/package_requests.html',{
        'page_obj':Paginator(rows.order_by('-created_at'),12).get_page(request.GET.get('page')),
        'counts':counts,'filter_status':status,'search':search,'today':timezone.localdate()}))


@login_required
def package_quote(request,pk):
    scope=PackageEnquiry.objects.select_related('package__provider','user','guide','payment_account')
    if not request.user.is_staff:scope=scope.filter(package__provider=request.user)
    enquiry=get_object_or_404(scope,pk=pk)
    account=getattr(enquiry,'payment_account',None)
    if account:
        messages.info(request,'This request was already accepted. Open Accepted to view its current booking and payment status.')
        return redirect(reverse('package_request_queue')+'?status=accepted')
    if enquiry.status=='closed' or enquiry.start_date<timezone.localdate():
        messages.error(request,'This request is closed or its trip date has passed.')
        return redirect('package_request_queue')
    deadline=timezone.localtime(timezone.now()+timedelta(days=1))
    if deadline.date()>enquiry.start_date:
        deadline=deadline.replace(year=enquiry.start_date.year,month=enquiry.start_date.month,day=enquiry.start_date.day,hour=23,minute=59)
    form=PackageQuoteForm(request.POST or None,enquiry=enquiry,actor=request.user,initial={
        'base_amount':enquiry.estimate.get('total'),'guide':enquiry.guide_id,'discount_amount':0,
        'valid_until':deadline.strftime('%Y-%m-%dT%H:%M'),'operator_response':enquiry.operator_response})
    if request.method=='POST' and form.is_valid():
        try:
            service.approve_package(enquiry,request.POST,request.user)
            messages.success(request,'Request accepted. The client can now pay 10% advance or the full amount from My package requests.')
            return redirect(reverse('package_request_queue')+'?status=accepted')
        except service.BookingError as exc:
            form.add_error(None,str(exc))
    return private(render(request,'payments/quote.html',{'form':form,'enquiry':enquiry}))


@staff_member_required
def finance(request):
    for booking in Booking.objects.filter(payment_account__isnull=True,total_price__gt=0):service.for_booking(booking)
    rows=PaymentAccount.objects.select_related('settlement','user').prefetch_related('transactions','events')
    return private(render(request,'payments/finance.html',{'page_obj':Paginator(rows,20).get_page(request.GET.get('page')),
        'online_total':rows.aggregate(v=Sum('amount_paid'))['v'] or 0,
        'platform_total':rows.filter(payment_status__in=['advance_paid','paid_in_full']).aggregate(v=Sum('platform_amount'))['v'] or 0,
        'refund_total':rows.aggregate(v=Sum('refund_amount'))['v'] or 0,
        'settlement_total':PartnerSettlement.objects.filter(status='pending').aggregate(v=Sum('amount'))['v'] or 0,
        'review_count':rows.filter(Q(payment_status='review')|Q(refund__status__in=['review','failed'])).count()}))


@staff_member_required
@require_POST
def staff_action(request,pk):
    account=get_object_or_404(PaymentAccount,pk=pk)
    action=request.POST.get('action')
    try:
        if action=='settle':service.record_settlement(account,request.user,request.POST.get('reference',''))
        elif action=='approve_cancel':service.approve_cancel(account)
        elif action=='reject_cancel':service.reject_cancel(account)
        elif action=='refund_status':service.reconcile_refund(account)
        elif action=='payment_status':service.reconcile(account)
        else:raise service.BookingError('Select a valid finance action.')
        messages.success(request,'Finance record updated. Review its current status below.')
    except service.BookingError as exc:messages.error(request,str(exc))
    except Exception:messages.error(request,'The provider could not be reached. No successful payment or refund has been assumed.')
    return redirect('admin_finance')


@staff_member_required
def export(request):
    response=HttpResponse(content_type='text/csv')
    response['Content-Disposition']='attachment; filename="Daksora_finance.csv"'
    writer=csv.writer(response)
    writer.writerow(['Reference','Kind','Customer','Provider','Total INR','Paid online INR','Due directly to provider INR','Daksora share INR','Settlement INR','Settlement status','Settlement reference','Booking status','Payment status','Refund INR'])
    def safe(value):
        text=str(value)
        return "'"+text if text.startswith(('=','+','-','@','\t','\r')) else text
    for a in PaymentAccount.objects.select_related('settlement','user'):
        s=getattr(a,'settlement',None)
        writer.writerow([safe(v) for v in [a.reference,'Stay' if a.booking_id else 'Package',a.user.username,a.provider_name,a.final_amount,a.amount_paid,a.due_to_provider,a.platform_amount,s.amount if s else 0,s.status if s else 'Not applicable',s.reference if s else '',a.status,a.payment_status,a.refund_amount]])
    return private(response)


def account_data(account,request=None):
    txs=[{'amount':str(t.amount),'payment_type':t.payment_type,'status':t.status,'method':t.method,
          'order_id':t.razorpay_order_id,'payment_id':t.razorpay_payment_id,'paid_at':t.paid_at.isoformat() if t.paid_at else None,'created_at':t.created_at.isoformat()} for t in account.transactions.all()]
    row={'id':account.pk,'booking_id':account.booking_id,'package_request_id':account.package_enquiry_id,'reference':account.reference,
         'title':account.title,'booking_status':account.status,'payment_status':account.payment_status,'payment_status_label':account.get_payment_status_display(),
         'payment_type':account.payment_type,'base_amount':str(account.base_amount),'discount_amount':str(account.discount_amount),
         'final_amount':str(account.final_amount),'daksora_share':str(account.platform_amount),'provider_share':str(account.provider_amount),
         'amount_paid':str(account.amount_paid),'due_to_provider':str(account.due_to_provider),'due_label':account.due_label,
         'online_balance_due':'0.00' if account.verified else str(account.online_amount) if account.status=='pending' and not account.amount_paid else '0.00',
         'refund_amount':str(account.refund_amount),'cancellation_status':account.cancellation_status,'details':account.details,'transactions':txs}
    if request:
        token=token_for(account)
        row['checkout_url']=request.build_absolute_uri(link(account,'summary',token))
        row['receipt_url']=request.build_absolute_uri(link(account,'receipt',token)) if any(t['status'] in ('captured','refunded') for t in txs) else None
    return row


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_history(request):
    for b in Booking.objects.filter(user=request.user,payment_account__isnull=True,total_price__gt=0):service.for_booking(b)
    page=Paginator(PaymentAccount.objects.filter(user=request.user).prefetch_related('transactions'),30).get_page(request.GET.get('page'))
    return Response({'payments':[account_data(a,request) for a in page],'page':page.number,'pages':page.paginator.num_pages})


@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def api_account(request,pk):
    account=get_object_or_404(PaymentAccount,pk=pk,user=request.user)
    if request.method=='POST':
        try:
            action=request.data.get('action')
            if action=='billing':service.save_billing(account,request.data)
            elif action=='start':service.start_order(account,request.data.get('payment_type'))
            elif action=='verify':service.verify_signature(account,request.data)
            elif action=='reconcile':service.reconcile(account)
            elif action=='cancel':service.request_cancel(account,request.data.get('reason',''))
            else:raise service.BookingError('Unknown payment action.')
        except service.BookingError as exc:return Response({'message':str(exc)},status=400)
        except Exception:return Response({'message':'The provider could not be reached. Reconcile before paying again.'},status=503)
        account.refresh_from_db()
    result=account_data(account,request)
    order=PaymentOrder.objects.filter(account=account).first()
    if order:
        result['order']={'id':order.razorpay_order_id,'amount':int(order.amount*100),'currency':'INR','key':settings.RAZORPAY_KEY_ID}
    return Response(result)


@csrf_exempt
@require_POST
def webhook(request):
    secret=settings.RAZORPAY_WEBHOOK_SECRET
    if not secret:return HttpResponse('Webhook not configured.',status=503)
    body=request.body
    if len(body)>262144:return HttpResponseBadRequest('Payload too large.')
    expected=hmac.new(secret.encode(),body,hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,request.headers.get('X-Razorpay-Signature','')):
        return HttpResponseForbidden('Invalid signature.')
    try:
        payload=json.loads(body)
        if not isinstance(payload,dict):raise ValueError()
        kind=payload.get('event','')
        if kind in ('payment.captured','payment.failed','order.paid'):
            payment=payload.get('payload',{}).get('payment',{}).get('entity',{})
            order=PaymentOrder.objects.filter(razorpay_order_id=payment.get('order_id')).first()
            if order:
                # Authenticated event plus a fresh server fetch; out-of-order failure cannot undo capture.
                service.record_payment(order,service.gateway().payment.fetch(payment['id']),expected_id=payment['id'])
        elif kind in ('refund.processed','refund.failed'):
            entity=payload.get('payload',{}).get('refund',{}).get('entity',{})
            refund=PaymentRefund.objects.filter(razorpay_refund_id=entity.get('id')).first()
            if not refund and entity.get('receipt'):
                refund=PaymentRefund.objects.filter(receipt=entity['receipt']).first()
            if refund:service.apply_refund(refund,service.gateway().refund.fetch(entity['id']))
    except (ValueError,KeyError,TypeError,service.BookingError):
        return HttpResponseBadRequest('Invalid event details.')
    except Exception:
        return HttpResponse('Reconciliation unavailable; retry event.',status=503)
    return JsonResponse({'received':True})
