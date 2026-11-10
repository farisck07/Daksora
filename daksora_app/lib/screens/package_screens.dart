import 'finance_screens.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../destination_controller.dart';
import '../services/api_service.dart';
import 'daksora_screens.dart' show asMap, eyebrow, title, photo, failure, openLink;

String rupees(dynamic value) => '₹${double.tryParse('$value')?.toStringAsFixed(0) ?? value}';

class PackageCatalogScreen extends StatefulWidget {
  const PackageCatalogScreen({super.key});
  @override
  State<PackageCatalogScreen> createState() => _PackageCatalogScreenState();
}

class _PackageCatalogScreenState extends State<PackageCatalogScreen> {
  late Future<List<dynamic>> packages;
  @override
  void initState() { super.initState(); packages = load(); }
  Future<List<dynamic>> load() => ApiService.getPackages(context.read<DestinationController>().state?['slug'] ?? '');
  @override
  Widget build(BuildContext context) => FutureBuilder<List<dynamic>>(
    future: packages,
    builder: (context, snapshot) {
      if (snapshot.hasError) return failure(snapshot.error, () => setState(() => packages = load()));
      if (!snapshot.hasData) return const Center(child: CircularProgressIndicator());
      return RefreshIndicator(onRefresh: () async { setState(() => packages = load()); await packages; }, child: ListView(
        padding: const EdgeInsets.all(22), children: [
          eyebrow('A whole journey, thought through'), title('One state.\nEight discoveries.'),
          const SizedBox(height:16), const Text('Pick a route, set your group size and add your guide. See the cost from pickup to final drop-off.'),
          const SizedBox(height:18), Wrap(spacing:8, children:[
            OutlinedButton.icon(onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const GuideCatalogScreen())), icon:const Icon(Icons.person_pin_circle_outlined), label:const Text('Guide options')),
            OutlinedButton(onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const PackageRequestsScreen())), child:const Text('My package requests')),
          ]),
          const SizedBox(height:18), const Text('Planning estimates in INR · 2 travellers, twin sharing and a guide every day. Final rates and availability need operator confirmation.',style:TextStyle(fontSize:12)),
          const SizedBox(height:24),
          if (snapshot.data!.isEmpty) const Text('No packages are published for this destination yet.'),
          for (final raw in snapshot.data!) Builder(builder:(context) {
            final p=asMap(raw), quote=asMap(p['default_quote']);
            return Card(clipBehavior:Clip.antiAlias, margin:const EdgeInsets.only(bottom:24), child:InkWell(
              onTap:() => Navigator.push(context, MaterialPageRoute(builder:(_) => PackageDetailScreen(slug:p['slug']))),
              child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
                photo(p['photo_url']), Padding(padding:const EdgeInsets.all(20),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
                  eyebrow('${p['duration_days']} days · ${p['nights']} nights · ${p['stop_count']} stops'),
                  Text(p['name'],style:const TextStyle(fontSize:24,fontWeight:FontWeight.w600)), const SizedBox(height:10),
                  Text('${p['start_city']} → ${p['end_city']}'), const SizedBox(height:12), Text(p['summary']),
                  const Divider(height:28),Text('${rupees(quote['per_person'])} / person',style:const TextStyle(fontSize:23,fontWeight:FontWeight.w600)),
                  const Text('Estimated · 2 travellers'), const SizedBox(height:10),const Text('Plan this trip ↗'),
                ])),
              ]),
            ));
          }),
        ],
      ));
    },
  );
}

class GuideCatalogScreen extends StatefulWidget {
  const GuideCatalogScreen({super.key});
  @override
  State<GuideCatalogScreen> createState() => _GuideCatalogScreenState();
}
class _GuideCatalogScreenState extends State<GuideCatalogScreen> {
  late Future<List<dynamic>> guides;
  Future<List<dynamic>> load() => ApiService.getGuides(context.read<DestinationController>().state?['slug'] ?? '');
  @override
  void initState() { super.initState(); guides=load(); }
  @override
  Widget build(BuildContext context) => Scaffold(appBar:AppBar(title:const Text('Guide options')), body:FutureBuilder<List<dynamic>>(
    future:guides,builder:(context,snapshot) {
      if(snapshot.hasError) return failure(snapshot.error,()=>setState(()=>guides=load()));
      if(!snapshot.hasData) return const Center(child:CircularProgressIndicator());
      return ListView(padding:const EdgeInsets.all(24),children:[
        eyebrow('Local stories. A human connection.'),title('A guide for\nyour journey.'),const SizedBox(height:18),
        const Text('Set up your guide inside a package. Choose a language and the days you need. Sample services are unassigned; the operator confirms a real guide.'), const SizedBox(height:24),
        if(snapshot.data!.isEmpty) const Text('No guide options are published yet.'),
        for(final raw in snapshot.data!) Builder(builder:(context){final g=asMap(raw); return Card(child:Padding(padding:const EdgeInsets.all(22),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
          const Icon(Icons.person_pin_circle_outlined,size:42),const SizedBox(height:16),eyebrow(g['is_demo']==true?'Sample guide service':'Guide option'),
          Text(g['name'],style:const TextStyle(fontSize:23,fontWeight:FontWeight.w600)),const SizedBox(height:12),Text(g['description']),
          const SizedBox(height:14),Wrap(spacing:6,children:[for(final language in g['languages']) Chip(label:Text('$language'))]),
          Text('${rupees(g['daily_rate'])} / day / group',style:const TextStyle(fontSize:21,fontWeight:FontWeight.w600)),
          Text('Up to ${g['max_group_size']} travellers · availability on request'),
          const SizedBox(height:16),const Text('Choose this option from the guide setup in your package.'),
        ])));}),
      ]);
    },
  ));
}

class PackageDetailScreen extends StatefulWidget {
  final String slug;
  const PackageDetailScreen({super.key,required this.slug});
  @override
  State<PackageDetailScreen> createState()=>_PackageDetailScreenState();
}

class _PackageDetailScreenState extends State<PackageDetailScreen> {
  late Future<Map<String,dynamic>> detail;
  Map<String,dynamic>? quote;
  int section=0,travellers=2;
  int? guideId;
  Set<int> days={};
  String language='',error='';
  bool busy=false;
  DateTime? startDate;
  final notes=TextEditingController();
  Future<Map<String,dynamic>> load() async {
    final p=await ApiService.getPackage(widget.slug);
    final defaults=asMap(p['default_input']);
    travellers=defaults['travellers'];
    guideId=int.tryParse('${defaults['guide']}');
    days=(defaults['guided_days'] as List).map((v)=>(v as num).toInt()).toSet();
    language=defaults['language'];
    quote=asMap(p['default_quote']);
    return p;
  }
  @override
  void initState(){super.initState(); detail=load();}
  @override
  void dispose(){notes.dispose();super.dispose();}
  Map<String,dynamic> inputs()=>{'travellers':travellers,'guide':guideId,'guided_days':guideId==null?[]:(days.toList()..sort()),'language':language};
  void change(VoidCallback action)=>setState((){action();quote=null;error='';});
  Future<void> calculate() async {
    setState((){busy=true;error='';});
    try { final result=await ApiService.estimatePackage(widget.slug,inputs()); if(mounted)setState(()=>quote=result); }
    catch(e){if(mounted)setState(()=>error=e.toString());}
    finally{if(mounted)setState(()=>busy=false);}
  }
  Future<void> request() async {
    if(startDate==null){setState(()=>error='Choose a trip start date.');return;}
    setState((){busy=true;error='';});
    try {
      final result=await ApiService.requestPackage({...inputs(),'package':widget.slug,'start_date':startDate!.toIso8601String().split('T').first,'notes':notes.text.trim()});
      if(!mounted)return;
      await Navigator.push(context,MaterialPageRoute(builder:(_)=>PackageRequestDetailScreen(request:result)));
    }catch(e){if(mounted)setState(()=>error=e.toString());}
    finally{if(mounted)setState(()=>busy=false);}
  }
  @override
  Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Your travel package')),body:FutureBuilder<Map<String,dynamic>>(
    future:detail,builder:(context,snapshot){
      if(snapshot.hasError)return failure(snapshot.error,()=>setState(()=>detail=load()));
      if(!snapshot.hasData)return const Center(child:CircularProgressIndicator());
      final p=snapshot.data!, itinerary=(p['itinerary'] as List).map(asMap).toList(),guides=(p['guides'] as List).map(asMap).toList();
      final matches=guides.where((g)=>g['id']==guideId);
      final guide=matches.isEmpty?null:matches.first;
      return ListView(children:[
        photo(p['photo_url'],height:240),Padding(padding:const EdgeInsets.all(24),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
          eyebrow('${p['duration_days']} days · ${p['nights']} nights · ${p['stop_count']} stops'),title(p['name']),const SizedBox(height:16),Text(p['summary']),
          const SizedBox(height:14),Text('${p['start_city']} → ${p['end_city']}',style:const TextStyle(fontWeight:FontWeight.w600)),
          const SizedBox(height:20),Wrap(spacing:8,children:[ChoiceChip(label:const Text('Itinerary'),selected:section==0,onSelected:(_)=>setState(()=>section=0)),ChoiceChip(label:const Text('Cost & guide'),selected:section==1,onSelected:(_)=>setState(()=>section=1))]),
          const SizedBox(height:22),
          if(section==0)...[
            eyebrow('From first hello to final drop-off'),Text('Pickup: ${p['pickup_details']}\n\nDrop-off: ${p['dropoff_details']}'),const SizedBox(height:20),
            for(final day in itinerary) Card(child:ExpansionTile(initiallyExpanded:day['day']==1,leading:CircleAvatar(child:Text('${day['day']}')),title:Text(day['title']),subtitle:Text(day['route']),children:[
              Padding(padding:const EdgeInsets.all(16),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(day['description']),const SizedBox(height:12),
                for(final stop in (day['stops'] as List).map(asMap)) ListTile(contentPadding:EdgeInsets.zero,title:Text(stop['name']),trailing:const Icon(Icons.open_in_new),onTap:()=>openLink(context,stop['directions_url'])),
                Text((day['overnight'] as String).isEmpty?'Departure day':'Night in ${day['overnight']}',style:const TextStyle(fontWeight:FontWeight.w600)),
              ])),
            ])),
            const SizedBox(height:18),FilledButton(onPressed:()=>setState(()=>section=1),child:const Text('Set up guide & estimate →')),
          ]else...[
            eyebrow('Your group, your pace'),title('Make it your trip.'),const SizedBox(height:22),
            DropdownButtonFormField<int>(initialValue:travellers,isExpanded:true,decoration:const InputDecoration(labelText:'Travellers'),items:[for(int i=1;i<=12;i++)DropdownMenuItem(value:i,child:Text('$i traveller${i==1?'':'s'}'))],onChanged:busy?null:(v)=>change(()=>travellers=v!)),
            const SizedBox(height:16),DropdownButtonFormField<int>(initialValue:guideId??0,isExpanded:true,decoration:const InputDecoration(labelText:'Guide setup'),items:[const DropdownMenuItem(value:0,child:Text('Self-guided · no guide cost')),for(final g in guides)DropdownMenuItem(value:g['id'] as int,child:Text('${g['name']}',overflow:TextOverflow.ellipsis))],onChanged:busy?null:(v)=>change((){guideId=v==0?null:v;final found=guides.where((g)=>g['id']==v);language=found.isEmpty?'':(found.first['languages'] as List).first.toString();if(guideId!=null&&days.isEmpty)days=itinerary.map((d)=>d['day'] as int).toSet();})),
            if(guide!=null)...[
              const SizedBox(height:14),Text('${rupees(guide['daily_rate'])} / selected day / group'),const SizedBox(height:16),
              DropdownButtonFormField<String>(key:ValueKey('language-$guideId'),initialValue:language,isExpanded:true,decoration:const InputDecoration(labelText:'Guide language'),items:[for(final l in guide['languages'])DropdownMenuItem(value:l.toString(),child:Text(l.toString()))],onChanged:busy?null:(v)=>change(()=>language=v!)),
              const SizedBox(height:18),const Text('Choose your guiding days'),const SizedBox(height:8),Wrap(spacing:8,children:[for(final day in itinerary)FilterChip(label:Text('Day ${day['day']}'),selected:days.contains(day['day']),onSelected:busy?null:(selected)=>change((){if(selected){days.add(day['day']);}else{days.remove(day['day']);}}))]),
              const SizedBox(height:12),Text(guide['description'],style:const TextStyle(fontSize:12)),const SizedBox(height:10),const Text('Meeting place: the agreed pickup or day’s starting point. A real guide, meeting time and availability need operator confirmation.',style:TextStyle(fontSize:12)),
            ],
            const SizedBox(height:20),FilledButton(onPressed:busy?null:calculate,child:Text(busy?'Please wait…':'Update my estimate →')),
            if(error.isNotEmpty)Padding(padding:const EdgeInsets.symmetric(vertical:18),child:Text(error,style:TextStyle(color:Theme.of(context).colorScheme.error))),
            if(quote==null)const Padding(padding:EdgeInsets.symmetric(vertical:16),child:Text('Update the estimate to apply your selections.')),
            if(quote!=null)...[
              const SizedBox(height:24),PackageCost(quote:quote!),const SizedBox(height:24),eyebrow('Request this package'),
              OutlinedButton.icon(icon:const Icon(Icons.calendar_today_outlined),label:Text(startDate==null?'Choose start date':startDate!.toIso8601String().split('T').first),onPressed:busy?null:()async{final now=DateUtils.dateOnly(DateTime.now());final value=await showDatePicker(context:context,initialDate:startDate??now.add(const Duration(days:14)),firstDate:now,lastDate:now.add(const Duration(days:730)));if(value!=null&&mounted)setState(()=>startDate=value);}),
              const SizedBox(height:16),TextField(controller:notes,maxLines:3,maxLength:2000,decoration:const InputDecoration(labelText:'Pickup, guide and travel preferences')),
              const Text('A quote request does not reserve a guide, confirm travel or take payment.',style:TextStyle(fontSize:12)),const SizedBox(height:16),FilledButton(onPressed:busy?null:request,child:const Text('Save quote request →')),
            ],
          ],
          const SizedBox(height:28),const Divider(),const Text('Includes transport and driver, twin-sharing rooms, meals, entry/activity allowance, tolls/parking, selected guide days, service fee and a tax/contingency planning allowance. All travellers use the same planning rate; child rates require a tailored quote.'),const SizedBox(height:12),const Text('Excludes flights/trains, travel outside pickup/drop-off cities, shopping, alcohol, optional activities and personal expenses. Visits depend on local access and weather.'),
          const SizedBox(height:16),Text('Photo: ${p['image_credit']}',style:const TextStyle(fontSize:11)),TextButton(onPressed:()=>openLink(context,p['image_source']),child:const Text('Photo source / licence ↗')),
        ])),
      ]);
    },
  ));
}

class PackageCost extends StatelessWidget {
  final Map<String,dynamic> quote;
  const PackageCost({super.key,required this.quote});
  @override
  Widget build(BuildContext context)=>Card(child:Padding(padding:const EdgeInsets.all(20),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
    eyebrow('Estimated trip total'),Text(rupees(quote['total']),style:TextStyle(fontSize:38,fontWeight:FontWeight.w600,color:Theme.of(context).colorScheme.primary)),
    Text('${rupees(quote['per_person'])} / person · ${quote['travellers']} travellers'),const SizedBox(height:20),
    for(final row in (quote['rows'] as List).map(asMap))Padding(padding:const EdgeInsets.symmetric(vertical:10),child:Row(crossAxisAlignment:CrossAxisAlignment.start,children:[Expanded(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(row['label']),Text('${row['basis']} · ${rupees(row['rate'])}${row['key']=='buffer'?'':' / unit'}',style:const TextStyle(fontSize:11))])),const SizedBox(width:14),Text(rupees(row['amount']),style:const TextStyle(fontWeight:FontWeight.w600))])),
    const Divider(),Text(quote['pricing_notes'],style:const TextStyle(fontSize:12)),
  ])));
}

class PackageRequestsScreen extends StatefulWidget {
  const PackageRequestsScreen({super.key});
  @override
  State<PackageRequestsScreen> createState()=>_PackageRequestsScreenState();
}
class _PackageRequestsScreenState extends State<PackageRequestsScreen> with WidgetsBindingObserver {
  late Future<List<dynamic>> requests;
  @override
  void initState(){super.initState();WidgetsBinding.instance.addObserver(this);requests=ApiService.getPackageRequests();}
  @override
  void dispose(){WidgetsBinding.instance.removeObserver(this);super.dispose();}
  @override
  void didChangeAppLifecycleState(AppLifecycleState state){if(state==AppLifecycleState.resumed && mounted)setState(()=>requests=ApiService.getPackageRequests());}
  @override
  Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('My package requests')),body:FutureBuilder<List<dynamic>>(
    future:requests,builder:(context,snapshot){
      if(snapshot.hasError)return failure(snapshot.error,()=>setState(()=>requests=ApiService.getPackageRequests()));
      if(!snapshot.hasData)return const Center(child:CircularProgressIndicator());
      return RefreshIndicator(onRefresh:()async{setState(()=>requests=ApiService.getPackageRequests());await requests;},child:ListView(padding:const EdgeInsets.all(24),children:[
        eyebrow('Your next chapter'),title('Your journeys.'),const SizedBox(height:16),const Text('Review guide preferences and provider quotes. Once approved, choose 10% advance or full payment.'),const SizedBox(height:24),
        if(snapshot.data!.isEmpty)const Text('No requests yet. Choose a package to plan your trip.'),
        for(final raw in snapshot.data!)Builder(builder:(context){final r=asMap(raw),q=asMap(r['estimate']);return Card(child:ListTile(contentPadding:const EdgeInsets.all(20),title:Text(q['package_name']),subtitle:Text('${r['reference']} · ${r['status']}\n${q['start_date']} → ${q['end_date']}\n${rupees(q['total'])} estimated / group'),trailing:const Icon(Icons.chevron_right),onTap:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>PackageRequestDetailScreen(request:r)))));}),
      ]));
    },
  ));
}

class PackageRequestDetailScreen extends StatelessWidget {
  final Map<String,dynamic> request;
  const PackageRequestDetailScreen({super.key,required this.request});
  @override
  Widget build(BuildContext context){final q=asMap(request['estimate']);return Scaffold(appBar:AppBar(title:Text(request['reference'])),body:ListView(padding:const EdgeInsets.all(24),children:[
    eyebrow(request['status']),title(q['package_name']),const SizedBox(height:18),Text('${q['start_date']} → ${q['end_date']}\n${q['travellers']} travellers · ${q['nights']} nights'),const SizedBox(height:20),
    if(request['payment'] is Map) Text('Confirmed guide: ${asMap(asMap(request['payment'])['details'])['guide_name']}'),
    eyebrow('Requested guide setup'),Text(q['guide']==null?'Self-guided':'${q['guide']['name']}\n${q['language']} · Days ${(q['guided_days'] as List).join(', ')}\n${rupees(q['guide']['daily_rate'])} / day / group'),
    const SizedBox(height:14),Text('Pickup: ${q['pickup']}\n\nDrop-off: ${q['dropoff']}'),const SizedBox(height:22),
    if((request['notes']??'').toString().isNotEmpty)Text('Your preferences: ${request['notes']}'),const SizedBox(height:14),
    eyebrow('Operator response'),Text((request['operator_response']??'').toString().isEmpty?'Awaiting operator review and guide confirmation.':request['operator_response']),const SizedBox(height:16),
    if(request['payment'] is Map) PaymentSummaryCard(payment:asMap(request['payment'])) else const Text('Awaiting a confirmed provider quote. No payment has been taken.'),const SizedBox(height:24),PackageCost(quote:q),const SizedBox(height:24),
    eyebrow('Saved itinerary'),for(final day in (q['itinerary'] as List).map(asMap))ListTile(contentPadding:EdgeInsets.zero,title:Text('Day ${day['day']} · ${day['title']}'),subtitle:Text(day['route'])),
  ]));}
}
