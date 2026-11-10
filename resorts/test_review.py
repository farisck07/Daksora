"""Regressions found while reviewing the 10 November source package."""
import re
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import Booking, District, OTPVerification, Profile, Resort, Review, RoomType


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class ReviewRegressionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('review-user', 'review@example.test', 'Test-only-pass-867!')
        cls.other = User.objects.create_user('review-other', 'other@example.test', 'Test-only-pass-868!')
        cls.district = District.objects.create(name='Review district')
        cls.stay = Resort.objects.create(name='Review stay', slug='review-stay', district=cls.district, manager=cls.user)
        cls.room = RoomType.objects.create(resort=cls.stay, name='Review room', price_per_night='1250.75', total_rooms=2)

    def setUp(self):
        self.client.force_login(self.user)
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.api.raise_request_exception = False

    def booking_data(self, **changes):
        today = timezone.localdate()
        data = {'resort_id': self.stay.pk, 'room_type_id': self.room.pk,
                'check_in': str(today + timedelta(days=2)), 'check_out': str(today + timedelta(days=3)),
                'adults': 1, 'children': 0}
        data.update(changes)
        return data

    def send_email_code(self):
        response = self.client.post('/send-email-otp/')
        self.assertEqual(response.status_code, 302)
        return re.search(r'\b\d{6}\b', mail.outbox[-1].body).group()

    def test_api_rejects_non_object_json(self):
        public = APIClient()
        public.raise_request_exception = False
        for url in ['/api/login/', '/api/register/']:
            for value in [[], ['x'], 'text', 5]:
                with self.subTest(url=url, value=value):
                    self.assertEqual(public.post(url, value, format='json').status_code, 400)
        for url in ['/api/select-state/', '/api/create-booking/', '/api/package-requests/', '/api/account/preferences/']:
            with self.subTest(url=url):
                self.assertEqual(self.api.post(url, ['x'], format='json').status_code, 400)

    def test_login_rejects_nested_credentials(self):
        client = APIClient()
        client.raise_request_exception = False
        for value in [[], {}, True, 123]:
            with self.subTest(value=value):
                self.assertEqual(client.post('/api/login/', {'username': self.user.username, 'password': value}, format='json').status_code, 400)

    def test_registration_requires_text_fields(self):
        client = APIClient()
        self.assertEqual(client.post('/api/register/', {'username': ['unexpected'], 'email': 'new@example.test', 'password': 'Safe-test-pass-923!'}, format='json').status_code, 400)
        self.assertFalse(User.objects.filter(email='new@example.test').exists())

    def test_theme_rejects_nested_value(self):
        for value in [[], {}, True]:
            with self.subTest(value=value):
                self.assertEqual(self.api.post('/api/account/preferences/', {'theme_preference': value}, format='json').status_code, 400)

    def test_booking_rejects_fractional_boolean_and_oversized_ids(self):
        for change in [{'adults': 1.5}, {'adults': True}, {'children': False}, {'room_type_id': self.room.pk + .9}, {'room_type_id': 10**100}]:
            with self.subTest(change=change):
                self.assertEqual(self.api.post('/api/create-booking/', self.booking_data(**change), format='json').status_code, 400)
        self.assertFalse(Booking.objects.exists())

    def test_review_rejects_invalid_ratings(self):
        self.client.raise_request_exception = False
        for rating in ['bad', '0', '6', '-1', '1.5']:
            with self.subTest(rating=rating):
                response = self.client.post('/resorts/review-stay/review/', {'rating': rating, 'title': 'Title', 'comment': 'Comment'})
                self.assertLess(response.status_code, 500)
                self.assertFalse(Review.objects.exists())

    def test_review_update_preserves_single_review_and_rating(self):
        for rating in [2, 4]:
            self.client.post('/resorts/review-stay/review/', {'rating': rating, 'title': 'Title', 'comment': 'Comment'})
        self.assertEqual(Review.objects.count(), 1)
        self.stay.refresh_from_db()
        self.assertEqual(self.stay.rating, Decimal('4'))
        self.assertEqual(self.stay.total_reviews, 1)

    def test_review_rejects_oversized_title(self):
        self.client.post('/resorts/review-stay/review/', {'rating': 5, 'title': 'x' * 201, 'comment': 'Comment'})
        self.assertFalse(Review.objects.exists())

    def test_room_update_rejects_invalid_values_without_partial_save(self):
        for changes in [{'price_per_night': '-2'}, {'price_per_night': 'NaN'}, {'total_rooms': '-1'}, {'total_rooms': '1.5'}, {'is_available': 'invalid'}]:
            data = {'price_per_night': '1250.75', 'total_rooms': 2, 'is_available': 'true', **changes}
            self.client.post(f'/manager/rooms/{self.room.pk}/update/', data)
            self.room.refresh_from_db()
            self.assertEqual(self.room.price_per_night, Decimal('1250.75'))
            self.assertEqual(self.room.total_rooms, 2)
            self.assertTrue(self.room.is_available)

    def test_manager_cannot_change_another_owners_room(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(f'/manager/rooms/{self.room.pk}/update/', {'price_per_night': 1, 'total_rooms': 50, 'is_available': 'true'}).status_code, 404)

    def test_room_creation_validates_input_and_saves_description(self):
        self.client.raise_request_exception = False
        bad = {'resort': 'bad', 'name': 'New room', 'price_per_night': -5, 'total_rooms': -1}
        self.assertEqual(self.client.post('/manager/rooms/add/', bad).status_code, 400)
        self.assertEqual(RoomType.objects.count(), 1)
        response = self.client.post('/manager/rooms/add/', {'resort': self.stay.pk, 'name': 'New room', 'description': 'A saved description', 'price_per_night': '1200.25', 'total_rooms': 3})
        self.assertEqual(response.status_code, 302)
        room = RoomType.objects.get(name='New room')
        self.assertEqual(room.description, 'A saved description')
        self.assertEqual(room.price_per_night, Decimal('1200.25'))

    def test_manager_form_preserves_paise(self):
        self.assertContains(self.client.get('/manager/bookings/'), 'value="1250.75"')

    def test_web_registration_rejects_duplicate_email(self):
        self.client.logout()
        self.client.post('/register/', {'username': 'duplicate-email', 'email': self.user.email.upper(), 'password1': 'Safe-test-pass-926!', 'password2': 'Safe-test-pass-926!'})
        self.assertFalse(User.objects.filter(username='duplicate-email').exists())

    def test_otp_send_requires_post_and_csrf(self):
        for url in ['/send-email-otp/', '/send-phone-otp/']:
            self.assertEqual(self.client.get(url).status_code, 405)
            secure = Client(enforce_csrf_checks=True)
            secure.force_login(self.user)
            self.assertEqual(secure.post(url).status_code, 403)
        self.assertFalse(OTPVerification.objects.exists())

    def test_email_otp_is_hashed_and_single_use(self):
        code = self.send_email_code()
        record = OTPVerification.objects.get(user=self.user, is_used=False)
        self.assertNotEqual(record.otp, code)
        self.client.post('/verify-email-otp/', {'otp': code})
        self.assertTrue(Profile.objects.get(user=self.user).email_verified)
        record.refresh_from_db()
        self.assertTrue(record.is_used)
        Profile.objects.filter(user=self.user).update(email_verified=False)
        self.client.post('/verify-email-otp/', {'otp': code})
        self.assertFalse(Profile.objects.get(user=self.user).email_verified)

    def test_email_otp_cannot_verify_changed_destination(self):
        code = self.send_email_code()
        User.objects.filter(pk=self.user.pk).update(email='changed@example.test')
        self.client.post('/verify-email-otp/', {'otp': code})
        self.assertFalse(Profile.objects.get(user=self.user).email_verified)

    def test_email_otp_expires_and_locks_after_three_attempts(self):
        code = self.send_email_code()
        for _ in range(3):
            self.client.post('/verify-email-otp/', {'otp': 'invalid'})
        self.client.post('/verify-email-otp/', {'otp': code})
        self.assertFalse(Profile.objects.get(user=self.user).email_verified)
        OTPVerification.objects.filter(user=self.user).update(created_at=timezone.now() - timedelta(minutes=11))
        code = self.send_email_code()
        OTPVerification.objects.filter(user=self.user).update(created_at=timezone.now() - timedelta(minutes=11))
        self.client.post('/verify-email-otp/', {'otp': code})
        self.assertFalse(Profile.objects.get(user=self.user).email_verified)

    def test_email_failure_is_recoverable_and_invalidates_code(self):
        self.client.raise_request_exception = False
        with patch('resorts.views.send_mail', side_effect=OSError('Provider unavailable')):
            self.assertEqual(self.client.post('/send-email-otp/').status_code, 302)
        self.assertFalse(OTPVerification.objects.filter(is_used=False).exists())

    def test_otp_resend_cooldown(self):
        self.send_email_code()
        self.client.post('/send-email-otp/')
        self.assertEqual(len(mail.outbox), 1)

    def test_profile_change_invalidates_pending_verification(self):
        self.send_email_code()
        response = self.api.post('/api/profile/', {'email': 'new-address@example.test'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(OTPVerification.objects.filter(user=self.user, is_used=False).exists())

    def test_sms_failure_is_recoverable(self):
        Profile.objects.filter(user=self.user).update(country_code='+91', phone='9123456789')
        self.client.raise_request_exception = False
        with patch('resorts.views.send_sms_otp', side_effect=OSError('Provider unavailable')):
            self.assertEqual(self.client.post('/send-phone-otp/').status_code, 302)
        self.assertFalse(OTPVerification.objects.filter(is_used=False).exists())
