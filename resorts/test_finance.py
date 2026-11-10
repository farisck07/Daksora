from datetime import timedelta
from decimal import Decimal
import hashlib
import hmac
import json
from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings, Client
from django.contrib.auth.models import User
from django.utils import timezone
from django.urls import reverse
from django.core.management import call_command
from rest_framework.test import APIClient
import razorpay
from .models import (State, District, Resort, RoomType, Booking, TravelPackage, TourGuide, PackageEnquiry,
                     PaymentAccount, PaymentTransaction, PaymentEvent, PartnerSettlement, PaymentRefund)
from . import booking_service as bs, finance_service as fs, finance_views as fv, package_service as ps

BILLING={'full_name':'Test Traveller','email':'guest@example.test','phone':'+919000000001','address':'Test address, Building 2',
         'city':'Kochi','state':'Kerala','pin_code':'682001','country':'India','gst_number':''}

@override_settings(PAYMENTS_ENABLED=True,RAZORPAY_KEY_ID='rzp_test_daksora',RAZORPAY_KEY_SECRET='test-only-secret',
                   RAZORPAY_WEBHOOK_SECRET='webhook-test-only',EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class FinanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user=User.objects.create_user('guest','guest@example.test','Strong-test-only-password-45')
        cls.other=User.objects.create_user('other','other@example.test','Strong-test-only-password-43')
        cls.provider=User.objects.create_user('provider','provider@example.test','Strong-test-only-password-42')
        cls.staff=User.objects.create_user('staff','staff@example.test','Strong-test-only-password-41',is_staff=True)
        cls.state=State.objects.create(name='Test State',slug='test-state')
        cls.district=District.objects.create(name='Test district',state=cls.state)
        cls.stay=Resort.objects.create(name='Test Resort',slug='test-resort',district=cls.district,manager=cls.provider)
        cls.room=RoomType.objects.create(resort=cls.stay,name='Garden Suite',price_per_night=Decimal('3500'),total_rooms=20)
        cls.package=TravelPackage.objects.create(state=cls.state,name='Test Coastal Journey',slug='test-coastal-journey',provider=cls.provider,
            start_city='Kochi',end_city='Kochi',duration_days=4,room_rate=1000,vehicle_rate=1000,meals_rate=200,entry_budget=100,parking_budget=100,service_fee=50)
        cls.guide=TourGuide.objects.create(state=cls.state,name='Confirmed Test Guide',daily_rate=500,languages='English',is_demo=False)
        cls.package.guides.add(cls.guide)

    def setUp(self):
        self.client.force_login(self.user)
        self.factory=patch('resorts.booking_service.payment_client').start()
        self.addCleanup(patch.stopall)
        self.gateway=self.factory.return_value
        real=razorpay.Client(auth=('rzp_test_daksora','test-only-secret'))
        self.gateway.payment=MagicMock(spec_set=real.payment)
        self.gateway.order=MagicMock(spec_set=real.order)
        self.gateway.refund=MagicMock(spec_set=real.refund)
        self.gateway.utility=real.utility
        self.counter=0
        def create(data):
            self.counter+=1
            return {'id':f'order_test_{self.counter}','amount':data['amount'],'currency':'INR'}
        self.gateway.order.create.side_effect=create

    def booking(self,plan='advance',price='3500'):
        self.room.price_per_night=Decimal(price);self.room.save()
        b=bs.create_booking(self.user,{'resort_id':self.stay.pk,'room_type_id':self.room.pk,
            'check_in':str(timezone.localdate()+timedelta(days=3)),'check_out':str(timezone.localdate()+timedelta(days=5)),
            'adults':2,'children':0,'payment_type':plan})
        return fs.for_booking(b)

    def package_account(self):
        e=ps.create_enquiry(self.user,self.package,{'travellers':2,'guide':self.guide.pk,'guided_days':[1,2],
            'language':'English','start_date':str(timezone.localdate()+timedelta(days=5))})
        return fs.approve_package(e,{'base_amount':'7500','discount_amount':'500','valid_until':timezone.now()+timedelta(days=1),
            'operator_response':'All services confirmed. Balance payable to the provider at trip end.','guide':self.guide.pk},self.provider)

    def order(self,a,plan='advance'):
        fs.save_billing(a,BILLING)
        return fs.start_order(a,plan)

    def capture(self,a,plan='advance',pid=None):
        order=self.order(a,plan)
        pid=pid or f'pay_{order.pk}'
        self.gateway.payment.fetch.return_value={'id':pid,'order_id':order.razorpay_order_id,'amount':int(order.amount*100),'currency':'INR','status':'captured','method':'upi'}
        sig=hmac.new(b'test-only-secret',f'{order.razorpay_order_id}|{pid}'.encode(),hashlib.sha256).hexdigest()
        data={'order_id':order.razorpay_order_id,'payment_id':pid,'signature':sig}
        return fs.verify_signature(a,data),data

    def test_7000_advance_stay(self):
        a,_=self.capture(self.booking())
        self.assertEqual((a.final_amount,a.platform_amount,a.provider_amount),(Decimal('7000'),Decimal('700'),Decimal('6300')))
        self.assertEqual((a.amount_paid,a.due_to_provider,a.payment_status,a.status),(Decimal('700'),Decimal('6300'),'advance_paid','confirmed'))
        self.assertFalse(PartnerSettlement.objects.filter(account=a).exists())
        b=Booking.objects.get(pk=a.booking_id)
        self.assertEqual((b.amount_paid,b.remaining_amount,b.payment_status),(Decimal('700'),Decimal('6300'),'advance_paid'))
        self.assertEqual(fv.account_data(a)['online_balance_due'],'0.00')

    def test_7000_full_stay_and_settlement(self):
        a,_=self.capture(self.booking(),'full')
        self.assertEqual((a.amount_paid,a.due_to_provider,a.payment_status),(Decimal('7000'),Decimal('0'),'paid_in_full'))
        self.assertEqual(a.settlement.amount,Decimal('6300'))
        fs.record_settlement(a,self.staff,'BANK-TEST-123')
        a.settlement.refresh_from_db()
        self.assertEqual(a.settlement.status,'settled')
        with self.assertRaises(bs.BookingError):fs.record_settlement(a,self.staff,'DUPLICATE')
        with self.assertRaises(bs.BookingError):fs.start_order(a,'advance')

    def test_both_package_payment_plans(self):
        for plan,amount,due in [('advance','700','6300'),('full','7000','0')]:
            a,_=self.capture(self.package_account(),plan)
            self.assertEqual((a.amount_paid,a.due_to_provider),(Decimal(amount),Decimal(due)))
            self.assertEqual(a.status,'confirmed')
            self.assertEqual(a.details['guide_name'],'Confirmed Test Guide')
            self.assertEqual(PartnerSettlement.objects.filter(account=a).exists(),plan=='full')
            self.assertContains(self.client.get(reverse('package_request_detail',args=[a.package_enquiry_id])),'Booking & receipt')

    def test_rounding_discount_and_no_client_amount_override(self):
        a=self.booking(price='3500.05')
        self.assertEqual((a.platform_amount,a.provider_amount),(Decimal('700.01'),Decimal('6300.09')))
        client=APIClient();client.force_authenticate(self.user)
        self.assertEqual(client.post(f'/api/payments/{a.pk}/',{'action':'billing',**BILLING,'final_amount':'1','platform_amount':'1'},format='json').status_code,200)
        r=client.post(f'/api/payments/{a.pk}/',{'action':'start','payment_type':'advance','amount':'1','amount_paid':'1'},format='json')
        self.assertEqual(r.status_code,200,r.data)
        self.assertEqual(r.data['order']['amount'],70001)
        a.refresh_from_db();self.assertEqual(a.amount_paid,0)

    def test_invalid_billing_and_locked_snapshot(self):
        a=self.booking()
        with self.assertRaises(bs.BookingError):fs.start_order(a,'advance')
        with self.assertRaises(bs.BookingError):fs.save_billing(a,{**BILLING,'pin_code':'123'})
        order=self.order(a)
        with self.assertRaises(bs.BookingError):fs.save_billing(a,{**BILLING,'full_name':'Changed'})
        with self.assertRaises(bs.BookingError):fs.start_order(a,'full')
        self.assertEqual(fs.start_order(a,'advance').pk,order.pk)
        self.assertEqual(self.gateway.order.create.call_count,1)

    def test_real_signature_rejects_forgery_and_wrong_order(self):
        a=self.booking();order=self.order(a)
        for data in [{'order_id':order.razorpay_order_id,'payment_id':'pay_fake','signature':'fake'},
                     {'order_id':'wrong','payment_id':'pay_fake','signature':'fake'}]:
            with self.assertRaises(bs.BookingError):fs.verify_signature(a,data)
        self.gateway.payment.fetch.assert_not_called()
        a.refresh_from_db();self.assertEqual(a.payment_status,'pending')

    def test_capture_requires_exact_amount_currency_and_status(self):
        a=self.booking();o=self.order(a)
        for extra in [{'amount':1},{'currency':'USD'},{'order_id':'other'}]:
            with self.assertRaises(bs.BookingError):fs.record_payment(o,{'id':'pay_bad','order_id':o.razorpay_order_id,'amount':70000,'currency':'INR','status':'captured',**extra})
        fs.record_payment(o,{'id':'pay_bad','order_id':o.razorpay_order_id,'amount':70000,'currency':'INR','status':'authorized'})
        a.refresh_from_db();self.assertEqual(a.amount_paid,0);self.assertFalse(a.verified)

    def test_duplicate_verification_and_failure_after_capture(self):
        a,data=self.capture(self.booking(),'full')
        fs.verify_signature(a,data)
        self.assertEqual(a.transactions.count(),1)
        self.assertEqual(PartnerSettlement.objects.filter(account=a).count(),1)
        self.assertEqual(self.gateway.payment.fetch.call_count,1)
        fs.record_payment(a.payment_order,{'id':data['payment_id'],'order_id':data['order_id'],'amount':700000,'currency':'INR','status':'failed'})
        a.refresh_from_db();self.assertEqual(a.payment_status,'paid_in_full')

    def test_failed_attempt_retained_when_retry_succeeds(self):
        a=self.booking();o=self.order(a)
        fs.record_payment(o,{'id':'pay_failed','order_id':o.razorpay_order_id,'amount':70000,'currency':'INR','status':'failed'})
        fs.record_payment(o,{'id':'pay_success','order_id':o.razorpay_order_id,'amount':70000,'currency':'INR','status':'captured'})
        self.assertEqual(set(a.transactions.values_list('status',flat=True)),{'failed','captured'})
        self.assertEqual(a.events.filter(kind='payment_failed').count(),1)

    def test_ownership_and_csrf(self):
        a=self.booking();self.client.force_login(self.other)
        for path in ['summary','billing','pay','receipt']:
            self.assertEqual(self.client.get(f'/payments/{a.pk}/{path}/').status_code,404)
        api=APIClient();api.force_authenticate(self.other)
        self.assertEqual(api.get(f'/api/payments/{a.pk}/').status_code,404)
        secure=Client(enforce_csrf_checks=True);secure.force_login(self.user)
        self.assertEqual(secure.post(f'/payments/{a.pk}/verify/',{}).status_code,403)
        self.assertEqual(self.client.get(f'/payments/{a.pk}/verify/').status_code,405)

    def test_billing_origin_and_referrer_protection_for_stays_and_packages(self):
        for account in [self.booking(),self.package_account()]:
            for signed in [False,True]:
                with self.subTest(package=bool(account.package_enquiry_id),signed=signed):
                    client=Client(enforce_csrf_checks=True,HTTP_HOST='127.0.0.1:8000')
                    token=fv.token_for(account) if signed else ''
                    if not signed:client.force_login(self.user)
                    url=fv.link(account,'billing',token)
                    response=client.get(url)
                    self.assertEqual(response.status_code,200)
                    self.assertEqual(response['Referrer-Policy'],'same-origin')
                    self.assertEqual(response['Cache-Control'],'no-store')
                    csrf=client.cookies['csrftoken'].value
                    data={**BILLING,'csrfmiddlewaretoken':csrf,'checkout_token':token}
                    # Valid cookies/tokens must never make an opaque or foreign
                    # origin trusted. The fix is the response policy, not a bypass.
                    for origin in ['null','https://untrusted.example']:
                        self.assertEqual(client.post(url,data,HTTP_ORIGIN=origin).status_code,403)
                    missing={**data};missing.pop('csrfmiddlewaretoken')
                    self.assertEqual(client.post(url,missing,HTTP_ORIGIN='http://127.0.0.1:8000').status_code,403)
                    response=client.post(url,data,HTTP_ORIGIN='http://127.0.0.1:8000')
                    self.assertRedirects(response,fv.link(account,'page',token),fetch_redirect_response=False)
                    account.refresh_from_db();self.assertEqual(account.billing['full_name'],BILLING['full_name'])
                    # Browsers omitting Origin on HTTPS still need a same-site
                    # Referer; the payment policy must allow it.
                    self.assertEqual(client.post(url,data,secure=True).status_code,403)
                    response=client.post(url,data,secure=True,HTTP_REFERER='https://127.0.0.1:8000'+url)
                    self.assertEqual(response.status_code,302)

    def test_signed_mobile_checkout(self):
        a=self.booking();self.client.logout()
        self.assertEqual(self.client.get(f'/payments/{a.pk}/summary/?token=bad').status_code,400)
        self.assertEqual(self.client.get(f'/payments/{a.pk}/summary/?token={fv.token_for(a)}').status_code,200)
        other=self.booking()
        self.assertEqual(self.client.get(f'/payments/{other.pk}/summary/?token={fv.token_for(a)}').status_code,400)

    def test_full_web_flow_and_receipt(self):
        a=self.booking()
        self.assertContains(self.client.get(f'/payments/{a.pk}/summary/'),'10%')
        r=self.client.post(f'/payments/{a.pk}/billing/',BILLING)
        self.assertRedirects(r,f'/payments/{a.pk}/pay/')
        r=self.client.post(f'/payments/{a.pk}/pay/',{'action':'start','payment_type':'advance'})
        self.assertRedirects(r,f'/payments/{a.pk}/pay/')
        o=a.payment_order
        fs.record_payment(o,{'id':'pay_web','order_id':o.razorpay_order_id,'amount':70000,'currency':'INR','status':'captured','method':'upi'})
        response=self.client.get(f'/payments/{a.pk}/pay/')
        self.assertContains(response,'Your journey is confirmed.')
        self.assertContains(response,'Due at Resort')
        pdf=self.client.get(f'/payments/{a.pk}/receipt/')
        self.assertEqual(pdf.status_code,200);self.assertTrue(pdf.content.startswith(b'%PDF'))
        self.assertNotContains(response,'test-only-secret')

    def test_customer_history_and_mobile_finance_schema(self):
        a,_=self.capture(self.booking())
        self.assertContains(self.client.get('/payments/'),'Due at Resort')
        api=APIClient();api.force_authenticate(self.user)
        data=api.get('/api/payments/').data['payments'][0]
        self.assertEqual(data['due_to_provider'],'6300.00');self.assertEqual(data['online_balance_due'],'0.00')
        self.assertIn('receipt_url',data)
        self.assertNotIn('signature',json.dumps(data))
        self.assertEqual(api.get('/api/bookings/').data[0]['payment']['id'],a.pk)

    def test_provider_and_finance_permissions(self):
        a,_=self.capture(self.booking(),'full')
        self.assertEqual(self.client.get('/manager/payments/').status_code,403)
        self.client.force_login(self.provider)
        response=self.client.get('/manager/payments/')
        self.assertContains(response,'collect ₹0 from guest.')
        self.assertEqual(self.client.get(f'/payments/{a.pk}/receipt/').status_code,200)
        self.assertEqual(self.client.post(f'/payments/{a.pk}/staff-action/',{'action':'settle','reference':'FORGED'}).status_code,302)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get('/admin-finance/').status_code,200)
        self.assertEqual(self.client.get('/admin-finance/export/').status_code,200)

    def test_package_quote_permission_and_snapshot(self):
        a=self.package_account()
        with self.assertRaises(bs.BookingError):fs.approve_package(a.package_enquiry,{},self.other)
        with self.assertRaises(bs.BookingError):fs.approve_package(a.package_enquiry,{},self.provider)
        self.package.room_rate=99999;self.package.save()
        a.refresh_from_db();self.assertEqual(a.final_amount,7000)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(f'/manager/package-requests/{a.package_enquiry_id}/quote/').status_code,404)

    def test_unassigned_demo_guide_cannot_be_approved(self):
        self.guide.is_demo=True;self.guide.save()
        with self.assertRaises(bs.BookingError):self.package_account()
        self.assertFalse(PaymentAccount.objects.exists())

    def test_approved_package_checkout_is_visible_on_list_and_detail(self):
        account=self.package_account()
        url=fv.link(account)
        detail=f'/package-requests/{account.package_enquiry_id}/'
        for path in ['/package-requests/',detail]:
            response=self.client.get(path)
            self.assertContains(response,f'href="{url}"')
            self.assertContains(response,'Review booking & pay')
            self.assertNotContains(response,'Awaiting provider approval')
        response=self.client.get(detail)
        self.assertContains(response,'Pay 10% Advance · ₹700.00')
        self.assertContains(response,'Pay Full Amount · ₹7000.00')
        self.capture(account,'full')
        for path in ['/package-requests/',detail]:
            response=self.client.get(path)
            self.assertContains(response,'Paid in Full')
            self.assertContains(response,'Due to Provider ₹0.00')
            self.assertNotContains(response,'Review booking & pay')

    def test_admin_exposes_provider_setup_and_quote_approval(self):
        enquiry=ps.create_enquiry(self.user,self.package,{'travellers':2,'start_date':str(timezone.localdate()+timedelta(days=10)),'guide':''})
        self.package.provider=None;self.package.save(update_fields=['provider'])
        self.staff.is_superuser=True;self.staff.save(update_fields=['is_superuser'])
        self.client.force_login(self.staff)
        response=self.client.get(reverse('admin:resorts_packageenquiry_change',args=[enquiry.pk]))
        self.assertContains(response,reverse('package_quote',args=[enquiry.pk]))
        self.assertContains(response,'Changing the request status alone does not enable checkout.')
        response=self.client.get(reverse('package_quote',args=[enquiry.pk]))
        self.assertContains(response,'Assign a package manager here.')
        self.assertContains(response,'name="provider"')

    def request_data(self,**changes):
        data={'base_amount':'7500','discount_amount':'500',
            'valid_until':timezone.localtime(timezone.now()+timedelta(days=1)).strftime('%Y-%m-%dT%H:%M'),
            'operator_response':'Services confirmed. Pickup in Kochi. Balance due to provider at trip end.',
            'guide':''}
        data.update(changes);return data

    def new_package_request(self):
        return ps.create_enquiry(self.user,self.package,{'travellers':2,'start_date':str(timezone.localdate()+timedelta(days=10)),'guide':''})

    def test_manager_acceptance_enables_client_checkout_once(self):
        enquiry=self.new_package_request()
        client=Client(enforce_csrf_checks=True,HTTP_HOST='127.0.0.1:8000')
        client.force_login(self.provider)
        queue=reverse('package_request_queue');quote=reverse('package_quote',args=[enquiry.pk])
        self.assertContains(client.get(queue),enquiry.short_reference)
        response=client.get(quote)
        self.assertEqual(response['Referrer-Policy'],'same-origin')
        self.assertFalse(PaymentAccount.objects.filter(package_enquiry=enquiry).exists())
        data=self.request_data(provider=self.other.pk,csrfmiddlewaretoken=client.cookies['csrftoken'].value)
        self.assertEqual(client.post(quote,data,HTTP_ORIGIN='null').status_code,403)
        response=client.post(quote,data,HTTP_ORIGIN='http://127.0.0.1:8000')
        self.assertRedirects(response,queue+'?status=accepted',fetch_redirect_response=False)
        account=PaymentAccount.objects.get(package_enquiry=enquiry)
        self.assertEqual(account.provider,self.provider)  # Forged provider field cannot reassign it.
        self.assertEqual((account.final_amount,account.platform_amount,account.provider_amount),(7000,700,6300))
        self.assertEqual(account.payment_status,'pending')
        self.assertFalse(account.verified)
        self.assertContains(self.client.get('/package-requests/'),'Review booking & pay')
        self.client.post(fv.link(account,'billing'),BILLING)
        self.assertContains(self.client.get(fv.link(account,'page')),'Pay 10% Advance')
        self.assertEqual(self.user.notifications.filter(title='Package request accepted').count(),1)
        self.assertEqual(client.post(quote,data,HTTP_ORIGIN='http://127.0.0.1:8000').status_code,302)
        self.assertEqual(PaymentAccount.objects.filter(package_enquiry=enquiry).count(),1)
        self.assertEqual(self.user.notifications.filter(title='Package request accepted').count(),1)

    def test_package_manager_queue_and_navigation_are_scoped(self):
        enquiry=self.new_package_request()
        self.assertEqual(self.client.get(reverse('package_request_queue')).status_code,403)
        self.assertNotContains(self.client.get('/dashboard/'),'Manage package requests')
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(reverse('package_quote',args=[enquiry.pk]),self.request_data()).status_code,404)
        self.package.provider=self.other;self.package.save(update_fields=['provider'])
        from .models import TravelPackage
        TravelPackage.objects.create(state=self.state,name='Another provider package',slug='other-provider-queue',provider=self.provider,duration_days=2,
            room_rate=1000,vehicle_rate=1000,meals_rate=200,entry_budget=100,parking_budget=100,service_fee=50)
        self.client.force_login(self.provider)
        self.assertNotContains(self.client.get(reverse('package_request_queue')),enquiry.short_reference)
        self.assertContains(self.client.get('/dashboard/'),'Manage package requests')
        self.assertEqual(self.client.get(reverse('package_quote',args=[enquiry.pk])).status_code,404)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse('package_request_queue')),enquiry.short_reference)

    def test_admin_assigns_manager_and_accepts_from_web_app(self):
        enquiry=self.new_package_request()
        self.package.provider=None;self.package.save(update_fields=['provider'])
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse('package_request_queue')),'Assign when accepting')
        url=reverse('package_quote',args=[enquiry.pk])
        bad=self.client.post(url,self.request_data(provider=self.provider.pk,discount_amount='9000'))
        self.assertEqual(bad.status_code,200)
        self.package.refresh_from_db();self.assertIsNone(self.package.provider_id)
        self.assertFalse(PaymentAccount.objects.filter(package_enquiry=enquiry).exists())
        response=self.client.post(url,self.request_data(provider=self.provider.pk))
        self.assertEqual(response.status_code,302)
        self.package.refresh_from_db();self.assertEqual(self.package.provider,self.provider)
        account=PaymentAccount.objects.get(package_enquiry=enquiry)
        self.assertEqual(account.provider,self.provider)
        self.assertEqual(account.final_amount,7000)

    def test_inactive_manager_and_closed_request_cannot_be_accepted(self):
        enquiry=self.new_package_request()
        self.package.provider=None;self.package.save(update_fields=['provider'])
        self.other.is_active=False;self.other.save(update_fields=['is_active'])
        self.client.force_login(self.staff)
        url=reverse('package_quote',args=[enquiry.pk])
        self.assertEqual(self.client.post(url,self.request_data(provider=self.other.pk)).status_code,200)
        self.assertFalse(PaymentAccount.objects.filter(package_enquiry=enquiry).exists())
        enquiry.status='closed';enquiry.save(update_fields=['status'])
        self.assertEqual(self.client.post(url,self.request_data(provider=self.provider.pk)).status_code,302)
        self.assertFalse(PaymentAccount.objects.filter(package_enquiry=enquiry).exists())

    def test_expired_orders_and_late_capacity_capture(self):
        a=self.booking();o=self.order(a)
        PaymentAccount.objects.filter(pk=a.pk).update(expires_at=timezone.now()-timedelta(seconds=1))
        with self.assertRaises(bs.BookingError):fs.start_order(a,'advance')
        self.room.total_rooms=0;self.room.save()
        result=fs.record_payment(o,{'id':'pay_late','order_id':o.razorpay_order_id,'amount':70000,'currency':'INR','status':'captured'})
        self.assertEqual(result.payment_status,'review')
        self.assertEqual(result.amount_paid,700)
        self.assertEqual(result.status,'pending')
        self.assertFalse(PartnerSettlement.objects.filter(account=a).exists())

    def test_webhook_signature_replay_and_event_order(self):
        a=self.booking();o=self.order(a)
        payment={'id':'pay_hook','order_id':o.razorpay_order_id,'amount':70000,'currency':'INR','status':'captured','method':'upi'}
        self.gateway.payment.fetch.return_value=payment
        payload=json.dumps({'event':'payment.captured','payload':{'payment':{'entity':payment}}}).encode()
        url='/payments/razorpay/webhook/'
        self.assertEqual(self.client.post(url,payload,content_type='application/json',HTTP_X_RAZORPAY_SIGNATURE='bad').status_code,403)
        signature=hmac.new(b'webhook-test-only',payload,hashlib.sha256).hexdigest()
        for _ in range(2):self.assertEqual(self.client.post(url,payload,content_type='application/json',HTTP_X_RAZORPAY_SIGNATURE=signature).status_code,200)
        self.assertEqual(a.transactions.count(),1)
        a.refresh_from_db();self.assertTrue(a.verified)

    def test_reconciliation_recovers_abandoned_browser(self):
        a=self.booking();o=self.order(a)
        self.gateway.order.payments.return_value={'items':[{'id':'pay_abandoned','order_id':o.razorpay_order_id,'amount':70000,'currency':'INR','status':'captured'}]}
        self.assertEqual(fs.reconcile(a).payment_status,'advance_paid')

    def test_refund_keeps_history_and_cancels_settlement(self):
        a,data=self.capture(self.booking(),'full')
        fs.request_cancel(a,'Plans changed')
        self.gateway.payment.refund.return_value={'id':'rfnd_test','payment_id':data['payment_id'],'amount':700000,'status':'processed'}
        result=fs.approve_cancel(a)
        self.assertEqual(result.payment_status,'refunded')
        self.assertEqual((result.refund_amount,result.due_to_provider),(Decimal('7000'),Decimal('0')))
        self.assertEqual(result.settlement.status,'cancelled')
        self.assertEqual(result.transactions.count(),1)
        self.assertTrue(result.events.filter(kind='payment_captured').exists())
        with self.assertRaises(bs.BookingError):fs.approve_cancel(a)
        self.assertEqual(self.gateway.payment.refund.call_count,1)

    def test_advance_refund_only_returns_online_10_percent(self):
        a,data=self.capture(self.package_account(),'advance')
        fs.request_cancel(a,'Plans changed')
        self.gateway.payment.refund.return_value={'id':'rfnd_pkg','payment_id':data['payment_id'],'amount':70000,'status':'processed'}
        result=fs.approve_cancel(a)
        self.assertEqual(result.refund_amount,700)
        self.assertEqual(self.gateway.payment.refund.call_args.args[1]['amount'],70000)

    def test_pending_refund_not_marked_refunded_and_timeout_not_retried(self):
        a,data=self.capture(self.booking())
        fs.request_cancel(a,'Plans changed')
        self.gateway.payment.refund.side_effect=TimeoutError('unknown external response')
        result=fs.approve_cancel(a)
        self.assertEqual(result.refund.status,'review')
        self.assertNotEqual(result.payment_status,'refunded')
        with self.assertRaises(bs.BookingError):fs.approve_cancel(a)
        self.assertEqual(self.gateway.payment.refund.call_count,1)
        self.gateway.payment.fetch_multiple_refund.return_value={'items':[{'id':'rfnd_recovered','payment_id':data['payment_id'],'amount':70000,'status':'processed','receipt':result.refund.receipt}]}
        self.assertEqual(fs.reconcile_refund(result).payment_status,'refunded')

    def test_24_hour_policy_and_settled_payout_guard(self):
        a,_=self.capture(self.booking(),'full')
        PaymentAccount.objects.filter(pk=a.pk).update(paid_at=timezone.now()-timedelta(hours=25))
        fs.request_cancel(a,'Plans changed');result=fs.approve_cancel(a)
        self.gateway.payment.refund.assert_not_called()
        self.assertEqual(result.status,'cancelled');self.assertEqual(result.settlement.status,'held')
        b,_=self.capture(self.booking(),'full')
        fs.record_settlement(b,self.staff,'BANK-PAID')
        fs.request_cancel(b,'Plans changed')
        with self.assertRaises(bs.BookingError):fs.approve_cancel(b)

    def test_refund_rejection_releases_only_cancellation_hold(self):
        a,_=self.capture(self.booking(),'full')
        fs.request_cancel(a,'Plans changed')
        fs.reject_cancel(a)
        a.refresh_from_db();a.settlement.refresh_from_db()
        self.assertEqual(a.status,'confirmed');self.assertEqual(a.settlement.status,'pending')

    def test_legacy_import_preserves_original_money_and_holds_settlement(self):
        b=bs.create_booking(self.user,{'resort_id':self.stay.pk,'room_type_id':self.room.pk,
            'check_in':str(timezone.localdate()+timedelta(days=3)),'check_out':str(timezone.localdate()+timedelta(days=5)),'adults':1})
        b.is_paid=True;b.amount_paid=b.final_amount;b.remaining_amount=0;b.payment_status='paid';b.status='confirmed';b.save()
        a=fs.for_booking(b)
        self.assertTrue(a.legacy);self.assertEqual(a.settlement.status,'held')
        b.refresh_from_db();self.assertEqual(b.payment_status,'paid')
        self.assertEqual(a.transactions.count(),1)
        self.assertEqual(fs.for_booking(b).pk,a.pk)


    def test_legacy_zero_final_amount_gets_safe_snapshot_without_rewriting(self):
        a=self.booking()
        b=a.booking
        # Model an original pre-price-migration row, before it has a ledger.
        PaymentAccount.objects.filter(pk=a.pk).delete()
        Booking.objects.filter(pk=b.pk).update(final_amount=0,discount_amount=500)
        b.refresh_from_db()
        snapshot=fs.for_booking(b)
        self.assertEqual(snapshot.final_amount,Decimal('6500'))
        self.assertEqual(snapshot.platform_amount,Decimal('650'))
        b.refresh_from_db();self.assertEqual(b.final_amount,0)
        self.assertEqual(self.client.get(reverse('booking_confirmation',args=[b.pk])).status_code,200)
