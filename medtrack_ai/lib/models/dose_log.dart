class DoseLog {
  final int id;
  final int medicationId;
  final int userId;
  final String status; // "taken" or "missed"
  final String scheduledTime;

  DoseLog({
    required this.id,
    required this.medicationId,
    required this.userId,
    required this.status,
    required this.scheduledTime,
  });

  factory DoseLog.fromJson(Map<String, dynamic> json) {
    return DoseLog(
      id: json['id'] ?? 0,
      medicationId: json['medication_id'] ?? 0,
      userId: json['user_id'] ?? 1,
      status: json['status'] ?? 'missed',
      scheduledTime: json['scheduled_time'] ?? '',
    );
  }
}
