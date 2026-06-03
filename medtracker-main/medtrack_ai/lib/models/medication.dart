class Medication {
  final int id;
  final String name;
  final String dosage;
  final String time;
  final int userId;
  final int stockLeft;

  Medication({
    required this.id,
    required this.name,
    required this.dosage,
    required this.time,
    required this.userId,
    this.stockLeft = 0,
  });

  factory Medication.fromJson(Map<String, dynamic> json) {
    return Medication(
      id: json['id'] ?? 0,
      name: json['name'] ?? '',
      dosage: json['dosage'] ?? '',
      time: json['time'] ?? '',
      userId: json['user_id'] ?? 1,
      stockLeft: json['stock_left'] ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
    'name': name,
    'dosage': dosage,
    'time': time,
    'user_id': userId,
    'stock_left': stockLeft,
  };
}
