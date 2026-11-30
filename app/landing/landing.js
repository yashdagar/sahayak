(function () {
  var params = new URLSearchParams(location.search);
  var pick = function (key, allowed, fallback) {
    var v = (params.get(key) || '').toLowerCase();
    return allowed.indexOf(v) >= 0 ? v : fallback;
  };
  var how = document.getElementById('how');
  var trust = document.getElementById('trust');
  var variant = 'a';
  if (how) how.setAttribute('data-steps', variant);
  if (trust) trust.setAttribute('data-trust', 'a');
  var demo = document.getElementById('demo');
  if (demo) demo.setAttribute('data-phones', 'c');
  if (!how) return;
  var head = how.querySelector('.howhead');
  function measure() { if (head) how.style.setProperty('--hh', head.offsetHeight + 'px'); }
  measure();
  window.addEventListener('resize', measure);
  var steps = Array.prototype.slice.call(how.querySelectorAll('.step'));
  var shots = Array.prototype.slice.call(how.querySelectorAll('.frame img'));
  var dots = Array.prototype.slice.call(how.querySelectorAll('.dots i'));
  var current = -1;
  var mobile = window.matchMedia('(max-width: 900px)');
  steps.forEach(function (s, i) { s.style.setProperty('--k', i); });
  function show(n) {
    if (n === current) return;
    current = n;
    steps.forEach(function (s, i) { s.classList.toggle('active', i === n); });
    shots.forEach(function (s, i) { s.classList.toggle('on', i === n); });
    dots.forEach(function (s, i) { s.classList.toggle('on', i === n); });
  }
  show(0);
  var scrolly = how.querySelector('.scrolly');
  function onScroll() {
    if (mobile.matches) return;
    var r = scrolly.getBoundingClientRect();
    var h = window.innerHeight;
    if (variant === 'b' || variant === 'c') {
      var total = r.height - (h - 70 - head.offsetHeight);
      var p = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 0;
      var n = Math.min(steps.length - 1, Math.floor(p * steps.length));
      var edge = (p * steps.length) - n;
      if (current >= 0 && Math.abs(n - current) === 1 && ((n > current && edge < 0.06) || (n < current && edge > 0.94))) return;
      show(n);
    } else if (variant === 'a') {
      var mid = h * 0.5, best = 0, dist = 1e9;
      steps.forEach(function (s, i) {
        var b = s.getBoundingClientRect();
        var d = Math.abs(b.top + b.height / 2 - mid);
        if (d < dist) { dist = d; best = i; }
      });
      show(best);
    } else {
      var k = 0;
      steps.forEach(function (s, i) { if (s.getBoundingClientRect().top <= h * 0.2 + i * 26 + 4) k = i; });
      show(k);
    }
  }
  var ticking = false;
  function request() {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(function () { ticking = false; onScroll(); });
  }
  window.addEventListener('scroll', request, { passive: true });
  window.addEventListener('resize', request);
  onScroll();
})();
(function () {
  var hi = {
    c1d: 'आप बोलकर या लिखकर जवाब देते हैं।',
    c2d: 'आपकी मंज़ूरी से पहले कुछ नहीं भेजा जाता।',
    c3d: 'देखिए आपका आवेदन कहाँ तक पहुँचा।',
    c4d: 'सारे आवेदन एक ही सूची में।',
    f_tag: 'बोलिए, और सहायक आपके लिए कल्याण योजना का फ़ॉर्म भरता है, हिंदी, अवधी या भोजपुरी में।',
    f_h1: 'देखिए',
    f_h2: 'प्रोजेक्ट',
    f_readme: 'README पढ़िए',
    f_free: 'मुफ़्त और ओपन सोर्स।',
    nav_trust: 'सुरक्षा',
    hero_demo: 'देखिए यह कैसे काम करता है',
    bub1: '"पति गुज़र गए, कोई पेंशन नहीं मिलती।"',
    bub2: 'विधवा पेंशन का फ़ॉर्म तैयार है',
    prob1h: 'आपकी एक दिन की मज़दूरी जाती है',
    prob2h: 'एक छोटी ग़लती से आवेदन रद्द हो सकता है',
    prob3h: 'टाइप करने का काम सहायक करता है',
    prob1: 'आप केंद्र तक जाते हैं, कतार में लगते हैं और जो आप बोलकर बता सकते थे उसे टाइप कराने के लिए अक्सर एजेंट को पैसे देते हैं।',
    prob2: 'अगर दो दस्तावेज़ों में आपके नाम की वर्तनी अलग है, तो महीनों बाद बिना वजह बताए आवेदन रद्द हो सकता है।',
    prob3: 'आप बोलते हैं, और सहायक पूछता है, जाँचता है और फ़ॉर्म भरता है। मंज़ूरी के लिए आपको बस हाँ कहना है।',
    trust_p: 'कल्याण योजनाओं के फ़ॉर्म में असली जोखिम होता है, इसलिए सहायक आपकी जानकारी के बिना कुछ नहीं करता।',
    sch_h: 'सहायक के साथ आप इन योजनाओं में आवेदन कर सकते हैं',
    sc1h: 'वृद्धावस्था पेंशन',
    sc1: 'हर महीने 1,000 रुपये, सीधे बैंक खाते में।',
    sc2h: 'विधवा पेंशन',
    sc2: 'विधवाओं के लिए मासिक पेंशन, सीधे बैंक खाते में।',
    sc3h: 'आय प्रमाण पत्र',
    sc3: 'परिवार की सालाना आय का प्रमाण, जो पेंशन और दूसरी योजनाओं में चाहिए।',
    sc4h: 'राशन कार्ड',
    sc4: 'खाद्य सुरक्षा अधिनियम के तहत हर महीने सस्ता राशन।',
    open_h: 'सहायक मुफ़्त और ओपन सोर्स है',
    open_p: 'कोई भी कोड पढ़ सकता है, चला सकता है या नई योजना जोड़ने में मदद कर सकता है।',
    gh_btn: 'GitHub पर देखिए',
    fin_p: 'सहायक खोलिए और बताइए कि आपको किसमें मदद चाहिए।',
    f_invite: 'निमंत्रण पेज',
    nav_how: 'यह कैसे काम करता है', nav_schemes: 'योजनाएँ', nav_open: 'ओपन सोर्स', cta: 'सहायक खोलिए',
    hero_h: 'बोलिए। फ़ॉर्म हम भरेंगे।',
    hero_p: 'अपनी ज़िंदगी के बारे में हिंदी, अवधी या भोजपुरी में बताइए। सहायक सरकारी योजनाएँ खोजता है जिनके आप हक़दार हैं और आपके साथ आवेदन भरता है। आपकी हाँ के बिना कुछ नहीं भेजा जाता।',
    proof1: 'दिल्ली के एक अध्ययन में पात्र विधवाओं में से बिना मदद फ़ॉर्म पूरा करने वाली (J-PAL)',
    proof2: 'फ़ॉर्म भरने में मदद मिलने पर आवेदन ज़्यादा',
    proof3: 'उत्तर प्रदेश में 60 वर्ष से ऊपर के लोग',
    proof4: 'भाषाएँ: हिंदी, अवधी, भोजपुरी',
    how_p: 'आपको पढ़ने या टाइप करने की ज़रूरत नहीं। सहायक छह आसान क़दमों में आपका साथ देता है।',
    prob_h: 'कल्याण योजना का आवेदन करना मुश्किल क्यों है',
    how_h: 'सहायक आवेदन में आपकी कैसे मदद करता है',
    s1h: 'आप सहायक को अपनी स्थिति बताते हैं', s1: 'हिंदी, अवधी या भोजपुरी में बोलिए, जैसे: "पति गुज़र गए, कोई पेंशन नहीं मिलती।"',
    s2h: 'सहायक सीधे सवाल पूछता है', s2: 'एक बार में एक सवाल, जैसे उम्र, आमदनी और ज़मीन। हर जवाब दोहराया जाता है ताकि आप पुष्टि कर सकें।',
    s3h: 'सहायक आपके लिए योजनाएँ खोजता है', s3: 'वह आपके जवाबों को सरकारी नियमों से मिलाता है, किसी AI के अंदाज़े से नहीं।',
    s4h: 'सहायक आपके दस्तावेज़ जाँचता है', s4: 'नाम और नंबर आपके दस्तावेज़ों से लिए जाते हैं, इसलिए आवेदन से पहले ही गड़बड़ी पकड़ी जाती है।',
    s5h: 'सहायक फ़ॉर्म भरता है', s5: 'आप खानों को भरते देखते हैं। आपकी हाँ के बिना कुछ नहीं भेजा जाता।',
    s6h: 'आप अपना आवेदन देख सकते हैं', s6: 'पूछिए कि पेंशन कब आएगी। अटकी हो तो सहायक आपके लिए शिकायत का पत्र लिख देता है।',
    demo_h: 'आपके फ़ोन पर सहायक ऐसा दिखता है',
    c1: 'सहायक एक बार में एक सवाल पूछता है', c2: 'आप फ़ॉर्म देखते हैं और हाँ कहते हैं', c3: 'आपको आवेदन नंबर मिलता है', c4: 'आप अपने सारे आवेदन देखते हैं',
    trust_h: 'आपकी जानकारी आपके हाथ में रहती है',
    t1h: 'आपकी हाँ के बिना कुछ नहीं भेजा जाता', t1: 'सहायक फ़ॉर्म पढ़कर सुनाता है और आपकी मंज़ूरी का इंतज़ार करता है।',
    t2h: 'आपका आधार नंबर कभी नहीं रखा जाता', t2: 'सहायक उसे माँगता नहीं और उसकी कोई प्रति नहीं रखता।',
    t3h: 'CAPTCHA और OTP आप ख़ुद भरते हैं', t3: 'सहायक उन्हें आपको दिखाता है और आपकी जगह कभी हल नहीं करता।',
    t4h: 'आपकी पात्रता सरकारी नियमों से तय होती है', t4: 'सरकारी मानदंड कोड में तय नियमों की तरह लिखे गए हैं।',
    
    fin_h: 'अपनी आवाज़ से शुरू कीजिए', foot: 'इंडिया रन्स ऑन वॉइस हैकथॉन के लिए बना।'
  };
  var nodes = document.querySelectorAll('[data-i]');
  var en = {};
  nodes.forEach(function (n) { en[n.getAttribute('data-i') + '|' + Array.prototype.indexOf.call(nodes, n)] = n.textContent; });
  var btn = document.getElementById('lang');
  var on = false;
  function apply(h) {
    nodes.forEach(function (n, idx) {
      var k = n.getAttribute('data-i');
      n.textContent = h ? hi[k] : en[k + '|' + idx];
    });
    document.documentElement.lang = h ? 'hi' : 'en';
    btn.textContent = h ? 'English' : 'हिंदी';
    on = h;
    try { localStorage.setItem('landing-lang', h ? 'hi' : 'en'); } catch (e) {}
  }
  btn.addEventListener('click', function () { apply(!on); });
  try { if (localStorage.getItem('landing-lang') === 'hi') apply(true); } catch (e) {}
})();

(function () {
  var ids = ['how', 'demo', 'trust', 'schemes'];
  var els = ids.map(function (id) { return document.getElementById(id); }).filter(Boolean);
  if (!els.length || !window.history || !history.replaceState) return;
  var current = null;
  function set(id) {
    if (id === current) return;
    current = id;
    history.replaceState(null, '', location.pathname + location.search + (id ? '#' + id : ''));
  }
  function check() {
    var line = window.innerHeight * 0.35, hit = null;
    els.forEach(function (el) {
      var r = el.getBoundingClientRect();
      if (r.top <= line && r.bottom > line) hit = el.id;
    });
    set(hit);
  }
  var ticking = false;
  window.addEventListener('scroll', function () {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(function () { ticking = false; check(); });
  }, { passive: true });
})();
