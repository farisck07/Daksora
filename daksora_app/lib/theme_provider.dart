import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'services/api_service.dart';

class ThemeProvider extends ChangeNotifier {
  String _preference = 'system';
  String get preference => _preference;
  bool get isDark => _preference == 'dark';
  ThemeMode get currentTheme => switch (_preference) {
    'light' => ThemeMode.light,
    'dark' => ThemeMode.dark,
    _ => ThemeMode.system,
  };
  Future<void> load() async {
    final prefs = await SharedPreferences.getInstance();
    _preference = prefs.getString('daksora.theme') ?? 'system';
    notifyListeners();
  }
  Future<void> select(String value, {bool sync = false}) async {
    if (!['light', 'dark', 'system'].contains(value)) return;
    if (sync) await ApiService.updatePreferences({'theme_preference': value});
    _preference = value;
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('daksora.theme', value);
  }
  Future<void> toggleTheme() => select(isDark ? 'light' : 'dark', sync: true);
}
