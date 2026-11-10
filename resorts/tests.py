from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings, Client
from django.contrib.auth.models import User
from django.core.management import call_command
from django.utils import timezone
from django.urls import reverse
from rest_framework.test import APIClient

from .models import State, District, Resort, RoomType, Booking, Profile, TouristPlace, Coupon
from . import booking_service


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class TravelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_daksora', verbosity=0)
        cls.user = User.objects.create_user('traveller', 'traveller@example.test', 'Strong-test-only-pass-87')
        cls.other = User.objects.create_user('other', password='Other-test-only-pass-92')
        cls.kerala = State.objects.get(slug='kerala')
        cls.goa = State.objects.get(slug='goa')
        cls.district = District.objects.filter(state=cls.kerala).first()
        cls.stay = Resort.objects.create(name='Test stay', slug='test-stay', district=cls.district, description='A test.',
            short_description='Test only', address='Test address', phone='', email='', stay_type='homestay')
        cls.room = RoomType.objects.create(resort=cls.stay, name='Test room', description='Test', price_per_night=1000,
            max_adults=2, max_children=1, total_rooms=1)

    def data(self, **changes):
        today = timezone.localdate()
        data = {'resort_id':self.stay.pk, 'room_type_id':self.room.pk, 'check_in':str(today+timedelta(days=2)),
            'check_out':str(today+timedelta(days=4)), 'adults':2, 'children':0}
        data.update(changes)
        return data

    def api(self):
        client=APIClient()
        client.force_authenticate(self.user)
        return client

    def test_catalog_and_all_state_pages_render(self):
        self.assertEqual(State.objects.count(), 7)
        self.assertEqual(TouristPlace.objects.count(), 7)
        for state in State.objects.all():
            for url in ['/', '/resorts/', '/places/', '/map/']:
                response=self.client.get(url, {'state':state.slug})
                self.assertEqual(response.status_code,200,(url,state.slug))
        for p in TouristPlace.objects.all():
            self.assertEqual(self.client.get(reverse('place_detail',args=[p.slug])).status_code,200)

    def test_login_requires_selection_and_blocks_external_next(self):
        response=self.client.post('/login/?next=https://example.invalid/steal',{'username':'traveller','password':'Strong-test-only-pass-87'})
        self.assertRedirects(response,'/choose-state/')
        response=self.client.post('/choose-state/',{'state':'goa'})
        self.assertRedirects(response,'/')
        self.assertEqual(Profile.objects.get(user=self.user).selected_state,self.goa)
        self.assertContains(self.client.get('/'),'Goa')

    def test_map_pages_allow_origin_only_tile_referrers(self):
        place=TouristPlace.objects.filter(state=self.kerala).first()
        for url in ['/map/',reverse('place_detail',args=[place.slug])]:
            with self.subTest(url=url):
                response=self.client.get(url)
                self.assertEqual(response.status_code,200)
                self.assertEqual(response['Referrer-Policy'],'strict-origin-when-cross-origin')
                self.assertContains(response,'id="map-fallback"')

    def test_state_switch_persists_for_navigation(self):
        self.client.get('/', {'state':'goa'})
        self.assertEqual(self.client.session['state_slug'],'goa')
        response=self.client.get('/resorts/')
        self.assertNotContains(response,'Test stay')

    def test_api_filters_and_schema(self):
        c=self.api()
        self.assertEqual(c.post('/api/select-state/',{'state':'goa'}).status_code,200)
        self.assertEqual(c.get('/api/resorts/').data['count'],0)
        response=c.get('/api/resorts/?state=kerala&type=homestay')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data['count'],1)
        row=response.data['resorts'][0]
        self.assertEqual(row['state']['slug'],'kerala')
        self.assertIn('room_types',row)
        self.assertNotIn('account_number',row)
        self.assertEqual(c.get('/api/resorts/?state=missing').data['count'],0)
        places=c.get('/api/places/?state=goa').data['places']
        self.assertEqual(len(places),1)
        self.assertIsNone(places[0]['ticket_price'])

    def test_invalid_search_input_is_handled(self):
        self.assertEqual(self.client.get('/resorts/?max_price=abc&district=bad').status_code,200)

    def test_client_cannot_forge_paid_booking(self):
        response=self.api().post('/api/create-booking/',self.data(payment_status='paid',amount_paid=1,total_price=1),format='json')
        self.assertEqual(response.status_code,201,response.data)
        booking=Booking.objects.get(pk=response.data['booking_id'])
        self.assertFalse(booking.is_paid)
        self.assertEqual(booking.payment_status,'pending')
        self.assertEqual(booking.total_price,Decimal('2000.00'))
        self.assertEqual(booking.amount_paid,0)

    def test_invalid_booking_inputs_and_cross_property_room(self):
        c=self.api()
        for change in [{'adults':'bad'},{'adults':0},{'children':-1},{'adults':3},{'check_out':'invalid'},
                       {'check_in':'2020-01-01'},{'room_type_id':999999},{'payment_type':'fake'},
                       {'resort_id':999999}]:
            self.assertEqual(c.post('/api/create-booking/',self.data(**change),format='json').status_code,400,change)
        self.assertEqual(Booking.objects.count(),0)

    def test_capacity_uses_overlapping_dates(self):
        booking_service.create_booking(self.user,self.data())
        with self.assertRaises(booking_service.BookingError):
            booking_service.create_booking(self.other,self.data())
        today=timezone.localdate()
        booking_service.create_booking(self.other,self.data(check_in=str(today+timedelta(days=5)),check_out=str(today+timedelta(days=6))))
        self.room.refresh_from_db()
        self.assertEqual(self.room.total_rooms,1)

    def test_sample_stays_are_not_bookable(self):
        self.stay.is_demo=True
        self.stay.save()
        self.assertEqual(self.api().post('/api/create-booking/',self.data(),format='json').status_code,400)

    @override_settings(PAYMENTS_ENABLED=True,RAZORPAY_KEY_ID='test_key',RAZORPAY_KEY_SECRET='test_secret')
    def test_payment_verification_uses_stored_order_discount_and_is_idempotent(self):
        now=timezone.now()
        Coupon.objects.create(code='TEST10',discount_type='percentage',discount_value=10,valid_from=now-timedelta(days=1),valid_to=now+timedelta(days=1))
        booking=booking_service.create_booking(self.user,self.data(coupon_code='TEST10',payment_type='advance'))
        booking.razorpay_order_id='order_expected';booking.save()
        data={'order_id':'order_expected','payment_id':'pay_123','signature':'test_signature'}
        with patch('resorts.booking_service.payment_client') as factory:
            gateway=factory.return_value
            gateway.payment.fetch.return_value={'id':'pay_123','order_id':'order_expected','amount':18000,'currency':'INR','status':'captured'}
            with self.assertRaises(booking_service.BookingError):
                booking_service.verify(booking,{**data,'order_id':'other_order'})
            paid=booking_service.verify(booking,data)
            self.assertEqual(paid.amount_paid,Decimal('180.00'))
            self.assertEqual(paid.remaining_amount,Decimal('1620.00'))
            booking_service.verify(booking,data)
            self.assertEqual(gateway.payment.fetch.call_count,1)
        self.room.refresh_from_db()
        self.assertEqual(self.room.total_rooms,1)

    @override_settings(PAYMENTS_ENABLED=True)
    def test_uncaptured_or_wrong_amount_payments_are_not_confirmed(self):
        booking=booking_service.create_booking(self.user,self.data())
        booking.razorpay_order_id='order_expected';booking.save()
        with patch('resorts.booking_service.payment_client') as factory:
            for payment in [{'order_id':'order_expected','amount':1,'currency':'INR','status':'captured'},
                            {'order_id':'order_expected','amount':200000,'currency':'INR','status':'authorized'}]:
                factory.return_value.payment.fetch.return_value=payment
                with self.assertRaises(booking_service.BookingError):
                    booking_service.verify(booking,{'order_id':'order_expected','payment_id':'pay_1','signature':'sig'})
        booking.refresh_from_db()
        self.assertFalse(booking.is_paid)

    def test_checkout_ownership_signed_link_and_csrf(self):
        booking=booking_service.create_booking(self.user,self.data())
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(f'/checkout/{booking.pk}/').status_code,404)
        self.client.logout()
        self.assertEqual(self.client.get(f'/checkout/{booking.pk}/?token=bad').status_code,400)
        token=booking_service.checkout_token(booking)
        self.assertEqual(self.client.get(f'/checkout/{booking.pk}/?token={token}').status_code,200)
        self.assertEqual(self.client.get('/verify-payment/').status_code,405)
        secure=Client(enforce_csrf_checks=True)
        self.assertEqual(secure.post('/verify-payment/',{'booking':booking.pk,'checkout_token':token}).status_code,403)

    def test_protected_accounts_and_existing_pages(self):
        self.assertEqual(APIClient().post('/api/create-booking/',self.data()).status_code,401)
        self.client.force_login(self.user)
        self.client.post('/choose-state/',{'state':'kerala'})
        for url in ['/profile/','/settings/','/bookings/','/notifications/','/resorts/test-stay/', '/resorts/test-stay/book/']:
            self.assertEqual(self.client.get(url).status_code,200,url)
        self.assertEqual(self.client.get('/logout/').status_code,405)

    def test_api_registration_validates_password_and_email(self):
        c=APIClient()
        self.assertEqual(c.post('/api/register/',{'username':'new','email':'bad','password':'123'}).status_code,400)
        self.assertFalse(User.objects.filter(username='new').exists())
        response=c.post('/api/register/',{'username':'new','email':'new@example.test','password':'A-different-test-pass-77'})
        self.assertEqual(response.status_code,201,response.data)
        self.assertIn('refresh',response.data)

    def test_paid_cancellation_is_a_review_request(self):
        booking=booking_service.create_booking(self.user,self.data())
        booking.is_paid=True;booking.status='confirmed';booking.payment_status='paid';booking.save()
        response=self.api().post(f'/api/bookings/{booking.pk}/cancel/',{})
        self.assertEqual(response.status_code,200)
        booking.refresh_from_db()
        self.assertEqual(booking.status,'confirmed')
        self.assertEqual(booking.cancellation_status,'requested')
