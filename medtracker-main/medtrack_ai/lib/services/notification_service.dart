import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;
import 'package:timezone/timezone.dart' as tz;

class NotificationService {
  // ── Singleton ──────────────────────────────────────────
  NotificationService._();
  static final NotificationService _instance = NotificationService._();
  factory NotificationService() => _instance;

  final FlutterLocalNotificationsPlugin _plugin =
      FlutterLocalNotificationsPlugin();
  bool _initialized = false;

  // ── Initialize ─────────────────────────────────────────
  Future<void> init() async {
    if (_initialized) return;

    // Initialize timezone data
    tzdata.initializeTimeZones();
    tz.setLocalLocation(tz.getLocation('Asia/Kolkata'));

    // Android init settings
    const androidSettings = AndroidInitializationSettings(
      '@mipmap/ic_launcher',
    );

    const initSettings = InitializationSettings(android: androidSettings);

    await _plugin.initialize(
      initSettings,
      onDidReceiveNotificationResponse: _onNotificationTap,
    );

    // Request Android 13+ notification permission
    await _plugin
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >()
        ?.requestNotificationsPermission();

    // Request exact alarm permission (Android 14+)
    await _plugin
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >()
        ?.requestExactAlarmsPermission();

    _initialized = true;
    debugPrint('[NotificationService] Initialized ✅');
  }

  // ── Schedule a medication notification ─────────────────
  Future<void> scheduleMedicineNotification({
    required int id,
    required String tabletName,
    required String dosage,
    required TimeOfDay time,
  }) async {
    if (!_initialized) await init();

    // Build the scheduled DateTime for today (or tomorrow if the time already passed)
    final now = tz.TZDateTime.now(tz.local);
    var scheduledDate = tz.TZDateTime(
      tz.local,
      now.year,
      now.month,
      now.day,
      time.hour,
      time.minute,
    );

    // If the scheduled time is already past today, schedule for tomorrow
    if (scheduledDate.isBefore(now)) {
      scheduledDate = scheduledDate.add(const Duration(days: 1));
    }

    // Notification details
    const androidDetails = AndroidNotificationDetails(
      'medtrack_reminders',
      'Medication Reminders',
      channelDescription: 'Notifications for scheduled medication reminders',
      importance: Importance.high,
      priority: Priority.high,
      icon: '@mipmap/ic_launcher',
      playSound: true,
      enableVibration: true,
      styleInformation: BigTextStyleInformation(''),
    );

    const details = NotificationDetails(android: androidDetails);

    await _plugin.zonedSchedule(
      id,
      '💊 Time for your medicine!',
      'Take $tabletName ($dosage) now',
      scheduledDate,
      details,
      androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
      uiLocalNotificationDateInterpretation:
          UILocalNotificationDateInterpretation.absoluteTime,
      matchDateTimeComponents:
          DateTimeComponents.time, // Repeat daily at same time
    );

    debugPrint(
      '[NotificationService] Scheduled: $tabletName at ${time.hour}:${time.minute.toString().padLeft(2, "0")} (id=$id)',
    );
  }

  // ── Cancel a notification ──────────────────────────────
  Future<void> cancelNotification(int id) async {
    await _plugin.cancel(id);
  }

  // ── Cancel all ─────────────────────────────────────────
  Future<void> cancelAll() async {
    await _plugin.cancelAll();
  }

  // ── Show an instant test notification ──────────────────
  Future<void> showTestNotification() async {
    if (!_initialized) await init();

    const androidDetails = AndroidNotificationDetails(
      'medtrack_reminders',
      'Medication Reminders',
      channelDescription: 'Notifications for scheduled medication reminders',
      importance: Importance.high,
      priority: Priority.high,
      icon: '@mipmap/ic_launcher',
    );

    const details = NotificationDetails(android: androidDetails);

    await _plugin.show(
      99999,
      '💊 MedTrack AI',
      'Notifications are working! Your reminders are set.',
      details,
    );
  }

  // ── Show instant notification (for low stock alerts, etc) ───
  Future<void> showNotification({
    required String title,
    required String body,
    int id = 99998,
  }) async {
    if (!_initialized) await init();

    const androidDetails = AndroidNotificationDetails(
      'medtrack_alerts',
      'MedTrack Alerts',
      channelDescription: 'Alerts and important notifications',
      importance: Importance.high,
      priority: Priority.high,
      icon: '@mipmap/ic_launcher',
      playSound: true,
      enableVibration: true,
    );

    const details = NotificationDetails(android: androidDetails);

    await _plugin.show(id, title, body, details);

    debugPrint('[NotificationService] Showed notification: $title - $body');
  }

  // ── Handle notification tap ────────────────────────────
  static void _onNotificationTap(NotificationResponse response) {
    debugPrint(
      '[NotificationService] Notification tapped: ${response.payload}',
    );
  }
}

// Global navigator key for context-free navigation (optional)
final GlobalKey<NavigatorState> navigatorKey = GlobalKey<NavigatorState>();
