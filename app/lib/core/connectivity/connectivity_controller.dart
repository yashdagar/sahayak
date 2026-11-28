import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/env.dart';

enum NetworkStatus { online, degraded, offline, restored }

class ConnectivityState {
  const ConnectivityState(this.status, {this.checking = false});

  final NetworkStatus status;
  final bool checking;

  ConnectivityState copyWith({NetworkStatus? status, bool? checking}) =>
      ConnectivityState(status ?? this.status, checking: checking ?? this.checking);
}

class ConnectivityConfig {
  const ConnectivityConfig({
    this.onlineInterval = const Duration(seconds: 30),
    this.offlineInterval = const Duration(seconds: 5),
    this.slowThreshold = const Duration(seconds: 3),
    this.restoredFor = const Duration(seconds: 3),
  });

  final Duration onlineInterval;
  final Duration offlineInterval;
  final Duration slowThreshold;
  final Duration restoredFor;
}

abstract interface class HealthProbe {
  Future<Duration?> ping();
}

class HttpHealthProbe implements HealthProbe {
  HttpHealthProbe(String baseUrl)
    : _dio = Dio(
        BaseOptions(
          baseUrl: baseUrl,
          connectTimeout: const Duration(seconds: 4),
          receiveTimeout: const Duration(seconds: 4),
        ),
      );

  final Dio _dio;

  @override
  Future<Duration?> ping() async {
    final watch = Stopwatch()..start();
    try {
      await _dio.get<void>('/api/health');
      return watch.elapsed;
    } on DioException {
      return null;
    }
  }
}

final healthProbeProvider = Provider<HealthProbe>((ref) => HttpHealthProbe(apiBaseUrl()));

final connectivityConfigProvider = Provider<ConnectivityConfig>(
  (ref) => const ConnectivityConfig(),
);

final connectivityProvider = NotifierProvider<ConnectivityController, ConnectivityState>(
  ConnectivityController.new,
);

class ConnectivityController extends Notifier<ConnectivityState> {
  Timer? _poll;
  Timer? _restored;

  HealthProbe get _probe => ref.read(healthProbeProvider);
  ConnectivityConfig get _config => ref.read(connectivityConfigProvider);

  @override
  ConnectivityState build() {
    ref.onDispose(() {
      _poll?.cancel();
      _restored?.cancel();
    });
    _poll = Timer(Duration.zero, checkNow);
    return const ConnectivityState(NetworkStatus.online);
  }

  Future<void> checkNow() async {
    if (state.checking) return;
    _poll?.cancel();
    state = state.copyWith(checking: true);
    final latency = await _probe.ping();
    if (!ref.mounted) return;
    _apply(latency);
    _schedule();
  }

  void reportFailure() {
    if (state.status == NetworkStatus.offline) return;
    _restored?.cancel();
    state = ConnectivityState(NetworkStatus.offline, checking: state.checking);
    if (!state.checking) _schedule();
  }

  void _apply(Duration? latency) {
    final wasOffline = state.status == NetworkStatus.offline;
    if (latency == null) {
      _restored?.cancel();
      state = const ConnectivityState(NetworkStatus.offline);
      return;
    }
    final settled = latency > _config.slowThreshold ? NetworkStatus.degraded : NetworkStatus.online;
    if (!wasOffline) {
      if (state.status != NetworkStatus.restored) state = ConnectivityState(settled);
      state = state.copyWith(checking: false);
      return;
    }
    state = const ConnectivityState(NetworkStatus.restored);
    _restored?.cancel();
    _restored = Timer(_config.restoredFor, () {
      if (state.status == NetworkStatus.restored) state = ConnectivityState(settled);
    });
  }

  void _schedule() {
    _poll?.cancel();
    final wait = state.status == NetworkStatus.offline
        ? _config.offlineInterval
        : _config.onlineInterval;
    _poll = Timer(wait, checkNow);
  }
}
