import 'dart:io';
import 'dart:convert';
import 'package:flutter/foundation.dart' show kIsWeb, debugPrint;
import 'package:http/http.dart' as http;
import '../models/medication.dart';

class ApiService {
  // ⚡ Change this IP to your laptop's WiFi IP (run: ipconfig)
  static const String _localIp = '192.168.222.211';

  static String get baseUrl {
    if (kIsWeb) return 'http://127.0.0.1:8000';
    // Physical device uses WiFi IP, emulator uses 10.0.2.2
    return 'http://$_localIp:8000';
  }

  // ── Authentication ──────────────────────────────────────

  static Future<Map<String, dynamic>?> registerUser(
    String name,
    String email,
    String role,
  ) async {
    try {
      final res = await http.post(
        Uri.parse('$baseUrl/api/register'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'name': name, 'email': email, 'role': role}),
      );
      debugPrint('[API] registerUser status: ${res.statusCode}');
      if (res.statusCode == 200) {
        return jsonDecode(res.body);
      }
    } catch (e) {
      debugPrint('[API] registerUser error: $e');
    }
    return null;
  }

  static Future<Map<String, dynamic>?> linkPatient(String patientEmail) async {
    try {
      final res = await http.post(
        Uri.parse('$baseUrl/api/link-patient'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'patient_username': patientEmail}),
      );
      debugPrint('[API] linkPatient status: ${res.statusCode}');
      if (res.statusCode == 200) {
        return jsonDecode(res.body);
      }
    } catch (e) {
      debugPrint('[API] linkPatient error: $e');
    }
    return null;
  }

  static Future<Map<String, dynamic>?> getUserInfo(int userId) async {
    try {
      final res = await http.get(Uri.parse('$baseUrl/api/user/$userId'));
      debugPrint('[API] getUserInfo status: ${res.statusCode}');
      if (res.statusCode == 200) {
        return jsonDecode(res.body);
      }
    } catch (e) {
      debugPrint('[API] getUserInfo error: $e');
    }
    return null;
  }

  // ── Medications ──────────────────────────────────────

  static Future<List<Medication>> fetchMedications() async {
    try {
      final res = await http.get(Uri.parse('$baseUrl/api/medications'));
      if (res.statusCode == 200) {
        final List data = jsonDecode(res.body);
        return data.map((e) => Medication.fromJson(e)).toList();
      }
    } catch (e) {
      debugPrint('[API] fetchMedications error: $e');
    }
    return [];
  }

  static Future<Medication?> addMedication(
    String name,
    String dosage,
    String time, {
    int stockLeft = 0,
  }) async {
    try {
      final res = await http
          .post(
            Uri.parse('$baseUrl/api/medications'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'name': name,
              'dosage': dosage,
              'time': time,
              'stock_left': stockLeft,
              'user_id': 1,
            }),
          )
          .timeout(const Duration(seconds: 5));
      if (res.statusCode == 200) {
        return Medication.fromJson(jsonDecode(res.body));
      }
    } catch (e) {
      debugPrint('[API] addMedication error: $e');
    }
    return null;
  }

  static Future<Medication?> updateMedication(
    int medId,
    String name,
    String dosage,
    String time, {
    int stockLeft = 0,
  }) async {
    try {
      final res = await http.put(
        Uri.parse('$baseUrl/api/medications/$medId'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'name': name,
          'dosage': dosage,
          'time': time,
          'stock_left': stockLeft,
        }),
      );
      if (res.statusCode == 200) {
        return Medication.fromJson(jsonDecode(res.body));
      }
    } catch (e) {
      debugPrint('[API] updateMedication error: $e');
    }
    return null;
  }

  static Future<bool> deleteMedication(int medId) async {
    try {
      final res = await http.delete(
        Uri.parse('$baseUrl/api/medications/$medId'),
      );
      return res.statusCode == 200;
    } catch (e) {
      debugPrint('[API] deleteMedication error: $e');
      return false;
    }
  }

  // ── Dose Logging ─────────────────────────────────────

  static Future<bool> logDose(int medicationId, String status) async {
    try {
      final res = await http.post(
        Uri.parse('$baseUrl/api/doses'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'medication_id': medicationId,
          'user_id': 1,
          'status': status,
          'scheduled_time': DateTime.now().toIso8601String(),
        }),
      );
      debugPrint('[API] logDose status: ${res.statusCode}');
      debugPrint('[API] logDose response: ${res.body}');
      return res.statusCode == 200;
    } catch (e) {
      debugPrint('[API] logDose error: $e');
      return false;
    }
  }

  static Future<List<Map<String, dynamic>>> fetchTodayDoses() async {
    try {
      final res = await http.get(Uri.parse('$baseUrl/api/doses/today'));
      debugPrint('[API] fetchTodayDoses status: ${res.statusCode}');
      if (res.statusCode == 200) {
        final List data = jsonDecode(res.body);
        debugPrint('[API] fetchTodayDoses received ${data.length} doses');
        for (final dose in data) {
          debugPrint('[API] dose: $dose');
        }
        return data.map((e) => Map<String, dynamic>.from(e as Map)).toList();
      } else {
        debugPrint(
          '[API] fetchTodayDoses error: ${res.statusCode} ${res.body}',
        );
      }
    } catch (e) {
      debugPrint('[API] fetchTodayDoses exception: $e');
    }
    return [];
  }

  // ── Dashboard Stats ──────────────────────────────────

  static Future<Map<String, dynamic>> fetchDashboard() async {
    try {
      final res = await http.get(Uri.parse('$baseUrl/api/dashboard'));
      if (res.statusCode == 200) {
        return jsonDecode(res.body);
      }
    } catch (e) {
      debugPrint('[API] fetchDashboard error: $e');
    }
    return {
      'adherence_rate': 0.0,
      'total_doses': 0,
      'taken': 0,
      'missed': 0,
      'prediction': null,
    };
  }

  // ── Authentication ───────────────────────────────────

  static Future<Map<String, dynamic>?> register(
    String username,
    String name,
    String email,
    String password,
    String role,
  ) async {
    try {
      final res = await http.post(
        Uri.parse('$baseUrl/api/register'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'username': username,
          'name': name,
          'email': email,
          'password': password,
          'role': role,
        }),
      );
      if (res.statusCode == 200) {
        return jsonDecode(res.body);
      }
    } catch (e) {
      debugPrint('[API] register error: $e');
    }
    return null;
  }

  static Future<Map<String, dynamic>?> login(String email, String password) async {
    try {
      final res = await http.post(
        Uri.parse('$baseUrl/api/login'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'email': email, 'password': password}),
      );
      if (res.statusCode == 200) {
        return jsonDecode(res.body);
      }
    } catch (e) {
      debugPrint('[API] login error: $e');
    }
    return null;
  }

  // ── Meds ─────────────────────────────────────────────

  static Future<String> sendChat(String message) async {
    try {
      final res = await http.post(
        Uri.parse('$baseUrl/api/chat'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'message': message}),
      );
      if (res.statusCode == 200) {
        final data = jsonDecode(res.body);
        return data['response'] ?? 'No response received.';
      }
      return '⚠️ Server error (${res.statusCode}). Please try again.';
    } catch (e) {
      debugPrint('[API] sendChat error: $e');
      return '⚠️ Could not connect to the server. Is the backend running?';
    }
  }

  // ── ML Prediction ────────────────────────────────────

  static Future<Map<String, dynamic>?> fetchPrediction() async {
    try {
      final res = await http.get(Uri.parse('$baseUrl/api/predict?user_id=1'));
      if (res.statusCode == 200) {
        return jsonDecode(res.body);
      }
    } catch (e) {
      debugPrint('[API] fetchPrediction error: $e');
    }
    return null;
  }

  // ── CSV Report Export ────────────────────────────────

  static Future<String?> downloadReport() async {
    try {
      final res = await http.get(Uri.parse('$baseUrl/api/report/csv'));
      if (res.statusCode == 200) {
        // Return CSV content
        return res.body;
      }
      debugPrint('[API] downloadReport error: Status ${res.statusCode}');
      return null;
    } catch (e) {
      debugPrint('[API] downloadReport error: $e');
      return null;
    }
  }

  // ── Inventory Management ─────────────────────────────

  static Future<Map<String, dynamic>?> takeMedicationWithStock(
    int medicationId,
  ) async {
    try {
      final res = await http.post(
        Uri.parse('$baseUrl/api/medications/$medicationId/take'),
        headers: {'Content-Type': 'application/json'},
      );
      debugPrint('[API] takeMedicationWithStock status: ${res.statusCode}');
      if (res.statusCode == 200) {
        final data = jsonDecode(res.body);
        debugPrint('[API] takeMedicationWithStock: $data');
        return data;
      }
      return null;
    } catch (e) {
      debugPrint('[API] takeMedicationWithStock error: $e');
      return null;
    }
  }

  static Future<Map<String, dynamic>?> refillMedication(
    int medicationId,
    int newStock,
  ) async {
    try {
      final res = await http.put(
        Uri.parse('$baseUrl/api/medications/$medicationId/refill'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'new_stock': newStock}),
      );
      debugPrint('[API] refillMedication status: ${res.statusCode}');
      if (res.statusCode == 200) {
        final data = jsonDecode(res.body);
        debugPrint('[API] refillMedication: $data');
        return data;
      }
      return null;
    } catch (e) {
      debugPrint('[API] refillMedication error: $e');
      return null;
    }
  }

  // ── AI Prescription Extraction ────────────────────────
  static Future<Map<String, dynamic>?> extractPrescription(File imageFile) async {
    try {
      final request = http.MultipartRequest(
        'POST',
        Uri.parse('$baseUrl/api/extract-prescription'),
      );
      request.files.add(
        await http.MultipartFile.fromPath('file', imageFile.path),
      );
      final res = await request.send();
      if (res.statusCode == 200) {
        final respStr = await res.stream.bytesToString();
        return jsonDecode(respStr);
      }
      debugPrint('[API] extractPrescription error: Status ${res.statusCode}');
    } catch (e) {
      debugPrint('[API] extractPrescription exception: $e');
    }
    return null;
  }

  // Private constructor to prevent instantiation
  ApiService._();
}
