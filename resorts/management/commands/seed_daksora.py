import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from resorts.models import State, District, TouristPlace, Resort, RoomType
from resorts.catalog import REGIONS, PLACES

class Command(BaseCommand):
    help='Add the seven regions and starter attractions without overwriting edited content. Optional --demo adds clearly marked sample stays.'
    def add_arguments(self,parser):
        parser.add_argument('--demo',action='store_true')
    def handle(self,*args,**options):
        path=Path(settings.BASE_DIR)/'photo_credits.json'
        credits={p['slug']:p for p in json.loads(path.read_text()) if 'path' in p} if path.exists() else {}
        states={}
        for data in REGIONS:
            values=dict(data)
            photo=credits.get(data['slug'],{})
            values.update(hero_image_url=photo.get('path',''),image_credit=photo.get('credit',''),image_source=photo.get('source',''))
            state,created=State.objects.get_or_create(slug=data['slug'],defaults=values)
            if not created and not state.description:
                for k,v in values.items():setattr(state,k,v)
                state.save()
            states[state.slug]=state
        # All destinations in the original supplied archive were in Kerala.
        District.objects.filter(state__isnull=True).update(state=states['kerala'])
        for data in PLACES:
            values=dict(data);slug=values.pop('state');values['state']=states[slug]
            photo=credits.get(slug,{})
            values.update(image_url=photo.get('path',''),image_credit=photo.get('credit',''),image_source=photo.get('source',''))
            values.setdefault('ticket_source',values['official_url'])
            values.setdefault('ticket_notes','Current entry charges have not been verified. Check the official source; a missing price does not mean free entry.')
            values.setdefault('opening_hours','Check the official visitor information before travelling.')
            TouristPlace.objects.get_or_create(slug=values['slug'],defaults=values)
            District.objects.get_or_create(name=data['city'],state=states[slug])
        if options['demo']:
            for i,region in enumerate(REGIONS):
                district=District.objects.filter(state=states[region['slug']]).first()
                for j,(kind,label) in enumerate(Resort.STAY_TYPES):
                    stay,_=Resort.objects.get_or_create(slug=f"demo-{region['slug']}-{kind}",defaults={
                        'name':f"{region['name']} {label.split(' / ')[0]} — sample",'district':district,'stay_type':kind,'is_demo':True,
                        'description':'Sample listing to preview Daksora. This is not a real property, partner, verified rate or availability. The photograph shows the destination, not accommodation.',
                        'short_description':'Sample property layout. Destination photograph; bookings disabled.',
                        'address':region['name'],'phone':'','email':'','rating':0,'total_reviews':0,
                        'image_url':states[region['slug']].hero_image_url,
                    })
                    RoomType.objects.get_or_create(resort=stay,name='Sample room',defaults={'description':'Demonstration rate only.',
                        'price_per_night':2500+j*700,'max_adults':2,'max_children':1,'total_rooms':3})
        self.stdout.write(self.style.SUCCESS('Daksora catalog is ready. Existing records were preserved.'))
