import 'dart:async';
import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/config/env.dart';
import '../../../core/language/language.dart';
import '../../../core/platform/browser.dart';
import '../../auth/application/auth_controller.dart';
import '../../auth/data/auth_models.dart';
import '../../conversation/application/conversation_controller.dart';
import '../data/application_models.dart';
import '../data/applications_api.dart';

final applicationsApiProvider = Provider<ApplicationsApi>(
  (ref) => HttpApplicationsApi(
    apiBaseUrl(),
    language: () => (ref.read(languageControllerProvider) ?? AppLanguage.hi).name,
  ),
);

class ApplicationView {
  const ApplicationView({
    this.loading = true,
    this.saving = false,
    this.conversationId,
    this.form,
    this.problem,
  });

  final bool loading;
  final bool saving;
  final String? conversationId;
  final ApplicationForm? form;
  final ApiException? problem;

  ApplicationView copyWith({
    bool? loading,
    bool? saving,
    String? conversationId,
    ApplicationForm? Function()? form,
    ApiException? Function()? problem,
  }) => ApplicationView(
    loading: loading ?? this.loading,
    saving: saving ?? this.saving,
    conversationId: conversationId ?? this.conversationId,
    form: form != null ? form() : this.form,
    problem: problem != null ? problem() : this.problem,
  );
}

final applicationControllerProvider = NotifierProvider<ApplicationController, ApplicationView>(
  ApplicationController.new,
);

class ApplicationController extends Notifier<ApplicationView> {
  ApplicationsApi get _api => ref.read(applicationsApiProvider);

  @override
  ApplicationView build() {
    ref.listen(authControllerProvider.select((s) => s.value?.user.id), (_, _) {
      state = const ApplicationView();
    });
    return const ApplicationView();
  }

  Future<void> load() async {
    state = state.copyWith(loading: true, problem: () => null);
    try {
      final open = await withSession(ref, _api.current);
      if (!ref.mounted) return;
      state = ApplicationView(
        loading: false,
        conversationId: open?.conversationId,
        form: open?.form,
      );
    } on ApiException catch (e) {
      if (!ref.mounted) return;
      state = ApplicationView(loading: false, problem: e);
    }
  }

  Future<bool> start(String schemeId) => _change((token, id) => _api.start(token, id, schemeId));

  Future<bool> fill(String fieldId, Object value) =>
      _change((token, id) => _api.fill(token, id, {fieldId: value}));

  Future<bool> consent({required bool agree}) =>
      _change((token, id) => _api.consent(token, id, agree: agree));

  Future<bool> cancel() => _change(_api.cancel);

  void clearProblem() => state = state.copyWith(problem: () => null);

  Future<bool> _change(
    Future<ApplicationChange> Function(String token, String conversationId) call,
  ) async {
    if (state.saving) return false;
    state = state.copyWith(saving: true, problem: () => null);
    try {
      final id =
          state.conversationId ??
          ref.read(conversationControllerProvider).id ??
          (await withSession(ref, _api.current))?.conversationId;
      if (id == null) throw const ApiException(ApiProblem.notFound, status: 404);
      final change = await withSession(ref, (token) => call(token, id));
      if (!ref.mounted) return false;
      ref.read(conversationControllerProvider.notifier).absorb(change.events);
      state = ApplicationView(loading: false, conversationId: id, form: change.form);
      return true;
    } on ApiException catch (e) {
      if (!ref.mounted) return false;
      state = state.copyWith(loading: false, saving: false, problem: () => e);
      return false;
    }
  }
}

final myApplicationsProvider = FutureProvider.autoDispose<List<ApplicationSummary>>(
  (ref) => withSession(ref, ref.read(applicationsApiProvider).mine),
);

final oneApplicationProvider = FutureProvider.autoDispose.family<ApplicationForm, String>(
  (ref, id) => withSession(ref, (token) => ref.read(applicationsApiProvider).one(token, id)),
);

final trackProvider = FutureProvider.autoDispose.family<TrackStatus, String>(
  (ref, id) => withSession(ref, (token) => ref.read(applicationsApiProvider).track(token, id)),
);

typedef FileSaver = Future<bool> Function(Uint8List bytes, String name);

final fileSaverProvider = Provider<FileSaver>((ref) => saveFile);

final canSaveFileProvider = Provider<bool>((ref) => canSaveFile);

typedef DocumentDownloader = Future<bool> Function(String id, DocumentKind kind, String name);

final documentDownloaderProvider = Provider<DocumentDownloader>(
  (ref) => (id, kind, name) async {
    final bytes = await withSession(
      ref,
      (token) => ref.read(applicationsApiProvider).document(token, id, kind),
    );
    return ref.read(fileSaverProvider)(bytes, name);
  },
);

typedef GrievanceDrafter = Future<GrievanceLetter> Function(
  String id,
  GrievanceCategory category,
  String note,
);

final grievanceDrafterProvider = Provider<GrievanceDrafter>(
  (ref) =>
      (id, category, note) => withSession(
        ref,
        (token) => ref.read(applicationsApiProvider).grievance(token, id, category, note),
      ),
);

typedef GrievanceDownloader = Future<bool> Function(
  String id,
  GrievanceCategory category,
  String note,
  String name,
);

final grievanceDownloaderProvider = Provider<GrievanceDownloader>(
  (ref) => (id, category, note, name) async {
    final bytes = await withSession(
      ref,
      (token) => ref.read(applicationsApiProvider).grievanceDocument(token, id, category, note),
    );
    return ref.read(fileSaverProvider)(bytes, name);
  },
);

typedef PrintableDownloader = Future<bool> Function(String conversationId);

final printableDownloaderProvider = Provider<PrintableDownloader>(
  (ref) => (conversationId) async {
    final bytes = await withSession(
      ref,
      (token) => ref.read(applicationsApiProvider).printable(token, conversationId),
    );
    return ref.read(fileSaverProvider)(bytes, 'printed-form.pdf');
  },
);
