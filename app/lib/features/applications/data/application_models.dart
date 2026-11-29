import '../../conversation/data/conversation_models.dart';

enum ApplicationStatus { collecting, review, submitted, cancelled }

ApplicationStatus applicationStatus(Object? value) => switch (value) {
  'review' => ApplicationStatus.review,
  'submitted' => ApplicationStatus.submitted,
  'cancelled' => ApplicationStatus.cancelled,
  _ => ApplicationStatus.collecting,
};

class FormFieldInfo {
  const FormFieldInfo({
    required this.id,
    required this.labelEn,
    required this.labelHi,
    required this.section,
    required this.kind,
    this.choices = const [],
    this.atPortal = false,
    this.filled = false,
    this.value,
  });

  factory FormFieldInfo.fromJson(Map<String, dynamic> json) => FormFieldInfo(
    id: json['id'] as String,
    labelEn: json['label_en'] as String? ?? '',
    labelHi: json['label_hi'] as String? ?? '',
    section: json['section'] as String? ?? '',
    kind: json['kind'] as String? ?? 'text',
    choices: (json['choices'] as List<dynamic>? ?? const []).cast<String>(),
    atPortal: json['at_portal'] == true,
    filled: json['filled'] == true,
    value: json['value'] == null ? null : '${json['value']}',
  );

  final String id;
  final String labelEn;
  final String labelHi;
  final String section;
  final String kind;
  final List<String> choices;
  final bool atPortal;
  final bool filled;
  final String? value;

  String label({required bool hindi}) => hindi && labelHi.isNotEmpty ? labelHi : labelEn;
}

class ApplicationForm {
  const ApplicationForm({
    required this.schemeId,
    required this.titleEn,
    required this.titleHi,
    required this.status,
    required this.fields,
    this.id,
    this.portalUrl = '',
    this.reference,
    this.missing = const [],
  });

  factory ApplicationForm.fromJson(Map<String, dynamic> json, {String? id}) => ApplicationForm(
    id: id,
    schemeId: json['scheme_id'] as String? ?? '',
    titleEn: json['title_en'] as String? ?? '',
    titleHi: json['title_hi'] as String? ?? '',
    portalUrl: json['portal_url'] as String? ?? '',
    status: applicationStatus(json['status']),
    reference: json['reference'] as String?,
    fields: [
      for (final f in (json['fields'] as List<dynamic>? ?? const []).cast<Map<String, dynamic>>())
        FormFieldInfo.fromJson(f),
    ],
    missing: (json['missing'] as List<dynamic>? ?? const []).cast<String>(),
  );

  final String? id;
  final String schemeId;
  final String titleEn;
  final String titleHi;
  final String portalUrl;
  final ApplicationStatus status;
  final String? reference;
  final List<FormFieldInfo> fields;
  final List<String> missing;

  String title({required bool hindi}) => hindi && titleHi.isNotEmpty ? titleHi : titleEn;

  List<FormFieldInfo> get toFill => fields.where((f) => !f.atPortal).toList();

  List<FormFieldInfo> get atPortal => fields.where((f) => f.atPortal).toList();

  FormFieldInfo? get next {
    for (final id in missing) {
      final field = fields.where((f) => f.id == id).firstOrNull;
      if (field != null) return field;
    }
    return null;
  }

  double get progress {
    final all = toFill;
    if (all.isEmpty) return 1;
    return all.where((f) => f.filled).length / all.length;
  }
}

class ApplicationChange {
  const ApplicationChange(this.form, this.events);

  final ApplicationForm form;
  final List<ConversationEvent> events;
}

class ApplicationSummary {
  const ApplicationSummary({
    required this.id,
    required this.schemeId,
    required this.titleEn,
    required this.titleHi,
    required this.status,
    required this.createdAt,
    this.reference,
  });

  factory ApplicationSummary.fromJson(Map<String, dynamic> json) => ApplicationSummary(
    id: json['id'] as String,
    schemeId: json['scheme_id'] as String? ?? '',
    titleEn: json['title_en'] as String? ?? '',
    titleHi: json['title_hi'] as String? ?? '',
    status: applicationStatus(json['status']),
    reference: json['reference'] as String?,
    createdAt: DateTime.tryParse(json['created_at'] as String? ?? '')?.toLocal() ?? DateTime.now(),
  );

  final String id;
  final String schemeId;
  final String titleEn;
  final String titleHi;
  final ApplicationStatus status;
  final String? reference;
  final DateTime createdAt;

  String title({required bool hindi}) => hindi && titleHi.isNotEmpty ? titleHi : titleEn;
}

class TrackStep {
  const TrackStep({required this.labelEn, required this.labelHi, required this.done, this.at});

  factory TrackStep.fromJson(Map<String, dynamic> json) => TrackStep(
    labelEn: json['label_en'] as String? ?? '',
    labelHi: json['label_hi'] as String? ?? '',
    done: json['done'] == true,
    at: DateTime.tryParse(json['at'] as String? ?? '')?.toLocal(),
  );

  final String labelEn;
  final String labelHi;
  final bool done;
  final DateTime? at;

  String label({required bool hindi}) => hindi && labelHi.isNotEmpty ? labelHi : labelEn;
}

class TrackStatus {
  const TrackStatus({
    required this.reference,
    required this.simulated,
    required this.steps,
    required this.certificateReady,
  });

  factory TrackStatus.fromJson(Map<String, dynamic> json) => TrackStatus(
    reference: json['reference'] as String? ?? '',
    simulated: json['simulated'] == true,
    certificateReady: json['certificate_ready'] == true,
    steps: [
      for (final s in (json['steps'] as List<dynamic>? ?? const []).cast<Map<String, dynamic>>())
        TrackStep.fromJson(s),
    ],
  );

  final String reference;
  final bool simulated;
  final bool certificateReady;
  final List<TrackStep> steps;
}

enum DocumentKind { acknowledgement, certificate }

enum GrievanceCategory {
  paymentNotReceived('payment_not_received'),
  statusStuck('status_stuck'),
  wrongDetails('wrong_details'),
  bribeDemanded('bribe_demanded'),
  other('other');

  const GrievanceCategory(this.wire);

  final String wire;
}

class GrievanceLetter {
  const GrievanceLetter({required this.reference, required this.letterHi, required this.letterEn});

  factory GrievanceLetter.fromJson(Map<String, dynamic> json) => GrievanceLetter(
    reference: json['reference'] as String? ?? '',
    letterHi: json['letter_hi'] as String? ?? '',
    letterEn: json['letter_en'] as String? ?? '',
  );

  final String reference;
  final String letterHi;
  final String letterEn;

  String text({required bool hindi}) => hindi && letterHi.isNotEmpty ? letterHi : letterEn;
}
