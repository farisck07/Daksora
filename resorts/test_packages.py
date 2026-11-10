from datetime import timedelta
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient
from .models import TravelPackage, TourGuide, PackageEnquiry
from . import package_service as service


class PackageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_daksora',verbosity=0)
        call_command('seed_packages',verbosity=0)
        cls.user=User.objects.create_user('package-user',password='Package-test-only-94')
        cls.other=User.objects.create_user('another-user',password='Another-test-only-77')
        cls.package=service.catalog().get(state__slug='kerala')

    def client_data(self,**changes):
        data={**service.default_input(self.package),'package':self.package.slug,'start_date':str(timezone.localdate()+timedelta(days=14))}
        data.update(changes)
        return data

    def api(self):
        client=APIClient()
        client.force_authenticate(self.user)
        return client

    def test_seven_complete_eight_stop_routes_and_pages(self):
        self.assertEqual(TravelPackage.objects.count(),7)
        for package in service.catalog():
            self.assertEqual(package.stop_count,8,package.slug)
            self.assertEqual([d.day for d in package.days.all()],list(range(1,package.duration_days+1)))
            for path in [f'/packages/?state={package.state.slug}',f'/packages/{package.slug}/',f'/guides/?state={package.state.slug}']:
                response=self.client.get(path)
                self.assertEqual(response.status_code,200,path)
        self.assertEqual(self.client.get('/packages/?state=all').status_code,200)

    def test_manual_kerala_total_and_guide_day_difference(self):
        # 2 travellers: 28,000 vehicle + 16,800 rooms + 9,100 meals + 4,000 entries
        # + 2,000 tolls + 12,600 guide + 1,400 service = 73,900; buffer 7,390.
        quote=service.estimate(self.package,self.client_data())
        self.assertEqual(quote['total'],'81290.00')
        self.assertEqual(quote['per_person'],'40645.00')
        partial=service.estimate(self.package,self.client_data(guided_days=[1,3,5]))
        self.assertEqual(Decimal(quote['total'])-Decimal(partial['total']),Decimal('7920.00'))
        selfguided=service.estimate(self.package,self.client_data(guide=''))
        self.assertEqual(selfguided['guided_days'],[])
        self.assertEqual(selfguided['total'],'67430.00')

    def test_group_room_and_vehicle_rounding(self):
        quote=service.estimate(self.package,self.client_data(travellers=5))
        self.assertEqual(quote['rooms'],3)
        self.assertEqual(quote['vehicles'],2)
        self.assertEqual(quote['total'],service.money(sum(Decimal(r['amount']) for r in quote['rows'])))

    def test_rejects_cross_state_inactive_guide_and_invalid_values(self):
        other=TourGuide.objects.exclude(state=self.package.state).first()
        self.package.guides.add(other)
        for change in [{'guide':other.pk},{'travellers':0},{'travellers':13},{'travellers':2.5},{'travellers':True},
                       {'guided_days':[0]},{'guided_days':[8]},{'guided_days':[]},{'guided_days':'abc'},
                       {'language':'not-offered'},{'guide':'bad'}]:
            with self.assertRaises(service.PackageError,msg=str(change)):
                service.estimate(self.package,self.client_data(**change))
        own=self.package.guides.filter(state=self.package.state).first()
        own.is_active=False;own.save()
        fresh=service.catalog().get(pk=self.package.pk)
        with self.assertRaises(service.PackageError):service.estimate(fresh,self.client_data(guide=own.pk))

    def test_api_quote_and_private_saved_snapshot(self):
        c=self.api()
        data=self.client_data(total='1',payment_status='paid',status='confirmed')
        response=c.post(f'/api/packages/{self.package.slug}/estimate/',data,format='json')
        self.assertEqual(response.status_code,200,response.data)
        response=c.post('/api/package-requests/',data,format='json')
        self.assertEqual(response.status_code,201,response.data)
        saved=PackageEnquiry.objects.get()
        self.assertEqual(saved.status,'requested')
        self.assertEqual(saved.estimate['total'],'81290.00')
        self.assertEqual(saved.estimate['end_date'],str(saved.start_date+timedelta(days=6)))
        self.package.room_rate=1;self.package.save()
        saved.refresh_from_db()
        self.assertEqual(saved.estimate['total'],'81290.00')
        c.force_authenticate(self.other)
        self.assertEqual(c.get('/api/package-requests/').data['requests'],[])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(f'/package-requests/{saved.pk}/').status_code,404)
        self.assertEqual(APIClient().post('/api/package-requests/',data,format='json').status_code,401)

    def test_request_dates_and_input_validation(self):
        for change in [{'start_date':'bad'},{'start_date':'2020-01-01'},{'notes':'x'*2001}]:
            response=self.api().post('/api/package-requests/',self.client_data(**change),format='json')
            self.assertEqual(response.status_code,400,response.data)
        self.assertEqual(PackageEnquiry.objects.count(),0)

    def test_web_request_and_empty_self_guided_input(self):
        self.client.force_login(self.user)
        response=self.client.post(f'/packages/{self.package.slug}/',self.client_data(guide='',guided_days=[]))
        self.assertEqual(response.status_code,302)
        self.assertContains(self.client.get(response.url),'Self-guided')
        self.assertContains(self.client.get(response.url),'Payment after provider approval')
        self.assertContains(self.client.get(response.url),'Pay 10% Advance')
        self.assertContains(self.client.get(response.url),'Pay Full Amount')
        self.assertContains(self.client.get('/package-requests/'),'Awaiting provider approval')
        bad=self.client.get(f'/packages/{self.package.slug}/',{'travellers':'oops'})
        self.assertEqual(bad.status_code,400)

    def test_seed_preserves_edited_rates_and_guides(self):
        self.package.room_rate=1234;self.package.save()
        count=TourGuide.objects.count()
        call_command('seed_packages',verbosity=0)
        self.package.refresh_from_db()
        self.assertEqual(self.package.room_rate,1234)
        self.assertEqual(TourGuide.objects.count(),count)

    def test_public_guide_data_hides_contact_and_filters_state(self):
        guide=self.package.guides.filter(state=self.package.state).first()
        guide.phone='private-internal-contact';guide.save()
        response=APIClient().get('/api/guides/?state=kerala')
        self.assertEqual(len(response.data['guides']),1)
        self.assertNotIn('phone',response.data['guides'][0])
        self.assertEqual(len(APIClient().get('/api/packages/?state=goa').data['packages']),1)
