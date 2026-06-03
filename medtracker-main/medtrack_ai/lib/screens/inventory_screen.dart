import 'package:flutter/material.dart';
import '../models/medication.dart';
import '../services/api_service.dart';

class InventoryScreen extends StatefulWidget {
  const InventoryScreen({super.key});

  @override
  State<InventoryScreen> createState() => _InventoryScreenState();
}

class _InventoryScreenState extends State<InventoryScreen> {
  List<Medication> medications = [];
  bool isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadMedications();
  }

  Future<void> _loadMedications() async {
    setState(() => isLoading = true);
    medications = await ApiService.fetchMedications();
    setState(() => isLoading = false);
  }

  Future<void> _showRefillDialog(Medication med) async {
    final TextEditingController controller = TextEditingController(
      text: med.stockLeft.toString(),
    );

    showDialog(
      context: context,
      builder:
          (dialogContext) => AlertDialog(
            title: Text('Refill ${med.name}'),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text('Current stock: ${med.stockLeft} doses'),
                const SizedBox(height: 16),
                TextField(
                  controller: controller,
                  keyboardType: TextInputType.number,
                  decoration: InputDecoration(
                    labelText: 'New stock count',
                    border: OutlineInputBorder(),
                  ),
                ),
              ],
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(dialogContext),
                child: const Text('Cancel'),
              ),
              FilledButton(
                onPressed: () async {
                  final newStock =
                      int.tryParse(controller.text) ?? med.stockLeft;
                  final result = await ApiService.refillMedication(
                    med.id,
                    newStock,
                  );
                  if (result != null) {
                    if (!dialogContext.mounted) return;
                    Navigator.pop(dialogContext);
                    await _loadMedications();
                    if (!mounted) return;
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(
                        content: Text(
                          '✅ ${med.name} refilled to $newStock doses',
                        ),
                      ),
                    );
                  }
                },
                child: const Text('Refill'),
              ),
            ],
          ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('💊 Medication Inventory'),
        backgroundColor: Colors.blueAccent,
        foregroundColor: Colors.white,
      ),
      body:
          isLoading
              ? const Center(child: CircularProgressIndicator())
              : medications.isEmpty
              ? Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Text(
                      '📦 No medications yet',
                      style: TextStyle(fontSize: 18, color: Colors.grey),
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'Add medications in the Scheduler tab',
                      style: TextStyle(color: Colors.grey),
                    ),
                  ],
                ),
              )
              : ListView.builder(
                padding: const EdgeInsets.all(16),
                itemCount: medications.length,
                itemBuilder: (context, index) {
                  final med = medications[index];
                  final isLow = med.stockLeft <= 5;

                  return Card(
                    margin: const EdgeInsets.only(bottom: 12),
                    child: ListTile(
                      leading: CircleAvatar(
                        backgroundColor:
                            isLow
                                ? Colors.red.withValues(alpha: 0.3)
                                : Colors.blue.withValues(alpha: 0.3),
                        child: Text(
                          '${med.stockLeft}',
                          style: TextStyle(
                            fontWeight: FontWeight.bold,
                            color: isLow ? Colors.red : Colors.blue,
                          ),
                        ),
                      ),
                      title: Text(med.name),
                      subtitle: Text(
                        'Dosage: ${med.dosage} | Time: ${med.time}',
                      ),
                      trailing: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                          if (isLow)
                            const Padding(
                              padding: EdgeInsets.only(bottom: 4),
                              child: Text(
                                '⚠️ Low Stock',
                                style: TextStyle(
                                  color: Colors.red,
                                  fontSize: 12,
                                ),
                              ),
                            ),
                          ElevatedButton.icon(
                            onPressed: () => _showRefillDialog(med),
                            icon: const Icon(Icons.edit),
                            label: const Text('Refill'),
                            style: ElevatedButton.styleFrom(
                              backgroundColor:
                                  isLow ? Colors.orange : Colors.green,
                              foregroundColor: Colors.white,
                              padding: const EdgeInsets.symmetric(
                                horizontal: 12,
                              ),
                            ),
                          ),
                        ],
                      ),
                      ),
                    ),
                  );
                },
              ),
      floatingActionButton: FloatingActionButton(
        onPressed: _loadMedications,
        tooltip: 'Refresh',
        child: const Icon(Icons.refresh),
      ),
    );
  }
}
