class ConversationEvent {
  const ConversationEvent({required this.seq, required this.type, required this.payload});

  factory ConversationEvent.fromJson(Map<String, dynamic> json) => ConversationEvent(
    seq: json['seq'] as int,
    type: json['type'] as String,
    payload: (json['payload'] as Map<String, dynamic>?) ?? const {},
  );

  final int seq;
  final String type;
  final Map<String, dynamic> payload;
}

class ConversationPage {
  const ConversationPage({
    required this.id,
    required this.phase,
    required this.events,
    this.hasOpenApplication = false,
  });

  factory ConversationPage.fromJson(Map<String, dynamic> json) {
    final conversation = json['conversation'] as Map<String, dynamic>;
    return ConversationPage(
      id: conversation['id'] as String,
      phase: conversation['phase'] as String,
      hasOpenApplication: json['application'] != null,
      events: [
        for (final e in (json['events'] as List<dynamic>).cast<Map<String, dynamic>>())
          ConversationEvent.fromJson(e),
      ],
    );
  }

  final String id;
  final String phase;
  final List<ConversationEvent> events;
  final bool hasOpenApplication;
}

enum Who { agent, user }

class ChoiceOption {
  const ChoiceOption({required this.n, required this.hi, required this.en, this.isNew = false});

  factory ChoiceOption.fromJson(Map<String, dynamic> json) => ChoiceOption(
    n: json['n'] as int,
    hi: json['hi'] as String? ?? '',
    en: json['en'] as String? ?? '',
    isNew: json['new'] == true,
  );

  final int n;
  final String hi;
  final String en;
  final bool isNew;

  String inLanguage(String languageCode) => languageCode == 'en' && en.isNotEmpty ? en : hi;
}

class InputSpec {
  const InputSpec({
    required this.field,
    required this.labelHi,
    required this.labelEn,
    required this.type,
    this.maxLength,
    this.masked = false,
    this.doc = '',
    this.outline = 'card',
    this.captcha = false,
    this.imageUrl = '',
  });

  factory InputSpec.fromJson(Map<String, dynamic> json) => InputSpec(
    field: json['field'] as String? ?? '',
    labelHi: json['label_hi'] as String? ?? '',
    labelEn: json['label_en'] as String? ?? '',
    type: json['type'] as String? ?? 'text',
    maxLength: switch (json['max_length']) {
      final int n when n > 0 => n,
      _ => null,
    },
    masked: json['masked'] == true,
    doc: json['doc'] as String? ?? '',
    outline: json['outline'] as String? ?? 'card',
    captcha: json['captcha'] == true,
    imageUrl: json['image_url'] as String? ?? '',
  );

  final String field;
  final String labelHi;
  final String labelEn;
  final String type;
  final int? maxLength;
  final bool masked;
  final String doc;
  final String outline;
  final bool captcha;
  final String imageUrl;

  bool get isDocument => doc.isNotEmpty;
  bool get isCaptcha => captcha && imageUrl.isNotEmpty;
  bool get numeric => type == 'number';

  String label(String languageCode) =>
      languageCode == 'en' && labelEn.isNotEmpty ? labelEn : labelHi;
}

class FormEntry {
  const FormEntry({required this.id, required this.labelHi, required this.labelEn, this.value});

  final String id;
  final String labelHi;
  final String labelEn;
  final String? value;

  FormEntry filledWith(String? v) =>
      FormEntry(id: id, labelHi: labelHi, labelEn: labelEn, value: v);
}

class OpenedForm {
  const OpenedForm({
    required this.schemeId,
    required this.titleHi,
    required this.titleEn,
    required this.fields,
    this.status = 'collecting',
    this.reference,
  });

  factory OpenedForm.fromJson(Map<String, dynamic> json) => OpenedForm(
    schemeId: json['scheme_id'] as String? ?? '',
    titleHi: json['title_hi'] as String? ?? '',
    titleEn: json['title_en'] as String? ?? '',
    status: json['status'] as String? ?? 'collecting',
    reference: json['reference'] as String?,
    fields: [
      for (final f in (json['fields'] as List<dynamic>? ?? const []).cast<Map<String, dynamic>>())
        if (f['at_portal'] != true)
          FormEntry(
            id: f['id'] as String,
            labelHi: f['label_hi'] as String? ?? '',
            labelEn: f['label_en'] as String? ?? '',
            value: f['filled'] == true ? '${f['value'] ?? ''}' : null,
          ),
    ],
  );

  final String schemeId;
  final String titleHi;
  final String titleEn;
  final List<FormEntry> fields;
  final String status;
  final String? reference;

  bool get submitted => status == 'submitted';

  int get left => fields.where((f) => f.value == null).length;

  OpenedForm fill(String id, String? value) => OpenedForm(
    schemeId: schemeId,
    titleHi: titleHi,
    titleEn: titleEn,
    status: status,
    reference: reference,
    fields: [for (final f in fields) f.id == id ? f.filledWith(value ?? '') : f],
  );
}

class ChatLine {
  const ChatLine({
    required this.who,
    required this.text,
    this.english = '',
    this.kind = '',
    this.field,
    this.expects,
    this.phase,
    this.seq,
    this.options = const [],
    this.input,
  });

  final Who who;
  final String text;
  final String english;
  final String kind;
  final String? field;
  final String? expects;
  final String? phase;
  final int? seq;
  final List<ChoiceOption> options;
  final InputSpec? input;

  bool get confirming => kind == 'readback' || phase == 'readback';

  String inLanguage(String languageCode) =>
      languageCode == 'en' && english.isNotEmpty ? english : text;
}

enum SchemeStatus { eligible, notEligible, missingProof }

class SchemeOutcome {
  const SchemeOutcome({
    required this.id,
    required this.nameEn,
    required this.nameHi,
    required this.status,
    required this.benefitEn,
    required this.benefitHi,
    required this.reasonsEn,
    required this.reasonsHi,
    required this.documentsEn,
    required this.documentsHi,
    required this.sourceUrl,
    required this.chooseOneOf,
  });

  factory SchemeOutcome.fromJson(Map<String, dynamic> json) {
    List<Map<String, dynamic>> list(String key) =>
        (json[key] as List<dynamic>? ?? const []).cast<Map<String, dynamic>>();
    return SchemeOutcome(
      id: json['scheme_id'] as String,
      nameEn: json['name_en'] as String,
      nameHi: json['name_hi'] as String,
      status: switch (json['status']) {
        'eligible' => SchemeStatus.eligible,
        'missing_proof' => SchemeStatus.missingProof,
        _ => SchemeStatus.notEligible,
      },
      benefitEn: json['benefit_en'] as String? ?? '',
      benefitHi: json['benefit_hi'] as String? ?? '',
      reasonsEn: [for (final r in list('failed')) r['en'] as String],
      reasonsHi: [for (final r in list('failed')) r['hi'] as String],
      documentsEn: [for (final m in list('missing')) m['document_en'] as String],
      documentsHi: [for (final m in list('missing')) m['document_hi'] as String],
      sourceUrl: json['source_url'] as String? ?? '',
      chooseOneOf: (json['choose_one_of'] as List<dynamic>? ?? const []).cast<String>(),
    );
  }

  final String id;
  final String nameEn;
  final String nameHi;
  final SchemeStatus status;
  final String benefitEn;
  final String benefitHi;
  final List<String> reasonsEn;
  final List<String> reasonsHi;
  final List<String> documentsEn;
  final List<String> documentsHi;
  final String sourceUrl;
  final List<String> chooseOneOf;
}
