import 'document_picker.dart';

enum DocumentVoice { camera, files, sample }

final _camera = RegExp(r'camera|photo|picture|foto|फोटो|कैमरा|खींच|खिंच|tasveer|तस्वीर');
final _files = RegExp(r'file|gallery|galleri|फ़ाइल|फाइल|गैलरी|upload|अपलोड');
final _sample = RegExp(r'sample|demo|namuna|नमूना|सैंपल|सैम्पल|डेमो');

DocumentVoice? documentVoice(String words) {
  final said = words.toLowerCase();
  if (_sample.hasMatch(said)) return DocumentVoice.sample;
  if (_files.hasMatch(said)) return DocumentVoice.files;
  if (_camera.hasMatch(said)) return DocumentVoice.camera;
  return null;
}

PickSource? pickSourceOf(DocumentVoice voice) => switch (voice) {
  DocumentVoice.camera => PickSource.camera,
  DocumentVoice.files => PickSource.files,
  DocumentVoice.sample => null,
};
