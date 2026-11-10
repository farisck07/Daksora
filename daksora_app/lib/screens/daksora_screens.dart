import 'finance_screens.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

import '../destination_controller.dart';
import '../services/api_service.dart';
import '../theme_provider.dart';
import 'package_screens.dart';
import 'account_screens.dart';

Map<String, dynamic> asMap(dynamic value) =>
    Map<String, dynamic>.from(value as Map);
void tell(BuildContext context, String message) =>
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
Future<void> openLink(BuildContext context, String url) async {
  final uri = Uri.tryParse(url);
  if (uri == null || !['http', 'https'].contains(uri.scheme)) {
    tell(context, 'This link is not available.');
    return;
  }
  try {
    final ok = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!ok && context.mounted) tell(context, 'The link could not be opened.');
  } catch (_) {
    if (context.mounted) tell(context, 'The link could not be opened.');
  }
}

Widget photo(dynamic url, {double height = 210}) => Image.network(
  ApiService.fixImageUrl(url),
  height: height,
  width: double.infinity,
  fit: BoxFit.cover,
  errorBuilder: (context, error, stack) => Container(
    height: height,
    color: Theme.of(context).colorScheme.primaryContainer,
    child: const Icon(Icons.landscape_outlined, size: 56),
  ),
);
Widget eyebrow(String text) => Padding(
  padding: const EdgeInsets.only(bottom: 12),
  child: Text(
    text.toUpperCase(),
    style: const TextStyle(
      fontSize: 11,
      fontWeight: FontWeight.w700,
      letterSpacing: 2,
    ),
  ),
);
Widget title(String text) => Text(
  text,
  style: const TextStyle(
    fontSize: 34,
    height: 1.12,
    fontWeight: FontWeight.w600,
    letterSpacing: -1.3,
  ),
);
Widget failure(Object? error, VoidCallback retry) => Center(
  child: Padding(
    padding: const EdgeInsets.all(24),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(Icons.cloud_off_outlined, size: 40),
        const SizedBox(height: 16),
        Text(error.toString(), textAlign: TextAlign.center),
        const SizedBox(height: 16),
        FilledButton(onPressed: retry, child: const Text('Try again')),
        if (error is ApiException && error.status == 401)
          Builder(
            builder: (context) => TextButton(
              onPressed: () async {
                await ApiService.logout();
                if (context.mounted)
                  Navigator.of(context).pushAndRemoveUntil(
                    MaterialPageRoute(builder: (_) => const AuthScreen()),
                    (_) => false,
                  );
              },
              child: const Text('Sign in again'),
            ),
          ),
      ],
    ),
  ),
);

class SessionGate extends StatefulWidget {
  const SessionGate({super.key});
  @override
  State<SessionGate> createState() => _SessionGateState();
}

class _SessionGateState extends State<SessionGate> {
  late Future<bool> session;
  Future<bool> load() async {
    if (await ApiService.getToken() == null) return false;
    try {
      final p = await ApiService.getProfile();
      if (mounted) await context.read<ThemeProvider>().select(p['theme_preference'] ?? 'system');
      if (mounted)
        context.read<DestinationController>().select(
          p['selected_state'] == null ? null : asMap(p['selected_state']),
        );
      return true;
    } on ApiException catch (e) {
      if (e.status == 401) {
        await ApiService.logout();
        return false;
      }
      rethrow;
    }
  }

  @override
  void initState() {
    super.initState();
    session = load();
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<bool>(
    future: session,
    builder: (context, snapshot) {
      if (snapshot.hasError)
        return Scaffold(
          body: failure(snapshot.error, () => setState(() => session = load())),
        );
      if (!snapshot.hasData)
        return const Scaffold(body: Center(child: CircularProgressIndicator()));
      return snapshot.data! ? const StateSelectionScreen() : const AuthScreen();
    },
  );
}

class AuthScreen extends StatefulWidget {
  const AuthScreen({super.key});
  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> {
  final username = TextEditingController(),
      email = TextEditingController(),
      password = TextEditingController();
  bool register = false, busy = false, obscure = true;
  String? error;
  @override
  void dispose() {
    username.dispose();
    email.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    setState(() {
      busy = true;
      error = null;
    });
    try {
      if (register) {
        await ApiService.register(
          username.text.trim(),
          email.text.trim(),
          password.text,
        );
      } else {
        await ApiService.login(username.text.trim(), password.text);
      }
      final profile = await ApiService.getProfile();
      if (!mounted) return;
      await context.read<ThemeProvider>().select(profile['theme_preference'] ?? 'system');
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(
        MaterialPageRoute(builder: (_) => const StateSelectionScreen()),
        (_) => false,
      );
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 470),
          child: ListView(
            shrinkWrap: true,
            padding: const EdgeInsets.all(28),
            children: [
              Row(
                children: [
                  Image.asset('assets/daksora-logo.png', width: 55, height: 55),
                  const Text(
                    'Daksora',
                    style: TextStyle(fontSize: 29, fontWeight: FontWeight.w600),
                  ),
                ],
              ),
              const SizedBox(height: 35),
              eyebrow('Your next somewhere'),
              title(register ? 'Start a new chapter.' : 'Good to see you.'),
              const SizedBox(height: 18),
              const Text(
                'Sign in, choose a state, and discover its stays, places and culture.',
              ),
              const SizedBox(height: 30),
              TextField(
                controller: username,
                autofillHints: const [AutofillHints.username],
                decoration: const InputDecoration(labelText: 'Username'),
              ),
              const SizedBox(height: 16),
              if (register) ...[
                TextField(
                  controller: email,
                  keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(labelText: 'Email'),
                ),
                const SizedBox(height: 16),
              ],
              TextField(
                controller: password,
                obscureText: obscure,
                onSubmitted: (_) {
                  if (!busy) submit();
                },
                decoration: InputDecoration(
                  labelText: 'Password',
                  suffixIcon: IconButton(
                    tooltip: 'Show or hide password',
                    onPressed: () => setState(() => obscure = !obscure),
                    icon: Icon(
                      obscure ? Icons.visibility : Icons.visibility_off,
                    ),
                  ),
                ),
              ),
              if (error != null)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 15),
                  child: Text(
                    error!,
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.error,
                    ),
                  ),
                ),
              const SizedBox(height: 24),
              FilledButton(
                onPressed: busy ? null : submit,
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Text(
                    busy
                        ? 'Please wait…'
                        : register
                        ? 'Create account →'
                        : 'Sign in →',
                  ),
                ),
              ),
              TextButton(
                onPressed: busy
                    ? null
                    : () => setState(() {
                        register = !register;
                        error = null;
                      }),
                child: Text(
                  register
                      ? 'Already registered? Sign in'
                      : 'New here? Create an account',
                ),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

class StateSelectionScreen extends StatefulWidget {
  const StateSelectionScreen({super.key});
  @override
  State<StateSelectionScreen> createState() => _StateSelectionScreenState();
}

class _StateSelectionScreenState extends State<StateSelectionScreen> {
  late Future<List<dynamic>> states;
  bool busy = false;
  @override
  void initState() {
    super.initState();
    states = ApiService.getStates();
  }

  Future<void> choose(Map<String, dynamic> state) async {
    setState(() => busy = true);
    try {
      await ApiService.selectState(state['slug']);
      if (!mounted) return;
      context.read<DestinationController>().select(state);
      Navigator.of(context).pushAndRemoveUntil(
        MaterialPageRoute(builder: (_) => const HomeScreen()),
        (_) => false,
      );
    } catch (e) {
      if (mounted) tell(context, e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Daksora')),
    body: FutureBuilder<List<dynamic>>(
      future: states,
      builder: (context, snapshot) {
        if (snapshot.hasError)
          return failure(
            snapshot.error,
            () => setState(() => states = ApiService.getStates()),
          );
        if (!snapshot.hasData)
          return const Center(child: CircularProgressIndicator());
        return CustomScrollView(
          slivers: [
            SliverPadding(
              padding: const EdgeInsets.all(24),
              sliver: SliverToBoxAdapter(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    eyebrow('Your journey starts here'),
                    title('Where does your\nstory begin?'),
                    const SizedBox(height: 14),
                    const Text(
                      'Six states and Puducherry. Choose your destination; change it any time.',
                    ),
                    if (busy) const LinearProgressIndicator(),
                  ],
                ),
              ),
            ),
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(18, 0, 18, 30),
              sliver: SliverGrid(
                delegate: SliverChildBuilderDelegate((context, index) {
                  final state = asMap(snapshot.data![index]);
                  return Semantics(
                    label: 'Explore ${state['name']}',
                    button: true,
                    child: InkWell(
                      onTap: busy ? null : () => choose(state),
                      borderRadius: BorderRadius.circular(16),
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(16),
                        child: Stack(
                          fit: StackFit.expand,
                          children: [
                            photo(state['hero_image_url'], height: 280),
                            const DecoratedBox(
                              decoration: BoxDecoration(
                                gradient: LinearGradient(
                                  begin: Alignment.topCenter,
                                  end: Alignment.bottomCenter,
                                  colors: [
                                    Colors.transparent,
                                    Color(0xee102d27),
                                  ],
                                ),
                              ),
                            ),
                            Positioned(
                              left: 16,
                              right: 12,
                              bottom: 18,
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    state['local_name'] ?? '',
                                    style: const TextStyle(
                                      color: Colors.white70,
                                      fontSize: 12,
                                    ),
                                  ),
                                  Text(
                                    state['name'],
                                    style: const TextStyle(
                                      color: Colors.white,
                                      fontSize: 23,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                  const SizedBox(height: 8),
                                  Text(
                                    state['tagline'],
                                    style: const TextStyle(
                                      color: Colors.white,
                                      fontSize: 11,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            const Positioned(
                              top: 14,
                              right: 14,
                              child: Icon(
                                Icons.north_east,
                                color: Colors.white,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  );
                }, childCount: snapshot.data!.length),
                gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                  maxCrossAxisExtent: 320,
                  mainAxisExtent: 270,
                  crossAxisSpacing: 14,
                  mainAxisSpacing: 14,
                ),
              ),
            ),
          ],
        );
      },
    ),
  );
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int tab = 0;
  String query = '', kind = '';
  late Future<List<List<dynamic>>> catalog;
  Future<List<List<dynamic>>> load() {
    final state = context.read<DestinationController>().state;
    final slug = state?['slug'] ?? '';
    return Future.wait([
      ApiService.getResorts(state: slug),
      ApiService.getPlaces(slug),
    ]);
  }

  @override
  void initState() {
    super.initState();
    catalog = load();
  }

  @override
  Widget build(BuildContext context) {
    final destination = context.watch<DestinationController>(),
        region = destination.state ?? {};
    if (region.isEmpty) return const StateSelectionScreen();
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'Daksora',
          style: TextStyle(fontWeight: FontWeight.w600),
        ),
        actions: [
          IconButton(tooltip: 'Notifications', icon: const Icon(Icons.notifications_none), onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const NotificationsScreen()))),
          TextButton.icon(
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const StateSelectionScreen()),
            ),
            icon: const Icon(Icons.location_on_outlined, size: 17),
            label: Text(region['name'] ?? 'Choose state'),
          ),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: tab,
        onDestinationSelected: (value) => setState(() => tab = value),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.explore_outlined),
            label: 'Discover',
          ),
          NavigationDestination(
            icon: Icon(Icons.hotel_outlined),
            label: 'Stays',
          ),
          NavigationDestination(icon: Icon(Icons.route_outlined), label: 'Packages'),
          NavigationDestination(
            icon: Icon(Icons.bookmark_outline),
            label: 'Bookings',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_outline),
            label: 'Account',
          ),
        ],
      ),
      body: tab == 2
          ? const PackageCatalogScreen()
          : tab == 3
          ? const BookingList()
          : tab == 4
          ? const AccountScreen()
          : FutureBuilder<List<List<dynamic>>>(
              future: catalog,
              builder: (context, snapshot) {
                if (snapshot.hasError)
                  return failure(
                    snapshot.error,
                    () => setState(() => catalog = load()),
                  );
                if (!snapshot.hasData)
                  return const Center(child: CircularProgressIndicator());
                final stays = snapshot.data![0].map(asMap).toList(),
                    places = snapshot.data![1].map(asMap).toList();
                final cards = (tab == 1 ? stays : places)
                    .where(
                      (item) =>
                          ('${item['name']} ${item['city'] ?? item['district']}')
                              .toLowerCase()
                              .contains(query.toLowerCase()) &&
                          (tab != 1 ||
                              kind.isEmpty ||
                              item['stay_type'] == kind),
                    )
                    .toList();
                return RefreshIndicator(
                  onRefresh: () async {
                    setState(() => catalog = load());
                    await catalog;
                  },
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(20, 6, 20, 30),
                    children: [
                      if (tab == 0) ...[
                        ClipRRect(
                          borderRadius: BorderRadius.circular(22),
                          child: Stack(
                            children: [
                              photo(region['hero_image_url'], height: 285),
                              const Positioned.fill(
                                child: DecoratedBox(
                                  decoration: BoxDecoration(
                                    gradient: LinearGradient(
                                      begin: Alignment.topCenter,
                                      end: Alignment.bottomCenter,
                                      colors: [
                                        Colors.transparent,
                                        Color(0xe6102c23),
                                      ],
                                    ),
                                  ),
                                ),
                              ),
                              Positioned(
                                left: 24,
                                bottom: 24,
                                right: 24,
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      region['local_name'] ?? '',
                                      style: const TextStyle(
                                        color: Colors.white70,
                                      ),
                                    ),
                                    Text(
                                      '${region['name']}.\nA story of its own.',
                                      style: const TextStyle(
                                        fontSize: 34,
                                        height: 1.1,
                                        fontWeight: FontWeight.w600,
                                        color: Colors.white,
                                      ),
                                    ),
                                    const SizedBox(height: 12),
                                    Text(
                                      region['tagline'] ?? '',
                                      style: const TextStyle(
                                        color: Colors.white,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 28),
                        Wrap(spacing:8,runSpacing:8,children:[
                          FilledButton.icon(onPressed:()=>setState(()=>tab=2),icon:const Icon(Icons.route_outlined),label:const Text('Packages & guides')),
                          OutlinedButton.icon(onPressed:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>Scaffold(appBar:AppBar(title:const Text('Destination map')),body:DestinationMap(places:places,stays:stays)))),icon:const Icon(Icons.map_outlined),label:const Text('Open map')),
                        ]),
                        const SizedBox(height:28),
                        eyebrow('The feel of ${region['name']}'),
                        Text(
                          region['culture'] ?? '',
                          style: const TextStyle(height: 1.7),
                        ),
                        const SizedBox(height: 16),
                        Wrap(
                          spacing: 8,
                          runSpacing: 6,
                          children: ((region['highlights'] ?? []) as List)
                              .map(
                                (h) => Chip(
                                  label: Text(
                                    h.toString(),
                                    style: const TextStyle(fontSize: 11),
                                  ),
                                ),
                              )
                              .toList(),
                        ),
                        const SizedBox(height: 26),
                        title('Places to remember.'),
                      ],
                      if (tab == 1) ...[
                        eyebrow(region['name']),
                        title('Stay a little.\nDiscover a lot.'),
                        const SizedBox(height: 20),
                        Wrap(
                          spacing: 8,
                          children: [
                            for (final entry in {
                              '': 'All',
                              'hotel': 'Hotels',
                              'resort': 'Resorts',
                              'homestay': 'Homestays',
                              'apartment': 'Apartments',
                            }.entries)
                              ChoiceChip(
                                label: Text(entry.value),
                                selected: kind == entry.key,
                                onSelected: (_) =>
                                    setState(() => kind = entry.key),
                              ),
                          ],
                        ),
                      ],
                      const SizedBox(height: 18),
                      TextField(
                        onChanged: (value) => setState(() => query = value),
                        decoration: InputDecoration(
                          labelText: tab == 1
                              ? 'Search stays or destinations'
                              : 'Search places',
                          prefixIcon: const Icon(Icons.search),
                        ),
                      ),
                      const SizedBox(height: 20),
                      if (cards.isEmpty)
                        const Padding(
                          padding: EdgeInsets.all(28),
                          child: Text(
                            'No results match your search. Try another search or region.',
                          ),
                        ),
                      for (final item in cards)
                        TravelCard(item: item, isPlace: tab == 0),
                    ],
                  ),
                );
              },
            ),
    );
  }
}

class TravelCard extends StatelessWidget {
  final Map<String, dynamic> item;
  final bool isPlace;
  const TravelCard({super.key, required this.item, required this.isPlace});
  @override
  Widget build(BuildContext context) => Card(
    clipBehavior: Clip.antiAlias,
    margin: const EdgeInsets.only(bottom: 22),
    elevation: 0,
    child: InkWell(
      onTap: () => Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => DetailScreen(item: item, isPlace: isPlace),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          photo(isPlace ? item['photo_url'] : item['image_url']),
          Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                eyebrow(
                  '${isPlace ? item['category'] : item['stay_type_display']} · ${isPlace ? item['city'] : item['district']}',
                ),
                Text(
                  item['name'],
                  style: const TextStyle(
                    fontSize: 23,
                    fontWeight: FontWeight.w600,
                    letterSpacing: -.6,
                  ),
                ),
                const SizedBox(height: 10),
                Text(
                  (isPlace ? item['summary'] : item['short_description']) ?? '',
                  style: const TextStyle(height: 1.6),
                ),
                const Divider(height: 28),
                Text(
                  isPlace
                      ? (item['ticket_price'] == null
                            ? 'Check current entry fees'
                            : '₹${item['ticket_price']} · ${item['ticket_label']}')
                      : (item['is_demo'] == true
                            ? 'Sample listing · Bookings disabled'
                            : item['price_from'] == null
                            ? 'View room rates'
                            : 'From ₹${item['price_from']} / night'),
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
              ],
            ),
          ),
        ],
      ),
    ),
  );
}

class DetailScreen extends StatelessWidget {
  final Map<String, dynamic> item;
  final bool isPlace;
  const DetailScreen({super.key, required this.item, required this.isPlace});
  @override
  Widget build(BuildContext context) {
    final lat = double.tryParse('${item['latitude']}'),
        lng = double.tryParse('${item['longitude']}');
    return Scaffold(
      appBar: AppBar(title: Text(isPlace ? 'Explore this place' : 'Your stay')),
      body: ListView(
        children: [
          photo(isPlace ? item['photo_url'] : item['image_url'], height: 300),
          Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                eyebrow(isPlace ? item['category'] : item['stay_type_display']),
                title(item['name']),
                const SizedBox(height: 20),
                Text(
                  item['description'] ?? '',
                  style: const TextStyle(height: 1.8),
                ),
                if (!isPlace && item['is_demo'] == true)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 20),
                    child: Text(
                      'Sample listing. Destination photo and illustrative rates; bookings disabled.',
                    ),
                  ),
                if (isPlace) ...[
                  const SizedBox(height: 28),
                  eyebrow('Entry & tickets'),
                  Text(
                    item['ticket_price'] == null
                        ? 'Check current entry fees'
                        : '₹${item['ticket_price']}',
                    style: const TextStyle(
                      fontSize: 30,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  Text(item['ticket_label'] ?? ''),
                  if (item['ticket_checked_on'] != null)
                    Text('Source checked ${item['ticket_checked_on']}'),
                  const SizedBox(height: 12),
                  Text(item['ticket_notes'] ?? ''),
                  const SizedBox(height: 16),
                  if ((item['ticket_source'] ?? '').isNotEmpty)
                    FilledButton.icon(
                      onPressed: () => openLink(context, item['ticket_source']),
                      icon: const Icon(Icons.open_in_new),
                      label: const Text('Check official source'),
                    ),
                  const SizedBox(height: 24),
                  eyebrow('Plan your visit'),
                  Text(item['opening_hours'] ?? ''),
                  const SizedBox(height: 14),
                  if ((item['official_url'] ?? '').isNotEmpty)
                    TextButton(
                      onPressed: () => openLink(context, item['official_url']),
                      child: const Text('Official visitor information ↗'),
                    ),
                  if ((item['image_credit'] ?? '').isNotEmpty)
                    Text(
                      'Photo: ${item['image_credit']}',
                      style: const TextStyle(fontSize: 11),
                    ),
                  if ((item['image_source'] ?? '').isNotEmpty)
                    TextButton(
                      onPressed: () => openLink(context, item['image_source']),
                      child: const Text('Photo source and licence'),
                    ),
                  for (final raw in (item['photos'] ?? []) as List) ...[
                    const SizedBox(height: 12),
                    photo(raw['photo_url']),
                    Text(
                      '${raw['caption']} · ${raw['credit']}',
                      style: const TextStyle(fontSize: 11),
                    ),
                  ],
                ],
                if (!isPlace) ...[
                  const SizedBox(height: 26),
                  eyebrow('Rooms'),
                  for (final raw in (item['room_types'] ?? []) as List)
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(18),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              raw['name'],
                              style: const TextStyle(
                                fontSize: 20,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                            Text('₹${raw['price_per_night']} / night'),
                            Text(
                              'Up to ${raw['max_adults']} adults · ${raw['max_children']} children',
                            ),
                            if (item['is_demo'] != true &&
                                raw['is_available'] == true)
                              FilledButton(
                                onPressed: () => Navigator.push(
                                  context,
                                  MaterialPageRoute(
                                    builder: (_) => BookingFormScreen(
                                      stay: item,
                                      room: asMap(raw),
                                    ),
                                  ),
                                ),
                                child: const Text('Choose dates'),
                              ),
                          ],
                        ),
                      ),
                    ),
                ],
                if (lat != null && lng != null) ...[
                  const SizedBox(height: 24),
                  title('Find your way.'),
                  const SizedBox(height: 20),
                  SizedBox(
                    height: 300,
                    child: DestinationMap(
                      places: isPlace ? [item] : [],
                      stays: isPlace ? [] : [item],
                      center: LatLng(lat, lng),
                    ),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                    onPressed: () => openLink(
                      context,
                      'https://www.google.com/maps/dir/?api=1&destination=$lat,$lng',
                    ),
                    icon: const Icon(Icons.directions_outlined),
                    label: const Text('Get directions'),
                  ),
                ] else
                  const Padding(
                    padding: EdgeInsets.only(top: 24),
                    child: Text(
                      'Exact map coordinates have not been added yet.',
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class DestinationMap extends StatelessWidget {
  final List<Map<String, dynamic>> places, stays;
  final LatLng? center;
  const DestinationMap({
    super.key,
    required this.places,
    required this.stays,
    this.center,
  });
  @override
  Widget build(BuildContext context) {
    final region = context.watch<DestinationController>().state ?? {};
    final start =
        center ??
        LatLng(
          double.tryParse('${region['latitude']}') ?? 13.2,
          double.tryParse('${region['longitude']}') ?? 77.2,
        );
    final markers = <Marker>[];
    for (final isPlace in [true, false]) {
      for (final item in isPlace ? places : stays) {
        final lat = double.tryParse('${item['latitude']}'),
            lng = double.tryParse('${item['longitude']}');
        if (lat == null || lng == null) continue;
        markers.add(
          Marker(
            point: LatLng(lat, lng),
            width: 44,
            height: 44,
            child: IconButton(
              tooltip: item['name'],
              icon: Icon(
                isPlace ? Icons.location_on : Icons.hotel,
                color: Theme.of(context).colorScheme.primary,
                size: 34,
              ),
              onPressed: () => showModalBottomSheet(
                context: context,
                builder: (context) => SafeArea(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          item['name'],
                          style: const TextStyle(
                            fontSize: 22,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 16),
                        FilledButton(
                          onPressed: () {
                            Navigator.pop(context);
                            Navigator.push(
                              context,
                              MaterialPageRoute(
                                builder: (_) =>
                                    DetailScreen(item: item, isPlace: isPlace),
                              ),
                            );
                          },
                          child: const Text('View details'),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        );
      }
    }
    return Stack(
      children: [
        FlutterMap(
          options: MapOptions(
            initialCenter: start,
            initialZoom: center == null ? 8 : 13,
          ),
          children: [
            TileLayer(
              urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
              userAgentPackageName: 'com.example.daksora',
            ),
            MarkerLayer(markers: markers),
          ],
        ),
        Positioned(
          bottom: 0,
          left: 0,
          right: 0,
          child: Material(
            color: Theme.of(context).colorScheme.surface,
            child: Row(
              children: [
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.all(8),
                    child: Text(
                      '${markers.length} pins · Map tiles need internet',
                      style: const TextStyle(fontSize: 10),
                    ),
                  ),
                ),
                TextButton(
                  onPressed: () => openLink(
                    context,
                    'https://www.openstreetmap.org/copyright',
                  ),
                  child: const Text(
                    '© OpenStreetMap',
                    style: TextStyle(fontSize: 10),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class BookingFormScreen extends StatefulWidget {
  final Map<String, dynamic> stay, room;
  const BookingFormScreen({super.key, required this.stay, required this.room});
  @override
  State<BookingFormScreen> createState() => _BookingFormScreenState();
}

class _BookingFormScreenState extends State<BookingFormScreen> {
  DateTime? checkIn, checkOut;
  int adults = 1, children = 0;
  String payment = 'full';
  bool busy = false;
  final coupon = TextEditingController();
  Map<String, dynamic>? result;
  String? error;
  @override
  void dispose() {
    coupon.dispose();
    super.dispose();
  }

  String date(DateTime value) => value.toIso8601String().split('T').first;
  Future<void> pick(bool arrival) async {
    final today = DateUtils.dateOnly(DateTime.now());
    final first = arrival
        ? today
        : (checkIn ?? today).add(const Duration(days: 1));
    final value = await showDatePicker(
      context: context,
      initialDate: arrival
          ? (checkIn ?? first)
          : (checkOut != null && !checkOut!.isBefore(first)
                ? checkOut!
                : first),
      firstDate: first,
      lastDate: today.add(const Duration(days: 730)),
    );
    if (value != null && mounted)
      setState(() {
        if (arrival) {
          checkIn = value;
          if (checkOut != null && !checkOut!.isAfter(value)) checkOut = null;
        } else {
          checkOut = value;
        }
      });
  }

  Future<void> submit() async {
    if (checkIn == null || checkOut == null) {
      tell(context, 'Choose check-in and check-out dates.');
      return;
    }
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final data = await ApiService.createBooking(
        resortId: widget.stay['id'],
        roomTypeId: widget.room['id'],
        checkIn: date(checkIn!),
        checkOut: date(checkOut!),
        adults: adults,
        children: children,
        paymentType: payment,
        coupon: coupon.text,
      );
      if (mounted) setState(() => result = data);
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Your booking request')),
    body: ListView(
      padding: const EdgeInsets.all(24),
      children: [
        title(widget.stay['name']),
        const SizedBox(height: 15),
        Text(
          '${widget.room['name']} · ₹${widget.room['price_per_night']} / night',
        ),
        const SizedBox(height: 25),
        if (result == null) ...[
          OutlinedButton.icon(
            onPressed: () => pick(true),
            icon: const Icon(Icons.calendar_today),
            label: Text(checkIn == null ? 'Check-in' : date(checkIn!)),
          ),
          OutlinedButton.icon(
            onPressed: () => pick(false),
            icon: const Icon(Icons.calendar_today),
            label: Text(checkOut == null ? 'Check-out' : date(checkOut!)),
          ),
          const SizedBox(height: 20),
          DropdownButtonFormField<int>(
            initialValue: adults,
            decoration: const InputDecoration(labelText: 'Adults'),
            items: [
              for (var i = 1; i <= (widget.room['max_adults'] as int); i++)
                DropdownMenuItem(value: i, child: Text('$i')),
            ],
            onChanged: (value) => setState(() => adults = value ?? 1),
          ),
          const SizedBox(height: 16),
          DropdownButtonFormField<int>(
            initialValue: children,
            decoration: const InputDecoration(labelText: 'Children'),
            items: [
              for (var i = 0; i <= (widget.room['max_children'] as int); i++)
                DropdownMenuItem(value: i, child: Text('$i')),
            ],
            onChanged: (value) => setState(() => children = value ?? 0),
          ),
          const SizedBox(height: 16),
          DropdownButtonFormField<String>(
            initialValue: payment,
            decoration: const InputDecoration(labelText: 'Payment'),
            items: const [
              DropdownMenuItem(value: 'full', child: Text('Full payment')),
              DropdownMenuItem(value: 'advance', child: Text('10% advance')),
            ],
            onChanged: (value) => setState(() => payment = value ?? 'full'),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: coupon,
            decoration: const InputDecoration(labelText: 'Coupon (optional)'),
          ),
          const SizedBox(height: 18),
          const Text(
            'One room per request. Final pricing and availability are checked by the server. Requests remain unpaid until payment is verified.',
          ),
          if (error != null)
            Text(
              error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          const SizedBox(height: 20),
          FilledButton(
            onPressed: busy ? null : submit,
            child: Text(busy ? 'Checking…' : 'Create request'),
          ),
        ] else ...[
          eyebrow('Unpaid request'),
          Text('Reference: ${result!['booking_reference']}'),
          Text('Final amount: ₹${result!['final_amount']}'),
          const SizedBox(height: 18),
          Text(
            result!['payments_enabled'] == true
                ? 'Continue to secure checkout. Your booking will be confirmed only after payment is verified. Return to Bookings and refresh to see the result.'
                : 'Online payments are not configured. Your request is saved but is not confirmed.',
          ),
          const SizedBox(height: 20),
          if (result!['payments_enabled'] == true)
            FilledButton(
              onPressed: () => openLink(context, result!['checkout_url']),
              child: const Text('Open secure checkout ↗'),
            ),
        ],
      ],
    ),
  );
}

class BookingList extends StatefulWidget {
  const BookingList({super.key});
  @override
  State<BookingList> createState() => _BookingListState();
}

class _BookingListState extends State<BookingList> with WidgetsBindingObserver {
  late Future<List<dynamic>> bookings;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    bookings = ApiService.getBookings();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && mounted)
      setState(() => bookings = ApiService.getBookings());
  }

  Future<void> cancel(int id) async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Cancel this booking?'),
        content: const Text(
          'Paid bookings will be submitted for cancellation and refund review.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Keep booking'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Request cancellation'),
          ),
        ],
      ),
    );
    if (confirm != true) return;
    try {
      final result = await ApiService.cancelBooking(id);
      if (mounted) {
        tell(context, result['message']);
        setState(() => bookings = ApiService.getBookings());
      }
    } catch (e) {
      if (mounted) tell(context, e.toString());
    }
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<List<dynamic>>(
    future: bookings,
    builder: (context, snapshot) {
      if (snapshot.hasError)
        return failure(
          snapshot.error,
          () => setState(() => bookings = ApiService.getBookings()),
        );
      if (!snapshot.hasData)
        return const Center(child: CircularProgressIndicator());
      return RefreshIndicator(
        onRefresh: () async {
          setState(() => bookings = ApiService.getBookings());
          await bookings;
        },
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(24),
          children: [
            title('Your journeys.'),
            const SizedBox(height: 12),
            const Text('Pull down to refresh payment and booking status.'),
            TextButton.icon(onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const PaymentHistoryScreen())), icon: const Icon(Icons.receipt_long_outlined), label: const Text('Payments & receipts')),
            const SizedBox(height: 24),
            if (snapshot.data!.isEmpty)
              const Text(
                'No bookings yet. Explore stays to plan your first journey.',
              ),
            for (final raw in snapshot.data!)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      eyebrow(raw['booking_reference']),
                      Text(
                        raw['resort'],
                        style: const TextStyle(
                          fontSize: 23,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      Text(
                        '${raw['room_type']} · ${raw['check_in']} → ${raw['check_out']}',
                      ),
                      const SizedBox(height: 12),
                      Text(
                        'Booking: ${raw['status']} · Payment: ${raw['payment_status']}',
                      ),
                      Text('Final amount: ₹${raw['final_amount'] ?? raw['total_price']}'),
                      if (raw['payment'] is Map) PaymentSummaryCard(payment: Map<String, dynamic>.from(raw['payment'] as Map)),
                      if (!['cancelled', 'completed'].contains(raw['status']))
                        TextButton(
                          onPressed: () => cancel(raw['id']),
                          child: const Text('Request cancellation'),
                        ),
                    ],
                  ),
                ),
              ),
          ],
        ),
      );
    },
  );
}

class AccountScreen extends StatelessWidget {
  const AccountScreen({super.key});
  @override
  Widget build(BuildContext context) => PremiumAccountScreen(
    onBookings: () => Navigator.push(context, MaterialPageRoute(builder: (_) => Scaffold(appBar: AppBar(title: const Text('My bookings')), body: const BookingList()))),
    onPackages: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const PackageRequestsScreen())),
    onDestination: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const StateSelectionScreen())),
    onSignOut: () async {
      await ApiService.logout();
      if (!context.mounted) return;
      context.read<DestinationController>().select(null);
      await context.read<ThemeProvider>().select('system');
      if (!context.mounted) return;
      Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const AuthScreen()), (_) => false);
    },
  );
}
