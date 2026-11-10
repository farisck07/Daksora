import 'package:shared_preferences/shared_preferences.dart';

class FavoritesService {
  static const String key = "favorite_resorts";

  static Future<List<String>> getFavorites() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getStringList(key) ?? [];
  }

  static Future<bool> isFavorite(int resortId) async {
    final favorites = await getFavorites();
    return favorites.contains(resortId.toString());
  }

  static Future<void> toggleFavorite(int resortId) async {
    final prefs = await SharedPreferences.getInstance();
    final favorites = prefs.getStringList(key) ?? [];

    final id = resortId.toString();

    if (favorites.contains(id)) {
      favorites.remove(id);
    } else {
      favorites.add(id);
    }

    await prefs.setStringList(key, favorites);
  }

  static Future<void> removeFavorite(int resortId) async {
    final prefs = await SharedPreferences.getInstance();
    final favorites = prefs.getStringList(key) ?? [];

    favorites.remove(resortId.toString());

    await prefs.setStringList(key, favorites);
  }

  static Future<void> clearFavorites() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(key);
  }
}
