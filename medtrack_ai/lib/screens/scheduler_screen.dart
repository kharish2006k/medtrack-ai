import 'dart:io';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../services/api_service.dart';
import '../services/notification_service.dart';
import '../models/medication.dart';

class SchedulerScreen extends StatefulWidget {
  const SchedulerScreen({super.key});

  @override
  State<SchedulerScreen> createState() => _SchedulerScreenState();
}

class _SchedulerScreenState extends State<SchedulerScreen>
    with WidgetsBindingObserver {
  List<Medication> medications = [];
  final Set<int> takenIds = {};
  bool loading = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _loadMeds();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      debugPrint('[Scheduler] App resumed, reloading medications...');
      _loadMeds();
    }
  }

  Future<void> _loadMeds() async {
    setState(() => loading = true);
    try {
      // Fetch both medications and today's dose logs
      final medsResult = await ApiService.fetchMedications();
      final dosesResult = await ApiService.fetchTodayDoses();

      // Extract medication IDs that have been taken today
      final taken = <int>{};
      debugPrint('[Scheduler] Processing ${dosesResult.length} doses');
      for (final dose in dosesResult) {
        debugPrint('[Scheduler] Dose: $dose');
        final status = dose['status'] as String?;
        final medId = dose['medication_id'];

        debugPrint(
          '[Scheduler] Status: $status, MedId: $medId (type: ${medId.runtimeType})',
        );

        if (status == 'taken' && medId != null) {
          final id = medId is int ? medId : int.tryParse(medId.toString());
          if (id != null) {
            taken.add(id);
            debugPrint('[Scheduler] Added medication $id to taken set');
          }
        }
      }

      debugPrint('[Scheduler] Final taken set: $taken');

      if (mounted) {
        setState(() {
          medications = medsResult;
          takenIds.clear();
          takenIds.addAll(taken);
          loading = false;
        });
      }
    } catch (e) {
      debugPrint('[Scheduler] _loadMeds error: $e');
      if (mounted) setState(() => loading = false);
    }
  }

  Future<void> _markTaken(Medication med) async {
    setState(() => takenIds.add(med.id));
    debugPrint('[Scheduler] Marking ${med.name} (ID: ${med.id}) as taken...');

    // Call the new inventory endpoint that decrements stock
    final result = await ApiService.takeMedicationWithStock(med.id);

    if (mounted) {
      if (result != null) {
        final newStock = result['stock_left'] as int? ?? 0;
        debugPrint(
          '[Scheduler] Successfully logged dose for ${med.name}. New stock: $newStock',
        );

        // Check for low stock alert
        if (newStock <= 5) {
          debugPrint(
            '[Scheduler] LOW STOCK ALERT for ${med.name}: Only $newStock doses left!',
          );
          // Fire local notification for low stock
          await NotificationService().showNotification(
            title: '⚠️ Low Stock Alert',
            body:
                'You only have $newStock doses of ${med.name} left! Please refill soon.',
          );
        }

        if (!context.mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              '✅ ${med.name} marked as taken!${newStock <= 5 ? ' ⚠️ Stock low!' : ''}',
            ),
            backgroundColor:
                newStock <= 5 ? Colors.orange : Colors.green.shade700,
          ),
        );
        // Reload data to sync with backend
        await _loadMeds();
      } else {
        debugPrint('[Scheduler] Failed to log dose for ${med.name}');
        setState(() => takenIds.remove(med.id));
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Failed to log dose. Try again.')),
        );
      }
    }
  }

  void _showAddMedicineSheet() {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder:
          (ctx) => _AddMedicineSheet(
            onSaved: () {
              _loadMeds();
              if (mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text('💊 Medicine scheduled with reminder! ✅'),
                    backgroundColor: Color(0xFF059669),
                  ),
                );
              }
            },
          ),
    );
  }

  void _editMedicine(Medication med) {
    final nameCtrl = TextEditingController(text: med.name);
    final dosageCtrl = TextEditingController(text: med.dosage);
    final stockCtrl = TextEditingController(text: med.stockLeft.toString());
    // Parse time from med.time string like "2:44 AM"
    TimeOfDay editTime = TimeOfDay.now();
    try {
      final parts = med.time.split(' ');
      final timeParts = parts[0].split(':');
      int hour = int.parse(timeParts[0]);
      final minute = int.parse(timeParts[1]);
      if (parts.length > 1 && parts[1].toUpperCase() == 'PM' && hour != 12) hour += 12;
      if (parts.length > 1 && parts[1].toUpperCase() == 'AM' && hour == 12) hour = 0;
      editTime = TimeOfDay(hour: hour, minute: minute);
    } catch (_) {}

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx2, setSheetState) {
            final cs = Theme.of(ctx2).colorScheme;
            final tt = Theme.of(ctx2).textTheme;
            String formatTime(TimeOfDay t) {
              final h = t.hourOfPeriod == 0 ? 12 : t.hourOfPeriod;
              final m = t.minute.toString().padLeft(2, '0');
              final a = t.period == DayPeriod.am ? 'AM' : 'PM';
              return '$h:$m $a';
            }
            return Container(
              padding: EdgeInsets.only(bottom: MediaQuery.of(ctx2).viewInsets.bottom),
              decoration: BoxDecoration(
                color: cs.surfaceContainerHighest,
                borderRadius: const BorderRadius.vertical(top: Radius.circular(28)),
              ),
              child: Padding(
                padding: const EdgeInsets.fromLTRB(24, 16, 24, 24),
                child: SingleChildScrollView(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Center(
                        child: Container(width: 40, height: 4, decoration: BoxDecoration(color: cs.onSurface.withValues(alpha: 0.3), borderRadius: BorderRadius.circular(2))),
                      ),
                      const SizedBox(height: 20),
                      Text('✏️ Edit Medicine', style: tt.titleLarge?.copyWith(fontWeight: FontWeight.bold, color: cs.onSurface)),
                      const SizedBox(height: 16),
                      TextField(controller: nameCtrl, decoration: InputDecoration(labelText: 'Name', prefixIcon: const Icon(Icons.medication_rounded), filled: true, fillColor: cs.surfaceContainerLow, border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: BorderSide.none))),
                      const SizedBox(height: 12),
                      TextField(controller: dosageCtrl, decoration: InputDecoration(labelText: 'Dosage', prefixIcon: const Icon(Icons.science_rounded), filled: true, fillColor: cs.surfaceContainerLow, border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: BorderSide.none))),
                      const SizedBox(height: 12),
                      TextField(controller: stockCtrl, keyboardType: TextInputType.number, decoration: InputDecoration(labelText: 'Stock (Doses)', prefixIcon: const Icon(Icons.inventory_2_rounded), filled: true, fillColor: cs.surfaceContainerLow, border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: BorderSide.none))),
                      const SizedBox(height: 12),
                      InkWell(
                        onTap: () async {
                          final picked = await showTimePicker(context: ctx2, initialTime: editTime);
                          if (picked != null) setSheetState(() => editTime = picked);
                        },
                        borderRadius: BorderRadius.circular(14),
                        child: Container(
                          width: double.infinity,
                          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 18),
                          decoration: BoxDecoration(color: cs.surfaceContainerLow, borderRadius: BorderRadius.circular(14)),
                          child: Row(children: [
                            Icon(Icons.access_time_rounded, color: cs.onSurface.withValues(alpha: 0.6)),
                            const SizedBox(width: 12),
                            Text('Time: ${formatTime(editTime)}', style: tt.titleMedium?.copyWith(fontWeight: FontWeight.bold, color: cs.primary)),
                            const Spacer(),
                            Icon(Icons.edit_rounded, size: 20, color: cs.primary),
                          ]),
                        ),
                      ),
                      const SizedBox(height: 20),
                      SizedBox(
                        width: double.infinity,
                        height: 52,
                        child: FilledButton.icon(
                          onPressed: () async {
                            final updated = await ApiService.updateMedication(
                              med.id,
                              nameCtrl.text.trim(),
                              dosageCtrl.text.trim(),
                              formatTime(editTime),
                              stockLeft: int.tryParse(stockCtrl.text.trim()) ?? 0,
                            );
                            if (updated != null && ctx2.mounted) {
                              Navigator.pop(ctx2);
                              _loadMeds();
                              ScaffoldMessenger.of(context).showSnackBar(
                                const SnackBar(content: Text('✅ Medication updated!'), backgroundColor: Colors.green),
                              );
                            }
                          },
                          icon: const Icon(Icons.save_rounded),
                          label: const Text('Save Changes'),
                        ),
                      ),
                      const SizedBox(height: 8),
                    ],
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }

  Future<void> _deleteMedicine(Medication med) async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Delete ${med.name}?'),
        content: const Text('This will permanently remove this medication and its reminders.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: FilledButton.styleFrom(backgroundColor: Colors.red),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (confirm == true) {
      final success = await ApiService.deleteMedication(med.id);
      if (success) {
        await NotificationService().cancelNotification(med.id);
        _loadMeds();
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('🗑️ ${med.name} deleted'), backgroundColor: Colors.red.shade700),
          );
        }
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;

    return Scaffold(
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 20, 20, 6),
            child: Text(
              '📅 Scheduler',
              style: tt.headlineSmall?.copyWith(
                fontWeight: FontWeight.bold,
                color: cs.onSurface,
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20),
            child: Text(
              "Today's medications — tap to mark as taken",
              style: tt.bodyMedium?.copyWith(
                color: cs.onSurface.withValues(alpha: 0.6),
              ),
            ),
          ),
          const SizedBox(height: 16),
          Expanded(
            child:
                loading
                    ? const Center(child: CircularProgressIndicator())
                    : medications.isEmpty
                    ? Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.medication_liquid_rounded,
                            size: 64,
                            color: cs.onSurface.withValues(alpha: 0.3),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            'No medications scheduled',
                            style: tt.bodyMedium?.copyWith(
                              color: cs.onSurface.withValues(alpha: 0.5),
                            ),
                          ),
                          const SizedBox(height: 16),
                          FilledButton.icon(
                            onPressed: _showAddMedicineSheet,
                            icon: const Icon(Icons.add_rounded),
                            label: const Text('Add your first medication'),
                          ),
                        ],
                      ),
                    )
                    : RefreshIndicator(
                      onRefresh: _loadMeds,
                      child: ListView.separated(
                        padding: const EdgeInsets.symmetric(horizontal: 16),
                        itemCount: medications.length,
                        separatorBuilder: (_, __) => const SizedBox(height: 8),
                        itemBuilder: (context, i) {
                          final med = medications[i];
                          final isTaken = takenIds.contains(med.id);
                          return _MedCard(
                            med: med,
                            isTaken: isTaken,
                            onTaken: () => _markTaken(med),
                            onEdit: () => _editMedicine(med),
                            onDelete: () => _deleteMedicine(med),
                          );
                        },
                      ),
                    ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _showAddMedicineSheet,
        icon: const Icon(Icons.add_alarm_rounded),
        label: const Text('Add Medicine'),
      ),
    );
  }
}

// ── Add Medicine Bottom Sheet ────────────────────────────

class _AddMedicineSheet extends StatefulWidget {
  final VoidCallback onSaved;
  const _AddMedicineSheet({required this.onSaved});

  @override
  State<_AddMedicineSheet> createState() => _AddMedicineSheetState();
}

class _AddMedicineSheetState extends State<_AddMedicineSheet> {
  final _nameCtrl = TextEditingController();
  final _dosageCtrl = TextEditingController();
  final _stockCtrl = TextEditingController(text: '0');
  TimeOfDay _selectedTime = TimeOfDay.now();
  bool _saving = false;
  bool _scanning = false;

  Future<void> _scanPrescription() async {
    final picker = ImagePicker();
    final source = await showModalBottomSheet<ImageSource>(
      context: context,
      builder: (ctx) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.camera_alt),
              title: const Text('Take Photo'),
              onTap: () => Navigator.pop(ctx, ImageSource.camera),
            ),
            ListTile(
              leading: const Icon(Icons.photo_library),
              title: const Text('Choose from Gallery'),
              onTap: () => Navigator.pop(ctx, ImageSource.gallery),
            ),
          ],
        ),
      ),
    );

    if (source == null) return;
    final pickedFile = await picker.pickImage(source: source);
    if (pickedFile == null) return;

    setState(() => _scanning = true);

    try {
      final result = await ApiService.extractPrescription(File(pickedFile.path));
      if (result != null && result['medicines'] != null && (result['medicines'] as List).isNotEmpty) {
        final medicines = result['medicines'] as List;
        int savedCount = 0;

        for (final med in medicines) {
          final name = (med['name'] ?? '').toString().trim();
          final dosage = (med['dosage'] ?? '').toString().trim();
          final frequency = (med['frequency'] ?? '').toString().trim();
          if (name.isEmpty) continue;

          // Use frequency as time hint, default to current time
          final timeStr = _formatTime(_selectedTime);
          final saved = await ApiService.addMedication(
            name,
            dosage.isNotEmpty ? dosage : 'As prescribed',
            timeStr,
          );

          if (saved != null) {
            savedCount++;
            // Schedule notification for each
            await NotificationService().scheduleMedicineNotification(
              id: saved.id,
              tabletName: name,
              dosage: dosage.isNotEmpty ? dosage : 'As prescribed',
              time: _selectedTime,
            );
          }
        }

        if (mounted) {
          Navigator.pop(context);
          widget.onSaved();
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('✅ $savedCount medication(s) added from prescription!'),
              backgroundColor: Colors.green,
            ),
          );
        }
      } else {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('⚠️ Could not extract details. Please try again.')),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('⚠️ Scan Error: $e')));
      }
    } finally {
      if (mounted) setState(() => _scanning = false);
    }
  }

  Future<void> _pickTime() async {
    final picked = await showTimePicker(
      context: context,
      initialTime: _selectedTime,
      builder:
          (ctx, child) => MediaQuery(
            data: MediaQuery.of(ctx).copyWith(alwaysUse24HourFormat: false),
            child: child!,
          ),
    );
    if (picked != null) setState(() => _selectedTime = picked);
  }

  String _formatTime(TimeOfDay t) {
    final h = t.hourOfPeriod == 0 ? 12 : t.hourOfPeriod;
    final m = t.minute.toString().padLeft(2, '0');
    final a = t.period == DayPeriod.am ? 'AM' : 'PM';
    return '$h:$m $a';
  }

  Future<void> _save() async {
    final name = _nameCtrl.text.trim();
    final dosage = _dosageCtrl.text.trim();
    final stock = int.tryParse(_stockCtrl.text.trim()) ?? 0;

    if (name.isEmpty || dosage.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please fill in all fields')),
      );
      return;
    }

    setState(() => _saving = true);

    try {
      // 1. Save to backend with stock_left
      final timeStr = _formatTime(_selectedTime);
      final med = await ApiService.addMedication(
        name,
        dosage,
        timeStr,
        stockLeft: stock,
      );

      if (med != null) {
        // 2. Schedule local notification
        await NotificationService().scheduleMedicineNotification(
          id: med.id,
          tabletName: name,
          dosage: dosage,
          time: _selectedTime,
        );

        if (mounted) {
          Navigator.pop(context);
          widget.onSaved();
        }
      } else {
        if (mounted) {
          setState(() => _saving = false);
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('⚠️ Failed to save. Check your connection.'),
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        setState(() => _saving = false);
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text('⚠️ Error: $e')));
      }
    }
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    _dosageCtrl.dispose();
    _stockCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;

    return Container(
      padding: EdgeInsets.only(
        bottom: MediaQuery.of(context).viewInsets.bottom,
      ),
      decoration: BoxDecoration(
        color: cs.surfaceContainerHighest,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(28)),
      ),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(24, 16, 24, 24),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
            // Drag handle
            Center(
              child: Container(
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  color: cs.onSurface.withValues(alpha: 0.3),
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
            ),
            const SizedBox(height: 20),

            // Title & Scan Button
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Flexible(
                  child: Text(
                  '💊 Add New Medicine',
                  style: tt.titleLarge?.copyWith(
                    fontWeight: FontWeight.bold,
                    color: cs.onSurface,
                  ),
                  ),
                ),
                const SizedBox(width: 8),
                FilledButton.tonalIcon(
                  onPressed: _scanning ? null : _scanPrescription,
                  icon: _scanning 
                      ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.document_scanner),
                  label: Text(_scanning ? 'Scanning...' : 'Scan / AI'),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              'Set a daily reminder for this medication',
              style: tt.bodySmall?.copyWith(
                color: cs.onSurface.withValues(alpha: 0.6),
              ),
            ),
            const SizedBox(height: 24),

            // Tablet Name
            TextField(
              controller: _nameCtrl,
              textCapitalization: TextCapitalization.words,
              decoration: InputDecoration(
                labelText: 'Tablet Name',
                hintText: 'e.g. Amoxicillin',
                prefixIcon: const Icon(Icons.medication_rounded),
                filled: true,
                fillColor: cs.surfaceContainerLow,
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(14),
                  borderSide: BorderSide.none,
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Dosage
            TextField(
              controller: _dosageCtrl,
              decoration: InputDecoration(
                labelText: 'Dosage',
                hintText: 'e.g. 500mg',
                prefixIcon: const Icon(Icons.science_rounded),
                filled: true,
                fillColor: cs.surfaceContainerLow,
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(14),
                  borderSide: BorderSide.none,
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Stock Left (Inventory)
            TextField(
              controller: _stockCtrl,
              keyboardType: TextInputType.number,
              decoration: InputDecoration(
                labelText: 'Initial Stock (Doses)',
                hintText: 'e.g. 30',
                prefixIcon: const Icon(Icons.inventory_2_rounded),
                filled: true,
                fillColor: cs.surfaceContainerLow,
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(14),
                  borderSide: BorderSide.none,
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Time Picker
            InkWell(
              onTap: _pickTime,
              borderRadius: BorderRadius.circular(14),
              child: Container(
                width: double.infinity,
                padding: const EdgeInsets.symmetric(
                  horizontal: 16,
                  vertical: 18,
                ),
                decoration: BoxDecoration(
                  color: cs.surfaceContainerLow,
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Row(
                  children: [
                    Icon(
                      Icons.access_time_rounded,
                      color: cs.onSurface.withValues(alpha: 0.6),
                    ),
                    const SizedBox(width: 12),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Reminder Time',
                          style: tt.bodySmall?.copyWith(
                            color: cs.onSurface.withValues(alpha: 0.6),
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          _formatTime(_selectedTime),
                          style: tt.titleMedium?.copyWith(
                            fontWeight: FontWeight.bold,
                            color: cs.primary,
                          ),
                        ),
                      ],
                    ),
                    const Spacer(),
                    Icon(Icons.edit_rounded, size: 20, color: cs.primary),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 8),

            // Daily reminder note
            Row(
              children: [
                Icon(Icons.repeat_rounded, size: 16, color: cs.primary),
                const SizedBox(width: 6),
                Text(
                  'Repeats daily at this time',
                  style: tt.labelSmall?.copyWith(color: cs.primary),
                ),
              ],
            ),
            const SizedBox(height: 24),

            // Save Button
            SizedBox(
              width: double.infinity,
              height: 52,
              child: FilledButton.icon(
                onPressed: _saving ? null : _save,
                icon:
                    _saving
                        ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                        : const Icon(Icons.notifications_active_rounded),
                label: Text(
                  _saving ? 'Scheduling...' : 'Save & Schedule Reminder',
                ),
              ),
            ),
            const SizedBox(height: 8),
          ],
        ),
        ),
      ),
    );
  }
}

// ── Medication Card ──────────────────────────────────────

class _MedCard extends StatelessWidget {
  final Medication med;
  final bool isTaken;
  final VoidCallback onTaken;
  final VoidCallback onEdit;
  final VoidCallback onDelete;
  const _MedCard({
    required this.med,
    required this.isTaken,
    required this.onTaken,
    required this.onEdit,
    required this.onDelete,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    return GestureDetector(
      onLongPress: () {
        showModalBottomSheet(
          context: context,
          builder: (ctx) => SafeArea(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const SizedBox(height: 8),
                Text(med.name, style: tt.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                ListTile(
                  leading: const Icon(Icons.edit_rounded, color: Colors.blue),
                  title: const Text('Edit Medication'),
                  onTap: () { Navigator.pop(ctx); onEdit(); },
                ),
                ListTile(
                  leading: const Icon(Icons.delete_rounded, color: Colors.red),
                  title: const Text('Delete Medication'),
                  onTap: () { Navigator.pop(ctx); onDelete(); },
                ),
                const SizedBox(height: 8),
              ],
            ),
          ),
        );
      },
      child: Card(
        elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        color:
            isTaken
                ? Colors.green.withValues(alpha: 0.12)
                : cs.surfaceContainerHighest,
        child: ListTile(
          contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
          leading: Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color:
                  isTaken
                      ? Colors.green.withValues(alpha: 0.2)
                      : cs.primary.withValues(alpha: 0.12),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(
              isTaken ? Icons.check_circle_rounded : Icons.medication_rounded,
              color: isTaken ? Colors.green : cs.primary,
            ),
          ),
          title: Text(
            med.name,
            style: tt.titleMedium?.copyWith(
              fontWeight: FontWeight.w600,
              color: cs.onSurface,
              decoration: isTaken ? TextDecoration.lineThrough : null,
            ),
          ),
          subtitle: Row(
            children: [
              Text(
                '${med.dosage} • ',
                style: tt.bodySmall?.copyWith(
                  color: cs.onSurface.withValues(alpha: 0.6),
                ),
              ),
              Icon(
                Icons.access_time_rounded,
                size: 14,
                color: cs.onSurface.withValues(alpha: 0.5),
              ),
              const SizedBox(width: 3),
              Text(
                med.time,
                style: tt.bodySmall?.copyWith(
                  color: cs.onSurface.withValues(alpha: 0.6),
                ),
              ),
            ],
          ),
          trailing:
              isTaken
                  ? Chip(
                    label: Text(
                      'Taken',
                      style: tt.labelSmall?.copyWith(color: Colors.green),
                    ),
                    backgroundColor: Colors.green.withValues(alpha: 0.15),
                    side: BorderSide.none,
                  )
                  : FilledButton.tonal(
                    onPressed: onTaken,
                    child: const Text('Take'),
                  ),
        ),
      ),
    );
  }
}
