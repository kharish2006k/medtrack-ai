import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../models/chat_message.dart';

class ChatbotScreen extends StatefulWidget {
  const ChatbotScreen({super.key});

  @override
  State<ChatbotScreen> createState() => _ChatbotScreenState();
}

class _ChatbotScreenState extends State<ChatbotScreen> {
  final List<ChatMessage> _messages = [
    ChatMessage(
      text: '👋 Hi! I\'m MediBot, your AI health assistant.\n\n'
          'I can answer questions about 15+ common medications — uses, dosages, side effects, and more.\n\n'
          'Try asking:\n'
          '• "What is Amoxicillin used for?"\n'
          '• "Side effects of Ibuprofen?"\n'
          '• "Did I take my medicine today?"',
      isUser: false,
    ),
  ];
  final _inputCtrl = TextEditingController();
  final _scrollCtrl = ScrollController();
  bool _sending = false;

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(_scrollCtrl.position.maxScrollExtent, duration: const Duration(milliseconds: 300), curve: Curves.easeOut);
      }
    });
  }

  Future<void> _sendMessage() async {
    final text = _inputCtrl.text.trim();
    if (text.isEmpty || _sending) return;

    _inputCtrl.clear();
    setState(() {
      _messages.add(ChatMessage(text: text, isUser: true));
      _messages.add(ChatMessage(text: '', isUser: false, isTyping: true));
      _sending = true;
    });
    _scrollToBottom();

    final response = await ApiService.sendChat(text);

    if (mounted) {
      setState(() {
        final typingIdx = _messages.lastIndexWhere((m) => m.isTyping);
        if (typingIdx >= 0) {
          _messages[typingIdx] = ChatMessage(text: response, isUser: false);
        } else {
          _messages.add(ChatMessage(text: response, isUser: false));
        }
        _sending = false;
      });
      _scrollToBottom();
    }
  }

  @override
  void dispose() { _inputCtrl.dispose(); _scrollCtrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;

    return Column(children: [
      // Header
      Padding(padding: const EdgeInsets.fromLTRB(20, 20, 20, 6), child: Row(children: [
        Text('💬 AI Assistant', style: tt.headlineSmall?.copyWith(fontWeight: FontWeight.bold, color: cs.onSurface)),
        const SizedBox(width: 8),
        Container(padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
          decoration: BoxDecoration(gradient: const LinearGradient(colors: [Color(0xFF8B5CF6), Color(0xFF06B6D4)]), borderRadius: BorderRadius.circular(20)),
          child: const Text('✨ MediBot', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: Colors.white)),
        ),
      ])),
      Padding(padding: const EdgeInsets.symmetric(horizontal: 20),
        child: Text('Ask me anything about medications', style: tt.bodyMedium?.copyWith(color: cs.onSurface.withValues(alpha: 0.6)))),
      const SizedBox(height: 12),

      // Messages
      Expanded(child: Container(
        margin: const EdgeInsets.symmetric(horizontal: 12),
        decoration: BoxDecoration(color: cs.surfaceContainerHighest.withValues(alpha: 0.5), borderRadius: BorderRadius.circular(20), border: Border.all(color: cs.outlineVariant.withValues(alpha: 0.3))),
        child: ClipRRect(borderRadius: BorderRadius.circular(20),
          child: ListView.builder(controller: _scrollCtrl, padding: const EdgeInsets.all(16), itemCount: _messages.length,
            itemBuilder: (ctx, i) => _MessageBubble(message: _messages[i]))),
      )),
      const SizedBox(height: 8),

      // Input
      Padding(padding: const EdgeInsets.fromLTRB(12, 0, 12, 12), child: Row(children: [
        Expanded(child: TextField(controller: _inputCtrl, onSubmitted: (_) => _sendMessage(), textInputAction: TextInputAction.send,
          decoration: InputDecoration(hintText: 'Ask about any medication...', filled: true, fillColor: cs.surfaceContainerHighest,
            border: OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: BorderSide.none),
            contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14)))),
        const SizedBox(width: 8),
        FloatingActionButton.small(onPressed: _sending ? null : _sendMessage, backgroundColor: cs.primary,
          child: Icon(Icons.send_rounded, color: cs.onPrimary, size: 20)),
      ])),
    ]);
  }
}

class _MessageBubble extends StatelessWidget {
  final ChatMessage message;
  const _MessageBubble({required this.message});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final isUser = message.isUser;

    return Padding(padding: const EdgeInsets.only(bottom: 12), child: Row(
      mainAxisAlignment: isUser ? MainAxisAlignment.end : MainAxisAlignment.start,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (!isUser) ...[
          CircleAvatar(radius: 16, backgroundColor: cs.primary.withValues(alpha: 0.15), child: Icon(Icons.smart_toy_rounded, size: 18, color: cs.primary)),
          const SizedBox(width: 8),
        ],
        Flexible(child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          decoration: BoxDecoration(color: isUser ? cs.primary : cs.surfaceContainerHigh,
            borderRadius: BorderRadius.only(topLeft: const Radius.circular(18), topRight: const Radius.circular(18),
              bottomLeft: Radius.circular(isUser ? 18 : 4), bottomRight: Radius.circular(isUser ? 4 : 18))),
          child: message.isTyping
            ? Row(mainAxisSize: MainAxisSize.min, children: [
                SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: cs.primary)),
                const SizedBox(width: 10),
                Text('MediBot is thinking...', style: TextStyle(fontSize: 13, color: cs.primary)),
              ])
            : Text(message.text, style: TextStyle(fontSize: 14, height: 1.5, color: isUser ? cs.onPrimary : cs.onSurface)),
        )),
        if (isUser) ...[
          const SizedBox(width: 8),
          CircleAvatar(radius: 16, backgroundColor: cs.primary.withValues(alpha: 0.15), child: Icon(Icons.person_rounded, size: 18, color: cs.primary)),
        ],
      ],
    ));
  }
}
