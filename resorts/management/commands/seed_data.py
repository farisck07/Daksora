from django.core.management.base import BaseCommand
from resorts.models import District, Facility, Resort, RoomType


class Command(BaseCommand):
    help = 'Seed database with Kerala resort data'

    def handle(self, *args, **kwargs):
        self.stdout.write('Seeding data...')

        # Districts
        districts_data = [
            ('Alleppey (Alappuzha)', 'The Venice of the East, famous for backwaters and houseboats'),
            ('Munnar', 'Hill station with sprawling tea plantations and misty mountains'),
            ('Thekkady', 'Wildlife sanctuary and spice plantations'),
            ('Kovalam', 'Famous beach destination with crescent-shaped beaches'),
            ('Wayanad', 'Lush forests, waterfalls, and tribal culture'),
            ('Thrissur', 'Cultural capital of Kerala'),
            ('Kozhikode (Calicut)', 'Historic spice trade city on the Malabar coast'),
            ('Kannur', 'Land of looms and lores, Theyyam performances'),
        ]

        districts = {}

        for name, desc in districts_data:
            district, _ = District.objects.get_or_create(
                name=name,
                defaults={
                    'description': desc
                }
            )
            districts[name] = district

        # Facilities
        facilities_data = [
            ('WiFi', 'wifi'),
            ('Swimming Pool', 'pool'),
            ('Spa', 'spa'),
            ('Restaurant', 'restaurant'),
            ('Fitness Center', 'gym'),
            ('Parking', 'parking'),
            ('Air Conditioning', 'ac'),
            ('Bar/Lounge', 'bar'),
            ('Beach Access', 'beach'),
            ('Ayurveda Center', 'ayurveda'),
            ('Yoga Center', 'yoga'),
            ('Kids Club', 'kids'),
            ('Boating', 'boating'),
            ('Trekking', 'trekking'),
            ('Elephant Safari', 'elephant'),
            ('Houseboat', 'houseboat'),
            ('Fishing', 'fishing'),
        ]

        facility_objects = {}

        for name, icon in facilities_data:
            facility, _ = Facility.objects.get_or_create(
                name=name,
                defaults={
                    'icon': icon
                }
            )
            facility_objects[name] = facility

        # Resorts
        resorts_data = [
            {
                'name': 'Kumarakom Lake Resort',
                'slug': 'kumarakom-lake-resort',
                'district': 'Alleppey (Alappuzha)',
                'category': 'luxury',
                'description': 'Nestled on the banks of Vembanad Lake, Kumarakom Lake Resort is a luxury heritage property.',
                'short_description': 'Luxury heritage resort on Vembanad Lake.',
                'address': 'Kumarakom, Kerala',
                'phone': '+91-481-252-4900',
                'email': 'info@kumarakomlakeresort.com',
                'rating': 4.8,
                'is_featured': True,
                'image_url': 'https://images.unsplash.com/photo-1540541338287-41700207dee6?w=800',
                'facilities': ['WiFi', 'Swimming Pool', 'Spa', 'Restaurant'],
                'rooms': [
                    ('Deluxe Lake View Room', 'Lake View Room', 12000, 2, 1),
                    ('Premium Villa', 'Private Villa', 25000, 2, 2),
                ],
            },

            {
                'name': 'Tea Valley Resort Munnar',
                'slug': 'tea-valley-resort-munnar',
                'district': 'Munnar',
                'category': 'premium',
                'description': 'Beautiful tea garden resort in Munnar.',
                'short_description': 'Tea plantation mountain resort.',
                'address': 'Munnar, Kerala',
                'phone': '+91-485-230-1234',
                'email': 'info@teavalleyresort.com',
                'rating': 4.5,
                'is_featured': True,
                'image_url': 'https://images.unsplash.com/photo-1599661046289-e31897846e41?w=800',
                'facilities': ['WiFi', 'Restaurant', 'Trekking'],
                'rooms': [
                    ('Garden View Room', 'Tea garden view room', 5500, 2, 1),
                    ('Honeymoon Suite', 'Romantic Suite', 12000, 2, 0),
                ],
            },

            {
                'name': 'Vythiri Resort Wayanad',
                'slug': 'vythiri-resort-wayanad',
                'district': 'Wayanad',
                'category': 'eco',
                'description': 'Award-winning eco resort in forest.',
                'short_description': 'Eco luxury forest resort.',
                'address': 'Wayanad, Kerala',
                'phone': '+91-493-625-6366',
                'email': 'reservations@vythiriresort.com',
                'rating': 4.6,
                'is_featured': True,
                'image_url': 'https://images.unsplash.com/photo-1439066615861-d1af74d74000?w=800',
                'facilities': ['WiFi', 'Swimming Pool', 'Restaurant', 'Spa'],
                'rooms': [
                    ('Forest Cottage', 'Forest cottage', 7000, 2, 1),
                    ('Tree House', 'Tree house stay', 11000, 2, 1),
                ],
            },
        ]

        for data in resorts_data:

            district = districts.get(data['district'])

            if not district:
                continue

            resort, created = Resort.objects.get_or_create(
                slug=data['slug'],
                defaults={
                    'name': data['name'],
                    'district': district,
                    'category': data['category'],
                    'description': data['description'],
                    'short_description': data['short_description'],
                    'address': data['address'],
                    'phone': data['phone'],
                    'email': data['email'],
                    'rating': data['rating'],
                    'is_featured': data['is_featured'],
                    'is_active': True,
                    'image_url': data['image_url'],
                }
            )

            for facility_name in data['facilities']:

                if facility_name in facility_objects:
                    resort.facilities.add(
                        facility_objects[facility_name]
                    )

            for room_name, room_desc, room_price, adults, children in data['rooms']:

                RoomType.objects.get_or_create(
                    resort=resort,
                    name=room_name,
                    defaults={
                        'description': room_desc,
                        'price_per_night': room_price,
                        'max_adults': adults,
                        'max_children': children,
                    }
                )


        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully seeded {Resort.objects.count()} resorts!'
            )
        )