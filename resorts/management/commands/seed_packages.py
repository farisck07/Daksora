from django.core.management.base import BaseCommand
from django.db import transaction
from resorts.models import State, TourGuide, TravelPackage, PackageDay, PackageStop
from resorts.package_catalog import PLANS, SOURCES


class Command(BaseCommand):
    help = 'Add seven eight-stop example routes and unassigned guide services. Existing package edits are preserved.'

    @transaction.atomic
    def handle(self, *args, **options):
        for row in PLANS:
            state = State.objects.filter(slug=row['state']).first()
            if not state:
                raise ValueError('Run seed_daksora before seed_packages.')
            rates = {k: row[k] for k in ['room_rate','vehicle_rate','meals_rate','entry_budget','parking_budget','service_fee']}
            package, created = TravelPackage.objects.get_or_create(slug=row['slug'], defaults={
                'state':state,'name':row['name'],'summary':row['summary'],'start_city':row['start_city'],
                'end_city':row['end_city'],'duration_days':len(row['days']),
                'pickup_details':f"Agreed airport, railway station or city hotel in {row['start_city']}.",
                'dropoff_details':f"Agreed airport, railway station or city hotel in {row['end_city']}.", **rates})
            if not created:
                continue
            guide = TourGuide.objects.create(state=state,name=f'{state.name} guide · to be assigned',
                description='Sample guide service for planning. A real guide, meeting time and availability are assigned only after an operator confirms your request.',
                languages=row['languages'],daily_rate=row['guide_rate'],is_demo=True)
            package.guides.add(guide)
            for n, (title,route,overnight,stops,note) in enumerate(row['days'],1):
                day = PackageDay.objects.create(package=package,day=n,title=title,route=route,overnight=overnight,description=note)
                for pos,name in enumerate(stops,1):
                    PackageStop.objects.create(day=day,position=pos,name=name,location=state.name,source_url=SOURCES[state.slug])
        self.stdout.write(self.style.SUCCESS('Packages and guide setup are ready. All seeded prices are illustrative estimates.'))
