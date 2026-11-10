import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import '../services/api_service.dart';

// Financial amounts are returned as INR strings. Never recalculate payable amounts in the app.
class PaymentSummaryCard extends StatefulWidget {
  final Map<String, dynamic> payment;
  const PaymentSummaryCard({super.key, required this.payment});
  @override
  State<PaymentSummaryCard> createState() => _PaymentSummaryCardState();
}

class _PaymentSummaryCardState extends State<PaymentSummaryCard> {
  bool busy = false;
  Future<void> open(String key) async {
    if (busy) return;
    setState(() => busy = true);
    try {
      // Refresh short-lived signed checkout/receipt URLs before opening the browser.
      final latest = await ApiService.getPayment(widget.payment['id'] as int);
      final value = latest[key]?.toString();
      if (value == null || value.isEmpty) throw ApiException('A receipt is available after successful payment verification.');
      final uri = Uri.parse(value);
      final base = Uri.parse(ApiService.baseUrl);
      if (uri.host != base.host || uri.port != base.port || uri.scheme != base.scheme) throw ApiException('The payment URL does not match your Daksora server.');
      if (!await launchUrl(uri, mode: LaunchMode.externalApplication)) throw ApiException('Could not open your browser.');
    } catch (error) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString())));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.payment;
    final paid = ['advance_paid', 'paid_in_full'].contains(p['payment_status']) && p['booking_status'] != 'cancelled';
    final transactions = (p['transactions'] as List?) ?? const [];
    final colors = Theme.of(context).colorScheme;
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 16),
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(color: colors.surfaceContainerLow, border: Border.all(color: colors.outlineVariant), borderRadius: BorderRadius.circular(16)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(p['payment_status_label']?.toString() ?? 'Pending', style: TextStyle(color: colors.primary, fontWeight: FontWeight.w700)),
        const SizedBox(height: 14),
        Text('Total booking: ₹${p['final_amount']}'),
        Text('Paid online: ₹${p['amount_paid']}'),
        const SizedBox(height: 8),
        Text('${p['due_label']}: ₹${p['due_to_provider']}', style: const TextStyle(fontWeight: FontWeight.w700)),
        if (paid) Padding(padding: const EdgeInsets.only(top: 12), child: Text(p['payment_type']=='advance'
          ? 'Pay this balance directly to the provider under your booking terms. It is not an online balance due to Daksora.'
          : 'Paid in Full. The provider must collect ₹0 from you for this booking.')),
        if (p['booking_status']=='cancelled') Text('Booking cancelled. Refund processed: ₹${p['refund_amount']}. Open booking details for the refund review status.'),
        if (p['payment_status']=='review') const Padding(padding: EdgeInsets.only(top: 12), child: Text('Your captured payment needs a booking review. Contact support and do not pay again.')),
        const SizedBox(height: 14),
        Wrap(spacing: 10, runSpacing: 8, children: [
          OutlinedButton.icon(onPressed: busy ? null : () => open('checkout_url'), icon: const Icon(Icons.open_in_new, size: 18), label: Text(paid || p['booking_status']=='cancelled' ? 'Booking details' : 'Review booking & pay')),
          if (p['receipt_url'] != null) OutlinedButton.icon(onPressed: busy ? null : () => open('receipt_url'), icon: const Icon(Icons.receipt_long_outlined, size: 18), label: const Text('Receipt')),
        ]),
        if (transactions.isNotEmpty) ExpansionTile(tilePadding: EdgeInsets.zero, title: const Text('Payment history'), children: [
          for (final raw in transactions) Builder(builder: (_) {
            final tx = Map<String, dynamic>.from(raw as Map);
            return ListTile(contentPadding: EdgeInsets.zero, title: Text('₹${tx['amount']} · ${tx['status']}'), subtitle: SelectableText('${tx['method']} · ${tx['paid_at'] ?? tx['created_at']}\nPayment: ${tx['payment_id'] ?? 'Not recorded'}\nOrder: ${tx['order_id']}'));
          }),
        ]),
      ]),
    );
  }
}

class PaymentHistoryScreen extends StatefulWidget {
  const PaymentHistoryScreen({super.key});
  @override
  State<PaymentHistoryScreen> createState() => _PaymentHistoryScreenState();
}

class _PaymentHistoryScreenState extends State<PaymentHistoryScreen> with WidgetsBindingObserver {
  List<dynamic> payments = [];
  int page = 0, pages = 1;
  bool loading = false;
  String? error;
  @override
  void initState() { super.initState(); WidgetsBinding.instance.addObserver(this); load(reset: true); }
  @override
  void dispose() { WidgetsBinding.instance.removeObserver(this); super.dispose(); }
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) { if (state==AppLifecycleState.resumed && mounted) load(reset: true); }
  Future<void> load({bool reset = false}) async {
    if (loading) return;
    setState(() { loading=true; error=null; });
    try {
      final result = await ApiService.getPayments(page: reset ? 1 : page+1);
      if (mounted) setState(() {
        payments = reset ? List<dynamic>.from(result['payments'] as List) : [...payments, ...result['payments'] as List];
        page=result['page'] as int; pages=result['pages'] as int;
      });
    } catch (e) { if (mounted) setState(() => error=e.toString()); }
    finally { if (mounted) setState(() => loading=false); }
  }
  @override
  Widget build(BuildContext context) => Scaffold(appBar: AppBar(title: const Text('Payments & receipts')), body: RefreshIndicator(
    onRefresh: () => load(reset: true), child: ListView(physics: const AlwaysScrollableScrollPhysics(), padding: const EdgeInsets.all(24), children: [
      Text('Every journey, accounted for.', style: Theme.of(context).textTheme.headlineMedium),
      const SizedBox(height: 12), const Text('Your stays and packages. Pull down to refresh after payment.'), const SizedBox(height: 22),
      if (error != null) Column(children: [Text(error!), TextButton(onPressed: () => load(reset:true), child: const Text('Retry'))]),
      if (!loading && payments.isEmpty && error==null) const Text('No bookings yet.'),
      for (final raw in payments) Builder(builder: (_) {
        final p=Map<String,dynamic>.from(raw as Map);
        return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(p['title'].toString(), style: Theme.of(context).textTheme.titleLarge), Text(p['reference'].toString()), PaymentSummaryCard(payment:p), const SizedBox(height:20)]);
      }),
      if (loading) const Center(child: CircularProgressIndicator()),
      if (!loading && page<pages) OutlinedButton(onPressed: () => load(), child: const Text('Load more')),
    ]),
  ));
}
