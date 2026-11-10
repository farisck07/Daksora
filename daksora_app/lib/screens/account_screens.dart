import 'finance_screens.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/api_service.dart';
import '../theme_provider.dart';
import 'daksora_screens.dart' show tell, failure, openLink;

Widget accountPanel(BuildContext context, Widget child, {EdgeInsets padding = const EdgeInsets.all(22)}) => Container(
  margin: const EdgeInsets.only(bottom: 16), padding: padding,
  decoration: BoxDecoration(color: Theme.of(context).colorScheme.surface,
    border: Border.all(color: Theme.of(context).colorScheme.outlineVariant), borderRadius: BorderRadius.circular(20)),
  child: child,
);
Widget accountHeading(BuildContext context, String title, String subtitle) => Padding(
  padding: const EdgeInsets.only(bottom: 24),
  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
    Text(title, style: Theme.of(context).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w500, letterSpacing: -1)),
    const SizedBox(height: 9), Text(subtitle, style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, height: 1.6)),
  ]),
);
Widget accountAvatar(BuildContext context, Map<String, dynamic> profile, {double radius = 30}) {
  final url = ApiService.fixImageUrl(profile['avatar_url']);
  final name = (profile['full_name'] ?? profile['username'] ?? 'D').toString();
  return Container(width: radius * 2, height: radius * 2,
    decoration: BoxDecoration(shape: BoxShape.circle, color: Theme.of(context).colorScheme.primaryContainer),
    clipBehavior: Clip.antiAlias,
    child: url.isEmpty ? Center(child: Text(name.isEmpty ? 'D' : String.fromCharCode(name.runes.first).toUpperCase(),
      style: TextStyle(fontSize: radius * .8, color: Theme.of(context).colorScheme.onPrimaryContainer)))
      : Image.network(url, fit: BoxFit.cover, errorBuilder: (_, __, ___) => const Icon(Icons.person_outline, size: 30)),
  );
}

class PremiumAccountScreen extends StatefulWidget {
  final VoidCallback onBookings, onPackages, onDestination;
  final Future<void> Function() onSignOut;
  const PremiumAccountScreen({super.key, required this.onBookings, required this.onPackages, required this.onDestination, required this.onSignOut});
  @override
  State<PremiumAccountScreen> createState() => _PremiumAccountScreenState();
}
class _PremiumAccountScreenState extends State<PremiumAccountScreen> {
  late Future<Map<String, dynamic>> dashboard;
  bool signingOut = false;
  @override
  void initState() { super.initState(); dashboard = fetch(); }
  Future<Map<String, dynamic>> fetch() async {
    final data = await ApiService.getDashboard();
    if (mounted) await context.read<ThemeProvider>().select(data['profile']['theme_preference'] ?? 'system');
    return data;
  }
  Future<void> refresh() async { final next = fetch(); setState(() => dashboard = next); await next; }
  Future<void> open(Widget page) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => page));
    if (mounted) { setState(() => dashboard = fetch()); }
  }
  Widget option(IconData icon, String label, String subtitle, VoidCallback onTap, {Widget? trailing}) => ListTile(
    contentPadding: const EdgeInsets.symmetric(horizontal: 18, vertical: 4),
    leading: Container(padding: const EdgeInsets.all(10), decoration: BoxDecoration(color: Theme.of(context).colorScheme.primary.withAlpha(15), borderRadius: BorderRadius.circular(12)), child: Icon(icon, size: 21, color: Theme.of(context).colorScheme.primary)),
    title: Text(label, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
    subtitle: Padding(padding: const EdgeInsets.only(top: 4), child: Text(subtitle, style: const TextStyle(fontSize: 11, height: 1.5))),
    trailing: trailing ?? const Icon(Icons.chevron_right, size: 20), onTap: onTap,
  );
  @override
  Widget build(BuildContext context) => FutureBuilder<Map<String, dynamic>>(
    future: dashboard,
    builder: (context, snapshot) {
      if (snapshot.hasError) return failure(snapshot.error, () => setState(() => dashboard = fetch()));
      if (!snapshot.hasData) return const Center(child: CircularProgressIndicator());
      final data = snapshot.data!, profile = Map<String, dynamic>.from(data['profile']);
      final trip = data['next_trip'];
      final name = (profile['first_name'] ?? '').toString();
      return RefreshIndicator(onRefresh: refresh, child: ListView(padding: const EdgeInsets.fromLTRB(22, 20, 22, 35), children: [
        Text('YOUR PERSONAL TRAVEL SPACE', style: TextStyle(color: Theme.of(context).colorScheme.primary, fontSize: 10, fontWeight: FontWeight.w600, letterSpacing: 1.6)),
        const SizedBox(height: 12),
        accountHeading(context, 'Welcome back,\n${name.isEmpty ? profile['username'] : name}.', 'A little less planning. A little more looking forward.'),
        Container(padding: const EdgeInsets.all(24), margin: const EdgeInsets.only(bottom: 22),
          decoration: BoxDecoration(color: const Color(0xff184b35), borderRadius: BorderRadius.circular(23)),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [accountAvatar(context, profile, radius: 27), const SizedBox(width: 14), Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(profile['full_name'] ?? profile['username'], style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w500, color: Color(0xfff4f5e7))),
              const SizedBox(height: 5), Text(profile['home_city'].toString().isEmpty ? 'Your Daksora account' : profile['home_city'], style: const TextStyle(fontSize: 12, color: Color(0xffc4d8bc))),
            ])), IconButton(tooltip: 'View profile', onPressed: () => open(ProfileScreen(profile: profile)), icon: const Icon(Icons.north_east, color: Color(0xffe5d7a3)))]),
            const Padding(padding: EdgeInsets.symmetric(vertical: 18), child: Divider(color: Color(0xff45694b), height: 1)),
            Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [const Text('Make it personal', style: TextStyle(color: Color(0xffd8e5ca), fontSize: 11)), Text('${data['completion']}% complete', style: const TextStyle(color: Color(0xffe5d7a3), fontSize: 11))]),
            const SizedBox(height: 10), LinearProgressIndicator(value: (data['completion'] as num).toDouble() / 100, backgroundColor: const Color(0xff355d3c), color: const Color(0xffc5d998), minHeight: 4),
          ])),
        LayoutBuilder(builder: (context, constraints) => Wrap(spacing: 12, runSpacing: 12, children: [
          for (final item in [
            ('Stay bookings', data['bookings'], Icons.luggage_outlined, widget.onBookings),
            ('Upcoming stays', data['upcoming'], Icons.calendar_today_outlined, widget.onBookings),
            ('Package requests', data['requests'], Icons.route_outlined, widget.onPackages),
            ('Unread updates', data['unread'], Icons.notifications_none, () { open(const NotificationsScreen()); }),
          ]) SizedBox(width: (constraints.maxWidth - 12) / 2, child: InkWell(borderRadius: BorderRadius.circular(18), onTap: item.$4,
            child: accountPanel(context, Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [Text('${item.$2}', style: const TextStyle(fontSize: 29, fontWeight: FontWeight.w500)), Icon(item.$3, size: 21, color: Theme.of(context).colorScheme.primary)]),
              const SizedBox(height: 8), Text(item.$1, style: TextStyle(fontSize: 11, color: Theme.of(context).colorScheme.onSurfaceVariant)),
            ]), padding: const EdgeInsets.all(19)))),
        ])),
        if (trip != null) accountPanel(context, Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('YOUR NEXT CHAPTER', style: TextStyle(fontSize: 9, letterSpacing: 1.5, color: Theme.of(context).colorScheme.primary)),
          const SizedBox(height: 12), Text(trip['name'], style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w500)),
          const SizedBox(height: 8), Text('${trip['check_in']} → ${trip['check_out']}', style: const TextStyle(fontSize: 12)),
          if (trip['days_away'] != null) Padding(padding: const EdgeInsets.only(top: 9), child: Text('${trip['days_away']} days to go', style: TextStyle(color: Theme.of(context).colorScheme.primary, fontSize: 12))),
          const SizedBox(height: 14), OutlinedButton.icon(onPressed: widget.onBookings, icon: const Icon(Icons.north_east, size: 16), label: const Text('View your bookings')),
        ])),
        const SizedBox(height: 6), Text('Make it yours', style: Theme.of(context).textTheme.titleLarge), const SizedBox(height: 16),
        accountPanel(context, Column(children: [
          option(Icons.person_outline, 'My profile', 'Your name, contact details and travel bio', () => open(ProfileScreen(profile: profile))),
          option(Icons.receipt_long_outlined, 'Payments & receipts', 'Online payments and amounts due directly to providers', () => open(const PaymentHistoryScreen())),
          option(Icons.notifications_none, 'Notifications', 'Read and manage your account updates', () => open(const NotificationsScreen())),
          option(Icons.tune, 'Notification preferences', 'Booking, sign-in and travel updates', () => open(const PreferencesScreen(section: 'notifications'))),
          option(Icons.calendar_today_outlined, 'Booking alerts', 'Your next stay and check-in countdown', () => open(const PreferencesScreen(section: 'booking-alerts'))),
          option(Icons.palette_outlined, 'Appearance', 'Light, dark or follow your device', () => open(const AppearanceScreen())),
          option(Icons.shield_outlined, 'Privacy & display', 'Choose what appears on your overview', () => open(const PreferencesScreen(section: 'privacy'))),
          option(Icons.location_on_outlined, 'Change destination', 'Find your next somewhere', widget.onDestination),
          option(Icons.lock_outline, 'Password & account data', 'Open the secure website · sign-in required', () => openLink(context, '${ApiService.baseUrl}/settings/')),
        ]), padding: EdgeInsets.zero),
        OutlinedButton.icon(onPressed: signingOut ? null : () async {
          setState(() => signingOut = true);
          try { await widget.onSignOut(); } catch (e) { if (mounted) tell(context, e.toString()); }
          finally { if (mounted) setState(() => signingOut = false); }
        }, icon: const Icon(Icons.logout, size: 18), label: Text(signingOut ? 'Signing out…' : 'Sign out')),
        const SizedBox(height: 24), Center(child: Text('DAKSORA  ·  STAY. EXPLORE. SOUTH INDIA.', style: TextStyle(fontSize: 8, letterSpacing: 1.2, color: Theme.of(context).colorScheme.onSurfaceVariant))),
      ]));
    },
  );
}

class ProfileScreen extends StatefulWidget {
  final Map<String, dynamic> profile;
  const ProfileScreen({super.key, required this.profile});
  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}
class _ProfileScreenState extends State<ProfileScreen> {
  late Map<String, dynamic> profile;
  @override
  void initState() { super.initState(); profile = widget.profile; }
  @override
  Widget build(BuildContext context) {
    String email = profile['email'] ?? '';
    if (profile['preferences']?['hide_email'] == true && email.contains('@')) {
      final parts = email.split('@'); email = '${parts.first.isEmpty ? '' : parts.first[0]}•••@${parts.last}';
    }
    return Scaffold(appBar: AppBar(title: const Text('My profile')), body: ListView(padding: const EdgeInsets.all(24), children: [
      accountHeading(context, 'A little about you.', 'Your details, thoughtfully in one place.'),
      accountPanel(context, Column(children: [accountAvatar(context, profile, radius: 45), const SizedBox(height: 18),
        Text(profile['full_name'] ?? profile['username'], textAlign: TextAlign.center, style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: 6), Text('@${profile['username']}', style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant)),
        if ((profile['bio'] ?? '').isNotEmpty) Padding(padding: const EdgeInsets.only(top: 18), child: Text(profile['bio'], textAlign: TextAlign.center)),
        const SizedBox(height: 18), FilledButton.icon(onPressed: () async {
          final updated = await Navigator.push<Map<String, dynamic>>(context, MaterialPageRoute(builder: (_) => EditProfileScreen(profile: profile)));
          if (updated != null && mounted) setState(() => profile = updated);
        }, icon: const Icon(Icons.edit_outlined, size: 17), label: const Text('Edit profile')),
      ])),
      accountPanel(context, Column(children: [
        for (final detail in [('Email', email), ('Verification', profile['email_verified'] == true ? 'Email verified' : 'Not yet verified'), ('Phone', '${profile['country_code'] ?? ''} ${profile['phone'] ?? ''}'.trim()), ('Home city', profile['home_city'] ?? ''), ('Joined', profile['joined'] ?? '')])
          Padding(padding: const EdgeInsets.symmetric(vertical: 12), child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [SizedBox(width: 100, child: Text(detail.$1, style: TextStyle(fontSize: 12, color: Theme.of(context).colorScheme.onSurfaceVariant))), Expanded(child: Text(detail.$2.toString().isEmpty ? 'Not added yet' : detail.$2.toString(), textAlign: TextAlign.right, style: const TextStyle(fontSize: 13)))])),
      ])),
    ]));
  }
}

class EditProfileScreen extends StatefulWidget {
  final Map<String, dynamic> profile;
  const EditProfileScreen({super.key, required this.profile});
  @override
  State<EditProfileScreen> createState() => _EditProfileScreenState();
}
class _EditProfileScreenState extends State<EditProfileScreen> {
  final formKey = GlobalKey<FormState>();
  late Map<String, TextEditingController> fields;
  bool busy = false;
  String? error;
  static const labels = {'first_name':'First name', 'last_name':'Last name', 'username':'Username', 'email':'Email address', 'country_code':'Dial code', 'phone':'Phone number', 'home_city':'Home city', 'bio':'Travel bio'};
  @override
  void initState() { super.initState(); fields = {for (final key in labels.keys) key: TextEditingController(text: widget.profile[key]?.toString() ?? '')}; }
  @override
  void dispose() { for (final field in fields.values) { field.dispose(); } super.dispose(); }
  Future<void> save() async {
    if (!formKey.currentState!.validate()) return;
    setState(() { busy = true; error = null; });
    try {
      final profile = await ApiService.updateProfile({for (final entry in fields.entries) entry.key: entry.value.text.trim()});
      if (mounted) { tell(context, 'Your profile has been updated.'); Navigator.pop(context, profile); }
    } catch (e) { if (mounted) setState(() => error = e.toString()); }
    finally { if (mounted) setState(() => busy = false); }
  }
  @override
  Widget build(BuildContext context) => Scaffold(appBar: AppBar(title: const Text('Edit profile')), body: Form(key: formKey, child: ListView(padding: const EdgeInsets.all(24), children: [
    accountHeading(context, 'Make yourself at home.', 'Keep your details ready for your next journey.'),
    accountPanel(context, Row(children: [accountAvatar(context, widget.profile), const SizedBox(width: 14), Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [const Text('Your profile photo', style: TextStyle(fontWeight: FontWeight.w600)), const SizedBox(height: 4), const Text('Manage your photo on the website. Sign-in required.', style: TextStyle(fontSize: 11, height: 1.6)), TextButton(onPressed: () => openLink(context, '${ApiService.baseUrl}/edit-profile/'), child: const Text('Open photo settings'))]))])),
    for (final entry in fields.entries) Padding(padding: const EdgeInsets.only(bottom: 19), child: TextFormField(
      controller: entry.value, enabled: !busy, maxLength: entry.key == 'bio' ? 240 : null, maxLines: entry.key == 'bio' ? 3 : 1,
      keyboardType: entry.key == 'email' ? TextInputType.emailAddress : ['phone','country_code'].contains(entry.key) ? TextInputType.phone : TextInputType.text,
      textCapitalization: ['first_name','last_name','home_city'].contains(entry.key) ? TextCapitalization.words : TextCapitalization.none,
      decoration: InputDecoration(labelText: labels[entry.key]),
      validator: (value) {
        if (['username','email'].contains(entry.key) && (value ?? '').trim().isEmpty) return 'Please enter your ${labels[entry.key]!.toLowerCase()}.';
        if (entry.key == 'email' && !RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(value ?? '')) return 'Enter a valid email address.';
        return null;
      },
    )),
    if (error != null) Padding(padding: const EdgeInsets.only(bottom: 18), child: Text(error!, style: TextStyle(color: Theme.of(context).colorScheme.error))),
    FilledButton.icon(onPressed: busy ? null : save, icon: busy ? const SizedBox(width: 17, height: 17, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.check, size: 18), label: Text(busy ? 'Saving…' : 'Save changes')),
  ])));
}

class AppearanceScreen extends StatefulWidget {
  const AppearanceScreen({super.key});
  @override
  State<AppearanceScreen> createState() => _AppearanceScreenState();
}
class _AppearanceScreenState extends State<AppearanceScreen> {
  bool busy = false;
  @override
  Widget build(BuildContext context) {
    final appearance = context.watch<ThemeProvider>();
    return Scaffold(appBar: AppBar(title: const Text('Appearance')), body: ListView(padding: const EdgeInsets.all(24), children: [
      accountHeading(context, 'Choose your light.', 'Bright days, quieter evenings. A view that feels like you.'),
      for (final item in [('light','Light','Bright, calm and clear.',Icons.light_mode_outlined), ('dark','Dark','A softer view after sunset.',Icons.dark_mode_outlined), ('system','System','Follow your device appearance.',Icons.devices_outlined)])
        accountPanel(context, Semantics(selected: appearance.preference == item.$1, button: true, child: InkWell(
          borderRadius: BorderRadius.circular(18), onTap: busy ? null : () async {
            setState(() => busy = true);
            try { await context.read<ThemeProvider>().select(item.$1, sync: true); if (context.mounted) tell(context, 'Appearance saved to your account.'); }
            catch (e) { if (context.mounted) tell(context, e.toString()); }
            finally { if (mounted) setState(() => busy = false); }
          }, child: Padding(padding: const EdgeInsets.all(20), child: Row(children: [
            Container(width: 55, height: 65, decoration: BoxDecoration(color: item.$1 == 'dark' ? const Color(0xff173b2a) : const Color(0xffe8efdf), borderRadius: BorderRadius.circular(10)), child: Icon(item.$4, color: item.$1 == 'dark' ? const Color(0xffd5e3c4) : const Color(0xff234e35))),
            const SizedBox(width: 18), Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(item.$2, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 16)), const SizedBox(height: 7), Text(item.$3, style: TextStyle(fontSize: 12, color: Theme.of(context).colorScheme.onSurfaceVariant))])),
            Icon(appearance.preference == item.$1 ? Icons.check_circle : Icons.radio_button_unchecked, color: Theme.of(context).colorScheme.primary),
          ])))), padding: EdgeInsets.zero),
      if (busy) const LinearProgressIndicator(),
      const Padding(padding: EdgeInsets.only(top: 14), child: Text('Your choice is saved on this device and your signed-in Daksora account.', style: TextStyle(fontSize: 12, height: 1.7))),
    ]));
  }
}

class PreferencesScreen extends StatefulWidget {
  final String section;
  const PreferencesScreen({super.key, required this.section});
  @override
  State<PreferencesScreen> createState() => _PreferencesScreenState();
}
class _PreferencesScreenState extends State<PreferencesScreen> {
  Map<String, dynamic>? values;
  String? error;
  bool saving = false;
  static const groups = {
    'notifications': [('booking_updates','Booking updates','Show stay and payment updates in your inbox.'), ('login_alerts','Sign-in activity','Add an update when you sign in.'), ('offer_notifications','Travel inspiration','Show travel offers when available.')],
    'booking-alerts': [('booking_reminder','Upcoming stay card','Show your next confirmed stay on the dashboard.'), ('checkin_notifications','Check-in countdown','See how many days remain before your next stay.'), ('cancellation_alerts','Cancellation updates','Include cancellations in your inbox.')],
    'privacy': [('hide_email','Mask my email','Hide your full email address on the profile overview.'), ('show_booking_history','Recent bookings on website','Display recent stays on your website dashboard. All bookings remain in My bookings.')],
  };
  @override
  void initState() { super.initState(); load(); }
  Future<void> load() async {
    setState(() => error = null);
    try { final profile = await ApiService.getProfile(); if (mounted) setState(() => values = Map<String, dynamic>.from(profile['preferences'])); }
    catch (e) { if (mounted) setState(() => error = e.toString()); }
  }
  Future<void> save() async {
    setState(() => saving = true);
    try {
      await ApiService.updatePreferences({for (final item in groups[widget.section]!) item.$1: values![item.$1] == true});
      if (mounted) tell(context, 'Your preferences have been saved.');
    } catch (e) { if (mounted) tell(context, e.toString()); }
    finally { if (mounted) setState(() => saving = false); }
  }
  @override
  Widget build(BuildContext context) {
    final title = {'notifications':'Notification preferences', 'booking-alerts':'Booking alerts', 'privacy':'Privacy & display'}[widget.section]!;
    return Scaffold(appBar: AppBar(title: Text(title)), body: error != null ? failure(error, load) : values == null ? const Center(child: CircularProgressIndicator()) : ListView(padding: const EdgeInsets.all(24), children: [
      accountHeading(context, title, 'Personal touches for a better way to travel.'),
      accountPanel(context, Column(children: [for (final item in groups[widget.section]!) SwitchListTile.adaptive(contentPadding: const EdgeInsets.symmetric(horizontal: 18, vertical: 13), title: Text(item.$2, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)), subtitle: Padding(padding: const EdgeInsets.only(top: 7), child: Text(item.$3, style: const TextStyle(fontSize: 12, height: 1.6))), value: values![item.$1] == true, onChanged: saving ? null : (value) => setState(() => values![item.$1] = value))]), padding: EdgeInsets.zero),
      FilledButton.icon(onPressed: saving ? null : save, icon: const Icon(Icons.check, size: 18), label: Text(saving ? 'Saving…' : 'Save preferences')),
    ]));
  }
}

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});
  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}
class _NotificationsScreenState extends State<NotificationsScreen> {
  final List<Map<String, dynamic>> items = [];
  bool unread = false, loading = true, busy = false, hasNext = false;
  int page = 1, unreadCount = 0;
  String? error;
  @override
  void initState() { super.initState(); load(); }
  Future<void> load({bool more = false}) async {
    setState(() { loading = true; error = null; });
    try {
      final result = await ApiService.getNotifications(unread: unread, page: more ? page + 1 : 1);
      if (!mounted) return;
      setState(() {
        if (!more) items.clear();
        items.addAll((result['notifications'] as List).map((item) => Map<String, dynamic>.from(item)));
        page = result['page']; hasNext = result['has_next']; unreadCount = result['unread_count'];
      });
    } catch (e) { if (mounted) setState(() => error = e.toString()); }
    finally { if (mounted) setState(() => loading = false); }
  }
  Future<void> mark({int? id, String action = 'read'}) async {
    setState(() => busy = true);
    try { await ApiService.markNotification(id: id, action: action); if (mounted) await load(); }
    catch (e) { if (mounted) tell(context, e.toString()); }
    finally { if (mounted) setState(() => busy = false); }
  }
  String dateLabel(dynamic value) {
    final time = DateTime.tryParse(value.toString())?.toLocal();
    if (time == null) return '';
    return '${time.day.toString().padLeft(2,'0')}/${time.month.toString().padLeft(2,'0')}/${time.year}';
  }
  @override
  Widget build(BuildContext context) => Scaffold(appBar: AppBar(title: const Text('Notifications'), actions: [IconButton(tooltip: 'Notification preferences', icon: const Icon(Icons.tune), onPressed: () async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => const PreferencesScreen(section: 'notifications')));
    if (mounted) await load();
  })]), body: RefreshIndicator(onRefresh: () => load(), child: ListView(padding: const EdgeInsets.all(24), children: [
    accountHeading(context, 'Your updates.', 'Little details that keep your journey moving.'),
    Row(children: [Text('$unreadCount unread', style: TextStyle(color: Theme.of(context).colorScheme.primary, fontWeight: FontWeight.w600)), const Spacer(), TextButton(onPressed: busy || loading || unreadCount == 0 ? null : () => mark(action: 'read_all'), child: const Text('Mark all as read'))]),
    Wrap(spacing: 10, children: [ChoiceChip(label: const Text('All updates'), selected: !unread, onSelected: loading ? null : (_) { setState(() => unread = false); load(); }), ChoiceChip(label: const Text('Unread'), selected: unread, onSelected: loading ? null : (_) { setState(() => unread = true); load(); })]),
    const SizedBox(height: 22),
    if (loading) const Padding(padding: EdgeInsets.only(bottom: 20), child: LinearProgressIndicator()),
    if (error != null) accountPanel(context, Column(children: [Text(error!), const SizedBox(height: 12), OutlinedButton(onPressed: () => load(), child: const Text('Try again'))])),
    if (!loading && error == null && items.isEmpty) accountPanel(context, Column(children: [Icon(Icons.notifications_none, size: 38, color: Theme.of(context).colorScheme.primary), const SizedBox(height: 18), const Text('You’re all caught up.', style: TextStyle(fontSize: 19)), const SizedBox(height: 10), const Text('New travel and account updates will appear here.', textAlign: TextAlign.center, style: TextStyle(fontSize: 12, height: 1.7))])),
    for (final note in items) accountPanel(context, Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Row(crossAxisAlignment: CrossAxisAlignment.start, children: [Icon(note['type'] == 'booking' ? Icons.luggage_outlined : Icons.notifications_none, size: 20, color: Theme.of(context).colorScheme.primary), const SizedBox(width: 12), Expanded(child: Text(note['title'], style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14, height: 1.5))), if (note['is_read'] != true) Padding(padding: const EdgeInsets.only(top: 7, left: 8), child: Icon(Icons.circle, size: 7, color: Theme.of(context).colorScheme.primary))]),
      const SizedBox(height: 12), Text(note['message'], style: TextStyle(fontSize: 12, height: 1.8, color: Theme.of(context).colorScheme.onSurfaceVariant)), const SizedBox(height: 12),
      Row(children: [Expanded(child: Text('${dateLabel(note['created_at'])} · ${note['type']}', style: TextStyle(fontSize: 10, color: Theme.of(context).colorScheme.onSurfaceVariant))), TextButton(onPressed: busy || loading ? null : () => mark(id: note['id'] as int, action: note['is_read'] == true ? 'unread' : 'read'), child: Text(note['is_read'] == true ? 'Mark unread' : 'Mark as read', style: const TextStyle(fontSize: 11)))]),
    ])),
    if (hasNext && error == null) OutlinedButton(onPressed: loading ? null : () => load(more: true), child: const Text('Load more updates')),
  ])));
}
