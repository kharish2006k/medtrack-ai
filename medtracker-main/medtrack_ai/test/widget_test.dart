import 'package:flutter_test/flutter_test.dart';
import 'package:medtrack_ai/main.dart';

void main() {
  testWidgets('App smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(const MedTrackApp());
    expect(find.text('Dashboard'), findsOneWidget);
  });
}
