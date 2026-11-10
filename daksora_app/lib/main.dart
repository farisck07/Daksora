import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'destination_controller.dart';
import 'theme_provider.dart';
import 'screens/daksora_screens.dart';
export 'screens/daksora_screens.dart' show HomeScreen;

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final appearance = ThemeProvider();
  await appearance.load();
  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => DestinationController()),
        ChangeNotifierProvider.value(value: appearance),
      ],
      child: const MyApp(),
    ),
  );
}

class AppColors {
  static const tealDark = Color(0xff073b3f),
      teal = Color(0xff12554c),
      tealSoft = Color(0xff0f4c5c),
      gold = Color(0xffd4a84a),
      ivory = Color(0xfff7f6ef),
      textDark = Color(0xff18332e),
      muted = Color(0xff66726c);
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});
  @override
  Widget build(BuildContext context) {
    ThemeData theme(Brightness brightness) => ThemeData(
      useMaterial3: true,
      fontFamilyFallback: const [
        'Daksora malayalam',
        'Daksora tamil',
        'Daksora telugu',
        'Daksora kannada',
        'Daksora devanagari',
      ],
      brightness: brightness,
      scaffoldBackgroundColor: brightness == Brightness.light
          ? const Color(0xfff5f6f0)
          : const Color(0xff091c17),
      colorScheme: ColorScheme.fromSeed(
        seedColor: const Color(0xff185b47),
        brightness: brightness,
        primary: brightness == Brightness.light ? const Color(0xff185b47) : const Color(0xffb4d8ad),
        onPrimary: brightness == Brightness.light ? Colors.white : const Color(0xff173b2a),
        surface: brightness == Brightness.light ? Colors.white : const Color(0xff102820),
        onSurface: brightness == Brightness.light ? const Color(0xff183b31) : const Color(0xffedf4eb),
        onSurfaceVariant: brightness == Brightness.light ? const Color(0xff60746a) : const Color(0xffafc0b4),
        outlineVariant: brightness == Brightness.light ? const Color(0xffdce5d9) : const Color(0xff2b463a),
      ),
      appBarTheme: const AppBarTheme(
        centerTitle: false,
        scrolledUnderElevation: 0,
      ),
      inputDecorationTheme: const InputDecorationTheme(
        border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(12))),
        contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 17),
        filled: true,
      ),
      filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(
        minimumSize: const Size(48, 48),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      )),
      outlinedButtonTheme: OutlinedButtonThemeData(style: OutlinedButton.styleFrom(
        minimumSize: const Size(48, 48),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      )),
      navigationBarTheme: const NavigationBarThemeData(height: 76),
    );
    return MaterialApp(
      title: 'Daksora',
      debugShowCheckedModeBanner: false,
      theme: theme(Brightness.light),
      darkTheme: theme(Brightness.dark),
      themeMode: context.watch<ThemeProvider>().currentTheme,
      home: const SessionGate(),
    );
  }
}
