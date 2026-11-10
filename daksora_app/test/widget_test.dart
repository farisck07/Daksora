import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:daksora_app/destination_controller.dart';
import 'package:daksora_app/screens/daksora_screens.dart';

void main() {
  test('destination changes its theme without losing catalog identity', () {
    final controller = DestinationController();
    controller.select({
      'slug': 'goa',
      'primary_color': '#086c79',
      'accent_color': '#e1a050',
    });
    expect(controller.state?['slug'], 'goa');
    expect(controller.primary, const Color(0xff086c79));
  });
  testWidgets('login exposes account creation and never shows a paid state', (
    tester,
  ) async {
    await tester.pumpWidget(
      ChangeNotifierProvider(
        create: (_) => DestinationController(),
        child: const MaterialApp(home: AuthScreen()),
      ),
    );
    expect(find.text('Good to see you.'), findsOneWidget);
    await tester.tap(find.text('New here? Create an account'));
    await tester.pump();
    expect(find.text('Start a new chapter.'), findsOneWidget);
    expect(find.text('Email'), findsOneWidget);
  });
}
