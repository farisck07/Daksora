import io
import re
from unittest.mock import patch
from django.test import TestCase, Client, override_settings
from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from PIL import Image
from .models import Profile, Notification

@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class AccountTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user('mira','mira@example.test','Old-pass_239!')
        self.other=User.objects.create_user('other','other@example.test','Old-pass_239!')
        self.p=Profile.objects.create(user=self.user,email_verified=True,phone_verified=True,phone='9876501234')
        self.client.force_login(self.user)
        self.api=APIClient();self.api.force_authenticate(self.user)

    def test_account_pages_render_and_require_sign_in(self):
        routes=['/dashboard/','/profile/','/edit-profile/','/settings/','/settings/theme/','/settings/notifications/','/settings/booking-alerts/','/settings/privacy/','/notifications/','/bookings/','/package-requests/','/change-password/','/verify-email-otp/','/verify-phone-otp/']
        for url in routes:
            self.assertEqual(self.client.get(url).status_code,200,url)
            self.assertEqual(Client().get(url).status_code,302,url)

    def test_profile_updates_validate_duplicates_and_clear_verification(self):
        response=self.api.post('/api/profile/',{'email':'OTHER@example.test'},format='json')
        self.assertEqual(response.status_code,400)
        response=self.api.post('/api/profile/',{'email':'new@example.test','phone':'9876500000','first_name':'Mira','home_city':'Kochi'},format='json')
        self.assertEqual(response.status_code,200,response.data)
        self.user.refresh_from_db();self.p.refresh_from_db()
        self.assertEqual(self.user.first_name,'Mira');self.assertFalse(self.p.email_verified);self.assertFalse(self.p.phone_verified)
        self.assertEqual(self.p.home_city,'Kochi')
        self.assertEqual(self.other.email,'other@example.test')

    def test_invalid_api_bodies_fail_cleanly(self):
        for route in ['/api/profile/','/api/account/preferences/','/api/notifications/']:
            self.assertEqual(self.api.post(route,[],format='json').status_code,400,route)
        self.assertEqual(self.api.post('/api/account/preferences/',{'booking_updates':'false'},format='json').status_code,400)
        self.assertEqual(self.api.post('/api/account/preferences/',{'theme_preference':'wrong'},format='json').status_code,400)

    def test_theme_persists_across_web_and_api(self):
        self.assertEqual(self.client.post('/settings/theme/',{'theme':'dark'}).status_code,302)
        self.assertEqual(self.api.get('/api/profile/').data['theme_preference'],'dark')
        self.assertContains(self.client.get('/settings/'),'data-theme-preference="dark"')
        self.api.post('/api/account/preferences/',{'theme_preference':'light'},format='json')
        self.assertContains(self.client.get('/settings/'),'data-theme-preference="light"')

    def test_notifications_owner_only_and_get_has_no_write(self):
        mine=Notification.objects.create(user=self.user,title='Mine',message='Private')
        other=Notification.objects.create(user=self.other,title='Other private',message='Private')
        self.client.get('/notifications/');mine.refresh_from_db();self.assertFalse(mine.is_read)
        self.assertEqual(self.client.get(f'/notifications/{mine.pk}/read/').status_code,405)
        self.assertEqual(self.client.post(f'/notifications/{other.pk}/read/').status_code,404)
        self.assertEqual(self.api.post('/api/notifications/',{'id':other.pk,'action':'read'},format='json').status_code,404)
        self.client.post(f'/notifications/{mine.pk}/read/',{'action':'read'});mine.refresh_from_db();self.assertTrue(mine.is_read)
        other.refresh_from_db();self.assertFalse(other.is_read)
        self.assertNotContains(self.client.get('/notifications/'),'Other private')

    def test_preference_filters_and_unread_counts_agree(self):
        Notification.objects.filter(user=self.user).delete()
        Notification.objects.create(user=self.user,title='Stay',message='Test',notification_type='booking')
        Notification.objects.create(user=self.user,title='Offer',message='Test',notification_type='offer')
        Notification.objects.create(user=self.user,title='Account',message='Test',notification_type='system')
        self.api.post('/api/account/preferences/',{'booking_updates':False,'offer_notifications':False},format='json')
        result=self.api.get('/api/notifications/').data
        self.assertEqual(result['unread_count'],1);self.assertEqual(result['notifications'][0]['title'],'Account')
        self.api.post('/api/notifications/',{'action':'read_all'},format='json')
        self.assertEqual(self.api.get('/api/account/dashboard/').data['unread'],0)

    def test_pagination_does_not_expose_other_accounts(self):
        Notification.objects.filter(user=self.user).delete()
        Notification.objects.bulk_create([Notification(user=self.user,title=f'Note {i}',message='test') for i in range(35)])
        Notification.objects.create(user=self.other,title='Other',message='Secret')
        result=self.api.get('/api/notifications/').data
        self.assertEqual(len(result['notifications']),30);self.assertTrue(result['has_next'])
        self.assertEqual(len(self.api.get('/api/notifications/?page=2').data['notifications']),5)

    def test_web_write_requires_csrf(self):
        client=Client(enforce_csrf_checks=True);client.force_login(self.user)
        self.assertEqual(client.post('/settings/theme/',{'theme':'dark'}).status_code,403)
        self.assertEqual(client.post('/notifications/read-all/').status_code,403)

    def test_avatar_rejects_non_images_and_normalizes_image(self):
        from .account_forms import AccountForm
        data={'username':'mira','email':'mira@example.test'}
        bad=AccountForm(self.user,data,{'avatar':SimpleUploadedFile('bad.png',b'not an image',content_type='image/png')})
        self.assertFalse(bad.is_valid())
        out=io.BytesIO();Image.new('RGB',(1000,1000),'green').save(out,'PNG')
        good=AccountForm(self.user,data,{'avatar':SimpleUploadedFile('photo.png',out.getvalue(),content_type='image/png')})
        self.assertTrue(good.is_valid(),good.errors)
        converted=Image.open(good.cleaned_data['avatar']);self.assertEqual(converted.format,'JPEG');self.assertEqual(converted.size,(640,640))

    def test_password_change_hashes_pending_password_and_updates_session(self):
        new_password='Fresh-pass_749!'
        self.client.post('/change-password/',{'action':'send_otp','old_password':'Old-pass_239!','new_password1':new_password,'new_password2':new_password})
        pending=self.client.session['daksora_password_change']
        self.assertNotIn(new_password,str(pending));self.assertNotIn('Old-pass_239!',str(pending))
        code=re.search(r'code is (\d{6})',mail.outbox[-1].body).group(1)
        self.assertEqual(self.client.post('/change-password/',{'action':'verify_otp','otp':code}).status_code,302)
        self.user.refresh_from_db();self.assertTrue(self.user.check_password(new_password))
        self.assertEqual(self.client.get('/settings/').status_code,200)
        self.assertNotIn('daksora_password_change',self.client.session)

    def test_password_code_expires_and_wrong_attempts_are_limited(self):
        self.client.post('/change-password/',{'action':'send_otp','old_password':'Old-pass_239!','new_password1':'Fresh-pass_749!','new_password2':'Fresh-pass_749!'})
        for _ in range(5):self.client.post('/change-password/',{'action':'verify_otp','otp':'incorrect'})
        self.assertNotIn('daksora_password_change',self.client.session)
        self.user.refresh_from_db();self.assertTrue(self.user.check_password('Old-pass_239!'))
        self.client.post('/change-password/',{'action':'send_otp','old_password':'Old-pass_239!','new_password1':'Fresh-pass_749!','new_password2':'Fresh-pass_749!'})
        session=self.client.session;pending=session['daksora_password_change'];pending['expires']=0;session['daksora_password_change']=pending;session.save()
        self.client.get('/change-password/');self.assertNotIn('daksora_password_change',self.client.session)

    def test_mail_failure_is_a_recoverable_error(self):
        with patch('django.core.mail.send_mail',side_effect=RuntimeError('Mail unavailable')):
            response=self.client.post('/change-password/',{'action':'send_otp','old_password':'Old-pass_239!','new_password1':'Fresh-pass_749!','new_password2':'Fresh-pass_749!'})
        self.assertContains(response,'We could not send the code')
        self.assertNotIn('daksora_password_change',self.client.session)

    def test_booking_notifications_follow_real_changes_only(self):
        from datetime import timedelta
        from django.utils import timezone
        from .models import State, District, Resort, RoomType, Booking
        state=State.objects.create(name='Test state',slug='test-state',tagline='Test')
        district=District.objects.create(name='Test district',state=state)
        resort=Resort.objects.create(name='Test stay',slug='test-stay-account',district=district,description='Test',short_description='Test',address='Test')
        room=RoomType.objects.create(resort=resort,name='Test room',price_per_night=1000)
        booking=Booking.objects.create(user=self.user,resort=resort,room_type=room,check_in=timezone.localdate()+timedelta(days=3),check_out=timezone.localdate()+timedelta(days=4),total_price=1000)
        count=Notification.objects.filter(user=self.user).count()
        booking.special_requests='Arrival at noon';booking.save()
        self.assertEqual(Notification.objects.filter(user=self.user).count(),count)
        booking.status='confirmed';booking.payment_status='paid';booking.save()
        self.assertEqual(Notification.objects.filter(user=self.user).count(),count+2)
        self.assertTrue(Notification.objects.filter(user=self.user,notification_type='payment').exists())
        booking.cancellation_status='requested';booking.save()
        self.assertTrue(Notification.objects.filter(user=self.user,title='Cancellation requested').exists())
