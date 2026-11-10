import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class ApiException implements Exception {
  final String message;
  final int status;
  ApiException(this.message, [this.status = 0]);
  @override
  String toString() => message;
}

class ApiService {
  static const baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000',
  );
  static const _storage = FlutterSecureStorage();
  static Future<void>? _refreshing;
  static Future<String?> getToken() => _storage.read(key: 'access_token');
  static Future<Map<String, String>> authHeaders() async {
    final token = await getToken();
    return {
      'Content-Type': 'application/json',
      if (token != null) 'Authorization': 'Bearer $token',
    };
  }

  static String fixImageUrl(dynamic value) {
    final url = value?.toString() ?? '';
    if (url.isEmpty) return '';
    return Uri.parse(baseUrl).resolve(url).toString();
  }

  static Future<void> _refresh() async {
    final refresh = await _storage.read(key: 'refresh_token');
    if (refresh == null) throw ApiException('Please sign in again.', 401);
    final response = await http
        .post(
          Uri.parse('$baseUrl/api/token/refresh/'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'refresh': refresh}),
        )
        .timeout(const Duration(seconds: 20));
    if (response.statusCode != 200) {
      await logout();
      throw ApiException('Your session expired. Please sign in again.', 401);
    }
    await _storage.write(
      key: 'access_token',
      value: jsonDecode(response.body)['access'],
    );
  }

  static Future<dynamic> request(
    String path, {
    Map<String, dynamic>? body,
    bool auth = false,
    bool retry = true,
  }) async {
    final uri = Uri.parse('$baseUrl$path');
    final headers = auth
        ? await authHeaders()
        : {'Content-Type': 'application/json'};
    http.Response response;
    try {
      response =
          await (body == null
                  ? http.get(uri, headers: headers)
                  : http.post(uri, headers: headers, body: jsonEncode(body)))
              .timeout(const Duration(seconds: 25));
    } catch (_) {
      throw ApiException(
        'Could not reach Daksora. Check your connection and API server address.',
      );
    }
    if (response.statusCode == 401 && auth && retry) {
      try {
        _refreshing ??= _refresh();
        await _refreshing;
      } finally {
        _refreshing = null;
      }
      return request(path, body: body, auth: auth, retry: false);
    }
    dynamic data;
    try {
      data = jsonDecode(response.body);
    } catch (_) {
      throw ApiException(
        'The server returned an unexpected response.',
        response.statusCode,
      );
    }
    if (response.statusCode >= 400) {
      throw ApiException(
        data is Map
            ? (data['message'] ?? data['detail'] ?? 'Request failed.')
                  .toString()
            : 'Request failed.',
        response.statusCode,
      );
    }
    return data;
  }

  static Future<Map<String, dynamic>> _saveLogin(dynamic data) async {
    final result = Map<String, dynamic>.from(data as Map);
    if (result['success'] == true) {
      await _storage.write(key: 'access_token', value: result['access']);
      await _storage.write(key: 'refresh_token', value: result['refresh']);
    }
    return result;
  }

  static Future<Map<String, dynamic>> login(
    String username,
    String password,
  ) async => _saveLogin(
    await request(
      '/api/login/',
      body: {'username': username, 'password': password},
    ),
  );
  static Future<Map<String, dynamic>> register(
    String username,
    String email,
    String password,
  ) async => _saveLogin(
    await request(
      '/api/register/',
      body: {'username': username, 'email': email, 'password': password},
    ),
  );
  static Future<void> logout() async {
    await _storage.delete(key: 'access_token');
    await _storage.delete(key: 'refresh_token');
  }

  static Future<List<dynamic>> getStates() async =>
      (await request('/api/states/'))['states'] as List<dynamic>;
  static Future<Map<String, dynamic>> selectState(String slug) async =>
      Map<String, dynamic>.from(
        await request('/api/select-state/', body: {'state': slug}, auth: true),
      );
  static Future<List<dynamic>> getResorts({String? state}) async =>
      (await request(
            '/api/resorts/${state == null ? '' : '?state=${Uri.encodeQueryComponent(state)}'}',
          ))['resorts']
          as List<dynamic>;
  static Future<List<dynamic>> getPlaces(String state) async =>
      (await request(
            '/api/places/?state=${Uri.encodeQueryComponent(state)}',
          ))['places']
          as List<dynamic>;
  static Future<List<dynamic>> getPackages(String state) async =>
      (await request('/api/packages/?state=${Uri.encodeQueryComponent(state)}'))['packages'] as List<dynamic>;
  static Future<Map<String, dynamic>> getPackage(String slug) async =>
      Map<String, dynamic>.from(await request('/api/packages/${Uri.encodeComponent(slug)}/'));
  static Future<List<dynamic>> getGuides(String state) async =>
      (await request('/api/guides/?state=${Uri.encodeQueryComponent(state)}'))['guides'] as List<dynamic>;
  static Future<Map<String, dynamic>> estimatePackage(String slug, Map<String, dynamic> data) async =>
      Map<String, dynamic>.from(await request('/api/packages/${Uri.encodeComponent(slug)}/estimate/', body:data));
  static Future<Map<String, dynamic>> requestPackage(Map<String, dynamic> data) async =>
      Map<String, dynamic>.from(await request('/api/package-requests/', body:data, auth:true));
  static Future<List<dynamic>> getPackageRequests() async =>
      (await request('/api/package-requests/', auth:true))['requests'] as List<dynamic>;
  static Future<Map<String, dynamic>> getProfile() async =>
      Map<String, dynamic>.from(await request('/api/profile/', auth: true));
  static Future<Map<String, dynamic>> updateProfile(Map<String, dynamic> data) async =>
      Map<String, dynamic>.from(await request('/api/profile/', auth: true, body: data));
  static Future<Map<String, dynamic>> getDashboard() async =>
      Map<String, dynamic>.from(await request('/api/account/dashboard/', auth: true));
  static Future<Map<String, dynamic>> updatePreferences(Map<String, dynamic> data) async =>
      Map<String, dynamic>.from(await request('/api/account/preferences/', auth: true, body: data));
  static Future<Map<String, dynamic>> getNotifications({bool unread = false, int page = 1}) async =>
      Map<String, dynamic>.from(await request('/api/notifications/?page=$page${unread ? '&filter=unread' : ''}', auth: true));
  static Future<void> markNotification({int? id, String action = 'read'}) async {
    await request('/api/notifications/', auth: true, body: {'action':action, if (id != null) 'id':id});
  }
  static Future<Map<String, dynamic>> getPayments({int page = 1}) async =>
      Map<String, dynamic>.from(await request('/api/payments/?page=$page', auth: true));
  static Future<Map<String, dynamic>> getPayment(int id) async =>
      Map<String, dynamic>.from(await request('/api/payments/$id/', auth: true));
  static Future<List<dynamic>> getBookings() async =>
      await request('/api/bookings/', auth: true) as List<dynamic>;
  static Future<Map<String, dynamic>> cancelBooking(int id) async =>
      Map<String, dynamic>.from(
        await request('/api/bookings/$id/cancel/', auth: true, body: {}),
      );
  static Future<Map<String, dynamic>> createBooking({
    required int resortId,
    required int roomTypeId,
    required String checkIn,
    required String checkOut,
    required int adults,
    required int children,
    String paymentMethod = 'razorpay',
    String paymentType = 'full',
    String coupon = '',
  }) async {
    return Map<String, dynamic>.from(
      await request(
        '/api/create-booking/',
        auth: true,
        body: {
          'resort_id': resortId,
          'room_type_id': roomTypeId,
          'check_in': checkIn,
          'check_out': checkOut,
          'adults': adults,
          'children': children,
          'payment_type': paymentType,
          'coupon_code': coupon,
        },
      ),
    );
  }
}
