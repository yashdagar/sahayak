(function () {
  var hi = {
    nav_how: 'यह कैसे काम करता है', nav_schemes: 'योजनाएँ', nav_open: 'ओपन सोर्स', cta: 'सहायक खोलिए',
    hero_eyebrow: 'उनके लिए जो फ़ॉर्म पढ़ नहीं सकते',
    hero_h: 'बोलिए। फ़ॉर्म हम भरेंगे।',
    hero_p: 'अपनी ज़िंदगी के बारे में हिंदी, अवधी या भोजपुरी में बताइए। सहायक सरकारी योजनाएँ खोजता है जिनके आप हक़दार हैं और आपके साथ आवेदन भरता है। आपकी हाँ के बिना कुछ नहीं भेजा जाता।',
    hero_demo: 'डेमो देखिए', hero_fine: 'मुफ़्त। देखने के लिए साइन अप ज़रूरी नहीं।',
    proof1: 'दिल्ली के एक अध्ययन में पात्र विधवाओं में से बिना मदद फ़ॉर्म पूरा करने वाली (J-PAL)',
    proof2: 'फ़ॉर्म भरने में मदद मिलने पर आवेदन ज़्यादा',
    proof3: 'उत्तर प्रदेश में 60 वर्ष से ऊपर के लोग',
    proof4: 'भाषाएँ: हिंदी, अवधी, भोजपुरी',
    prob_h: 'दीवार योजना नहीं, फ़ॉर्म है',
    prob1: 'पेंशन के पात्र व्यक्ति केंद्र जाते हैं, दिन की मज़दूरी खोते हैं और जो बोलकर बता सकते थे उसे टाइप कराने के लिए एजेंट को पैसे देते हैं।',
    prob2: 'एक चुपचाप हुई ग़लती, जैसे दो दस्तावेज़ों में नाम की अलग वर्तनी, और महीनों बाद आवेदन रद्द हो जाता है।',
    prob3: 'सहायक बात करता है, जाँचता है और टाइप करता है। आपको बस हाँ कहना है।',
    how_h: 'बोलने से जमा हुए फ़ॉर्म तक छह क़दम',
    s1h: 'सुनता है', s1: '"पति गुज़र गए, कोई पेंशन नहीं मिलती।"',
    s2h: 'एक बार में एक सवाल', s2: 'उम्र, आमदनी, ज़मीन। हर जवाब दोहराकर आपकी हाँ ली जाती है।',
    s3h: 'योजनाएँ खोजता है', s3: 'पात्रता तय करने वाले नियम सरकारी मानदंडों से हैं, किसी AI के अंदाज़े से नहीं।',
    s4h: 'दस्तावेज़ जाँचता है', s4: 'नाम और नंबर दस्तावेज़ों से आते हैं, इसलिए गड़बड़ी पहले ही पकड़ी जाती है।',
    s5h: 'फ़ॉर्म भरता है', s5: 'आपके सामने खाने भरते हैं। आपकी हाँ के बिना कुछ नहीं जाता।',
    s6h: 'हाल बताता है', s6: 'पूछिए पेंशन कब आएगी। अटकी हो तो शिकायत का पत्र बन जाता है।',
    demo_h: 'चलते हुए देखिए',
    c1: 'बोलिए या लिखिए', c2: 'बोलते ही फ़ॉर्म भरता है', c3: 'नंबर और हाल', c4: 'हर आवेदन का हाल',
    trust_h: 'क़ाबू आपके हाथ में',
    t1h: 'बिना हाँ कुछ नहीं जाता', t1: 'भेजने से पहले फ़ॉर्म पढ़कर सुनाया जाता है और आप बोलकर मंज़ूरी देते हैं।',
    t2h: 'आधार नहीं रखा जाता', t2: 'सहायक इसे माँगता नहीं और कोई प्रति नहीं रखता।',
    t3h: 'CAPTCHA से छेड़छाड़ नहीं', t3: 'CAPTCHA और OTP आपको दिखाए जाते हैं, हम हल नहीं करते।',
    t4h: 'अंदाज़ा नहीं, नियम', t4: 'पात्रता सरकारी मानदंडों से बने कोड से तय होती है।',
    sch_h: 'आज ये योजनाएँ सँभलती हैं', sch_p: 'नई योजनाएँ पैक की तरह जुड़ती हैं, इसलिए ऐप दोबारा नहीं बनाना पड़ता।',
    open_h: 'ओपन सोर्स, एक कमांड', open_p: 'पूरा सिस्टम बिना किसी कुंजी के लोकल चलता है। जिस फ़ीचर को कुंजी चाहिए वह बता देता है।',
    open_fine: 'Flutter, FastAPI, Postgres, Redis। हर पुल रिक्वेस्ट पर सख़्त टाइपिंग और टेस्ट।',
    copy: 'कॉपी', fin_h: 'अपने शब्दों में आज़माइए', foot: 'इंडिया रन्स ऑन वॉइस हैकथॉन के लिए बना।'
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
  var copy = document.getElementById('copy');
  copy.addEventListener('click', function () {
    var t = document.getElementById('cmd').textContent;
    if (navigator.clipboard) navigator.clipboard.writeText(t).then(function () {
      var old = copy.textContent;
      copy.textContent = on ? 'हो गया' : 'Copied';
      setTimeout(function () { copy.textContent = old; }, 1500);
    });
  });
})();
