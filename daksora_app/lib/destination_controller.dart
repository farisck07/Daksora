import 'package:flutter/material.dart';

class DestinationController extends ChangeNotifier {
  Map<String, dynamic>? state;
  void select(Map<String, dynamic>? value) {
    state = value;
    notifyListeners();
  }

  Color get primary {
    final hex =
        state?['primary_color']?.toString().replaceAll('#', '') ?? '12554c';
    return Color(int.tryParse('ff$hex', radix: 16) ?? 0xff12554c);
  }

  Color get accent {
    final hex =
        state?['accent_color']?.toString().replaceAll('#', '') ?? 'd4a84a';
    return Color(int.tryParse('ff$hex', radix: 16) ?? 0xffd4a84a);
  }
}
