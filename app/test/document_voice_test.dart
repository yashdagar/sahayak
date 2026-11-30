import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak/features/conversation/data/document_picker.dart';
import 'package:sahayak/features/conversation/data/document_voice.dart';

void main() {
  test('saying sample picks the sample paper', () {
    expect(documentVoice('sample le lo'), DocumentVoice.sample);
    expect(documentVoice('नमूना दिखाओ'), DocumentVoice.sample);
  });

  test('saying camera or photo opens the camera', () {
    expect(documentVoice('camera se photo kheencho'), DocumentVoice.camera);
    expect(pickSourceOf(DocumentVoice.camera), PickSource.camera);
  });

  test('saying file or gallery opens the file picker', () {
    expect(documentVoice('gallery se file'), DocumentVoice.files);
    expect(pickSourceOf(DocumentVoice.files), PickSource.files);
  });

  test('other words are not a picker command', () {
    expect(documentVoice('mere paas nahi hai'), isNull);
    expect(pickSourceOf(DocumentVoice.sample), isNull);
  });
}
