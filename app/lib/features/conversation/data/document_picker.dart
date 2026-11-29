import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

enum PickSource { camera, files }

class PickedDocument {
  const PickedDocument({required this.bytes, required this.name});

  final Uint8List bytes;
  final String name;
}

abstract interface class DocumentPicker {
  Future<PickedDocument?> pick(PickSource source);
}

class DeviceDocumentPicker implements DocumentPicker {
  DeviceDocumentPicker([ImagePicker? picker]) : _picker = picker ?? ImagePicker();

  final ImagePicker _picker;

  @override
  Future<PickedDocument?> pick(PickSource source) async {
    final file = await _picker.pickImage(
      source: source == PickSource.camera ? ImageSource.camera : ImageSource.gallery,
      maxWidth: 1800,
      imageQuality: 85,
    );
    if (file == null) return null;
    return PickedDocument(bytes: await file.readAsBytes(), name: file.name);
  }
}

final documentPickerProvider = Provider<DocumentPicker>((ref) => DeviceDocumentPicker());
