import 'package:flutter/material.dart';
import '../services/api_service.dart';

class CaretakerSetupScreen extends StatefulWidget {
  final VoidCallback onLinked;
  const CaretakerSetupScreen({required this.onLinked, super.key});

  @override
  State<CaretakerSetupScreen> createState() => _CaretakerSetupScreenState();
}

class _CaretakerSetupScreenState extends State<CaretakerSetupScreen> {
  final _patientEmailCtrl = TextEditingController();
  bool _isLoading = false;

  Future<void> _linkPatient() async {
    final patientEmail = _patientEmailCtrl.text.trim();

    if (patientEmail.isEmpty) {
      _showError('Please enter patient email');
      return;
    }

    setState(() => _isLoading = true);

    try {
      final result = await ApiService.linkPatient(patientEmail);
      if (result != null && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('✅ Linked to patient: ${result['patient_name']}'),
            backgroundColor: Colors.green,
          ),
        );
        Future.delayed(const Duration(seconds: 1), () {
          if (mounted) {
            Navigator.pop(context);
            widget.onLinked();
          }
        });
      }
    } catch (e) {
      _showError('Error: ${e.toString()}');
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  void _showError(String msg) {
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(msg), backgroundColor: Colors.red));
  }

  @override
  void dispose() {
    _patientEmailCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Link Patient'),
        backgroundColor: cs.primary,
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '🏥 Caretaker Setup',
              style: tt.headlineSmall?.copyWith(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            Text(
              'Enter the patient\'s email to start monitoring their medications',
              style: tt.bodyMedium?.copyWith(
                color: cs.onSurface.withValues(alpha: 0.6),
              ),
            ),
            const SizedBox(height: 32),

            // Patient email input
            TextField(
              controller: _patientEmailCtrl,
              keyboardType: TextInputType.emailAddress,
              decoration: InputDecoration(
                labelText: 'Patient Email',
                hintText: 'patient@example.com',
                prefixIcon: const Icon(Icons.person_search),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
            ),
            const SizedBox(height: 24),

            // Info box
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: cs.primary.withValues(alpha: 0.1),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: cs.primary.withValues(alpha: 0.3)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'As a Caretaker, you can:',
                    style: tt.labelLarge?.copyWith(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    '✓ View patient\'s medication schedule\n'
                    '✓ Monitor medication inventory\n'
                    '✓ Check adherence progress\n'
                    '✓ Simulate missed dose alerts (demo)',
                    style: tt.bodySmall,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 32),

            // Submit button
            SizedBox(
              width: double.infinity,
              height: 52,
              child: FilledButton.icon(
                onPressed: _isLoading ? null : _linkPatient,
                icon:
                    _isLoading
                        ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            valueColor: AlwaysStoppedAnimation(Colors.white),
                          ),
                        )
                        : const Icon(Icons.link),
                label: Text(_isLoading ? 'Linking...' : 'Link Patient'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
