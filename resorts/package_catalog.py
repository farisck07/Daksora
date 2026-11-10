"""Starter routes. All prices below are illustrative assumptions, not operator offers."""
SOURCES = {
    'kerala': 'https://www.keralatourism.org/popular-destination/',
    'tamil-nadu': 'https://www.tamilnadutourism.tn.gov.in/',
    'karnataka': 'https://karnatakatourism.org/en/experiences/tour-packages-2',
    'andhra-pradesh': 'https://visakhapatnam.ap.gov.in/tourist-packages/',
    'telangana': 'https://tourism.telangana.gov.in/experience/heritage',
    'goa': 'https://goa-tourism.com/panoramic-view/',
    'puducherry': 'https://puducherry-dt.gov.in/tourist-places/',
}

# Day tuple: title, route, overnight location, stop names, travel/visit note.
PLANS = [
    {
        'state':'kerala','name':'Kerala · Hills to Backwaters','slug':'kerala-hills-backwaters',
        'summary':'A seven-day journey through old Kochi, waterfalls, tea country and backwaters. Eight memorable stops, with time between them.',
        'start_city':'Kochi','end_city':'Kochi','languages':'English, Malayalam, Hindi',
        'room_rate':2800,'vehicle_rate':4000,'meals_rate':650,'entry_budget':2000,'parking_budget':2000,'service_fee':700,'guide_rate':1800,
        'days':[
            ('Arrive in Kochi','Kochi pickup → Fort Kochi → Mattancherry','Kochi',['Fort Kochi','Mattancherry Palace'],'Meet at Kochi airport, railway station or a city hotel. Leave time to explore the old quarters.'),
            ('The waterfall road','Kochi → Athirappilly → Munnar','Munnar',['Athirappilly Waterfalls'],'Start early for a longer transfer into the hills. Waterfall access depends on weather and local restrictions.'),
            ('Tea country','Munnar local sightseeing','Munnar',['Munnar tea landscapes'],'A slower day among tea landscapes and viewpoints. Private factory visits are subject to permission.'),
            ('Mountain morning','Munnar → Eravikulam → Thekkady','Thekkady',['Eravikulam National Park'],'Reserve a park visit if open; seasonal closures apply. Continue to Thekkady afterward.'),
            ('The Periyar landscape','Thekkady → Periyar → Kumarakom','Kumarakom',['Periyar, Thekkady'],'A morning visit before the backwater transfer. Boating is subject to permits, seats and weather.'),
            ('Backwater villages','Kumarakom local sightseeing','Kumarakom',['Kumarakom backwaters'],'Explore the lakeside at an easy pace. The package uses hotel nights; a private overnight houseboat is an optional extra.'),
            ('Alappuzha and home','Kumarakom → Alappuzha → Kochi drop-off','',['Alappuzha backwaters'],'Finish with Alappuzha, then transfer to Kochi. Arrange a late departure after confirming road conditions.'),
        ]
    },
    {
        'state':'tamil-nadu','name':'Tamil Nadu · Temples & Coast','slug':'tamil-nadu-temples-coast',
        'summary':'Nine days and eight destinations, from Chennai and the Pallava coast to temple towns and Rameswaram, ending in Madurai.',
        'start_city':'Chennai','end_city':'Madurai','languages':'English, Tamil, Hindi',
        'room_rate':2600,'vehicle_rate':4200,'meals_rate':650,'entry_budget':1800,'parking_budget':2800,'service_fee':800,'guide_rate':1800,
        'days':[
            ('Chennai arrival','Chennai pickup → Marina Beach','Chennai',['Marina Beach'],'Meet at Chennai airport, railway station or a city hotel; enjoy a relaxed waterfront visit.'),
            ('A temple-town day','Chennai → Kanchipuram','Kanchipuram',['Kanchipuram'],'Explore the temple town. Religious-site entry rules and dress requirements apply.'),
            ('The Pallava coast','Kanchipuram → Mamallapuram','Mamallapuram',['Mamallapuram monuments'],'A day for the coastal monuments; entry tickets are covered by an estimated allowance.'),
            ('South to Chidambaram','Mamallapuram → Chidambaram','Chidambaram',['Chidambaram'],'Travel south with a town and temple visit arranged around local opening hours.'),
            ('Thanjavur heritage','Chidambaram → Thanjavur','Thanjavur',['Thanjavur Brihadisvara Temple'],'Explore Thanjavur with time for its architectural heritage.'),
            ('The river city','Thanjavur → Tiruchirappalli','Tiruchirappalli',['Srirangam, Tiruchirappalli'],'Visit Srirangam and allow time for rest; some areas restrict visitor access.'),
            ('Madurai stories','Tiruchirappalli → Madurai','Madurai',['Madurai Meenakshi Temple'],'Arrive in Madurai and explore the temple neighbourhood; access rules apply.'),
            ('Rameswaram','Madurai → Rameswaram','Rameswaram',['Rameswaram'],'A full day for the island destination with an overnight stay.'),
            ('Return to Madurai','Rameswaram → Madurai drop-off','',[],'Dedicated return-transfer day. Confirm the airport or railway departure time before booking.'),
        ]
    },
    {
        'state':'karnataka','name':'Karnataka · Palaces & Coffee Country','slug':'karnataka-palaces-coorg',
        'summary':'Seven days linking Bengaluru, Mysuru and Coorg. Eight stops bring together gardens, palace architecture and hill-country scenery.',
        'start_city':'Bengaluru','end_city':'Bengaluru','languages':'English, Kannada, Hindi',
        'room_rate':2900,'vehicle_rate':4300,'meals_rate':700,'entry_budget':1700,'parking_budget':2400,'service_fee':700,'guide_rate':1900,
        'days':[
            ('Bengaluru arrival','Bengaluru pickup → Lalbagh','Bengaluru',['Lalbagh Botanical Garden'],'Meet at the airport, railway station or city hotel. Explore the gardens after arrival.'),
            ('On the road to Mysuru','Bengaluru → Srirangapatna → Mysuru','Mysuru',['Srirangapatna'],'Break the transfer with a heritage stop at Srirangapatna.'),
            ('Mysuru in detail','Mysuru Palace → Chamundi Hill','Mysuru',['Mysuru Palace','Chamundi Hill'],'A full day in and around Mysuru; verify palace opening times for your date.'),
            ('Into Coorg','Mysuru → Bylakuppe → Nisargadhama → Madikeri','Madikeri',['Namdroling Monastery','Kaveri Nisargadhama'],'Visit the monastery and riverside island before continuing to Madikeri.'),
            ('Waterfall morning','Madikeri → Abbey Falls → Madikeri','Madikeri',['Abbey Falls'],'Visit the waterfall viewpoint; access can change in heavy rain.'),
            ('A slower Coorg day','Madikeri local sightseeing','Madikeri',["Raja’s Seat"],'An easy-paced day in Madikeri. Private coffee-estate activities are optional extras.'),
            ('Bengaluru return','Madikeri → Bengaluru drop-off','',[],'Reserve this day for the return drive and confirm a suitably late onward departure.'),
        ]
    },
    {
        'state':'andhra-pradesh','name':'Andhra Pradesh · Coast & Araku','slug':'andhra-coast-araku',
        'summary':'Six days around Visakhapatnam and Araku, pairing eight coastal, cultural and hill-country stops in one road journey.',
        'start_city':'Visakhapatnam','end_city':'Visakhapatnam','languages':'English, Telugu, Hindi',
        'room_rate':2500,'vehicle_rate':3900,'meals_rate':600,'entry_budget':1700,'parking_budget':2000,'service_fee':600,'guide_rate':1700,
        'days':[
            ('Meet the coast','Visakhapatnam pickup → RK Beach','Visakhapatnam',['RK Beach','INS Kursura Submarine Museum'],'Begin with the waterfront and museum, subject to museum opening hours.'),
            ('Hills above the sea','Visakhapatnam → Kailasagiri → Rushikonda','Visakhapatnam',['Kailasagiri','Rushikonda Beach'],'Explore the hilltop and coast. Optional watersports are outside this budget.'),
            ('A cultural morning','Visakhapatnam → Simhachalam → Visakhapatnam','Visakhapatnam',['Simhachalam Temple'],'A temple visit followed by a relaxed afternoon. Religious-site entry rules apply.'),
            ('The Araku road','Visakhapatnam → Borra Caves → Araku','Araku',['Borra Caves'],'Drive into the hills with a cave visit en route. Wear suitable walking footwear.'),
            ('Araku day','Araku local sightseeing','Araku',['Araku Valley','Araku Tribal Museum'],'Explore the valley and museum at an easy pace.'),
            ('Return to Visakhapatnam','Araku → Visakhapatnam drop-off','',[],'Allow the day for the return road journey. Train travel is not included.'),
        ]
    },
    {
        'state':'telangana','name':'Telangana · Deccan Heritage Trail','slug':'telangana-deccan-heritage',
        'summary':'Six days, eight stops: Hyderabad’s old city and monuments, followed by the heritage landscapes of Warangal and Ramappa.',
        'start_city':'Hyderabad','end_city':'Hyderabad','languages':'English, Telugu, Hindi',
        'room_rate':2700,'vehicle_rate':4100,'meals_rate':650,'entry_budget':1800,'parking_budget':2000,'service_fee':650,'guide_rate':1800,
        'days':[
            ('Old Hyderabad','Hyderabad pickup → Old City','Hyderabad',['Charminar','Salar Jung Museum'],'Arrive early enough for museum hours; rearrange the visits around weekly closures.'),
            ('Fort and tombs','Hyderabad → Golconda → Qutb Shahi Tombs','Hyderabad',['Golconda Fort','Qutb Shahi Tombs'],'A heritage day with walking; allow time for breaks.'),
            ('By the lake','Hyderabad → Hussain Sagar','Hyderabad',['Hussain Sagar'],'Explore the lakefront. Private cruises and extra activities are optional.'),
            ('Warangal heritage','Hyderabad → Warangal → Hanamkonda','Warangal',['Warangal Fort','Thousand Pillar Temple'],'Continue to the heritage city and stay overnight.'),
            ('Ramappa','Warangal → Palampet → Warangal','Warangal',['Ramappa Temple'],'A day trip to Ramappa, with timing agreed with the guide.'),
            ('Hyderabad return','Warangal → Hyderabad drop-off','',[],'Return to Hyderabad airport, railway station or city hotel.'),
        ]
    },
    {
        'state':'goa','name':'Goa · Coast, Forts & Old Towns','slug':'goa-coast-old-towns',
        'summary':'Five days and eight stops across Goa’s old quarters, churches, forts and beaches. Start and finish at Dabolim or Panaji.',
        'start_city':'Dabolim / Panaji','end_city':'Dabolim / Panaji','languages':'English, Konkani, Hindi',
        'room_rate':3300,'vehicle_rate':4200,'meals_rate':750,'entry_budget':1300,'parking_budget':1800,'service_fee':650,'guide_rate':2000,
        'days':[
            ('Panaji arrival','Dabolim / Panaji pickup → Fontainhas → Dona Paula','Panaji',['Fontainhas','Dona Paula'],'Explore the lanes and waterfront. Mopa airport transfers require a separate quote.'),
            ('Old Goa','Panaji → Old Goa → Panaji','Panaji',['Basilica of Bom Jesus'],'Visit Old Goa with respect for church services and visitor rules.'),
            ('North-coast landmarks','Panaji → Aguada → Calangute','North Goa',['Fort Aguada','Calangute Beach'],'Pair the fort with the coast. Swimming and watersports depend on local safety advice.'),
            ('Anjuna and Chapora','North Goa → Anjuna → Chapora','North Goa',['Anjuna Beach','Chapora Fort'],'An easy coastal day, with time to walk up to the fort.'),
            ('South coast and departure','North Goa → Colva → Dabolim / Panaji drop-off','',['Colva Beach'],'Finish on the south coast and continue to the agreed drop-off.'),
        ]
    },
    {
        'state':'puducherry','name':'Puducherry · Seaside & French Quarter','slug':'puducherry-seaside-quarter',
        'summary':'Four relaxed days with eight stops in Puducherry: coastal walks, old streets, gardens, places of worship and the Chunnambar backwaters.',
        'start_city':'Puducherry','end_city':'Puducherry','languages':'English, Tamil, Hindi',
        'room_rate':2900,'vehicle_rate':3500,'meals_rate':650,'entry_budget':1400,'parking_budget':1000,'service_fee':500,'guide_rate':1700,
        'days':[
            ('Seaside arrival','Puducherry pickup → Promenade → White Town','Puducherry',['Promenade Beach','White Town'],'Meet in Puducherry; Chennai transfers are not included.'),
            ('Spiritual neighbourhoods','Puducherry town walk','Puducherry',['Sri Aurobindo Ashram','Manakula Vinayagar Temple'],'Plan around visitor hours; observe photography and quiet-area restrictions.'),
            ('Gardens and architecture','Botanical Garden → Sacred Heart Basilica','Puducherry',['Botanical Garden','Sacred Heart Basilica'],'Visit the gardens and basilica, allowing for services and local opening times.'),
            ('Backwaters and farewell','Puducherry → Chunnambar → Paradise Beach → drop-off','',['Chunnambar Boat House','Paradise Beach'],'Boat access depends on weather and operations. Return to Puducherry for departure.'),
        ]
    },
]
