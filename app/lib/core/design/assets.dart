abstract final class AppIllustrations {
  static const welcome = 'assets/illustrations/welcome.jpg';
  static const login = 'assets/illustrations/login.jpg';
  static const signup = 'assets/illustrations/signup.jpg';
  static const forgot = 'assets/illustrations/forgot.jpg';
  static const home = 'assets/illustrations/home.jpg';
}

enum AppAnimation {
  splashPulse('splash_pulse', still: 0.4),
  languageBubbles('language_bubbles', still: 0.5),
  thinkingDots('thinking_dots', still: 0.9),
  successTick('success_tick', still: 1, loops: false),
  connecting('connecting', still: 0.5),
  offline('offline', still: 0.45),
  soundWaves('sound_waves', still: 0.35),
  callCut('call_cut', still: 0.6),
  otpArrive('otp_arrive', still: 0.75),
  formFill('form_fill', still: 0.8);

  const AppAnimation(this.file, {required this.still, this.loops = true});

  final String file;
  final double still;
  final bool loops;

  String get asset => 'assets/animations/$file.json';
}
