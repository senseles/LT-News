// Registers the service worker and drives the install and notification buttons on prenumerata.html.
(function () {
  var cfg = window.NAUJIENOS_PUSH || {};
  if ('serviceWorker' in navigator) navigator.serviceWorker.register(cfg.sw || 'sw.js');

  var $ = function (id) { return document.getElementById(id); };
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  var standalone = matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;

  // Install
  var installBtn = $('install'), installNote = $('install-note'), deferred = null;
  if (installBtn) {
    if (standalone) installNote.textContent = 'Programėlė jau įdiegta. Atidarykite ją iš pradžios ekrano.';
    else if (ios) installNote.textContent = 'iPhone ir iPad: Safari spauskite „Bendrinti“, tada „Į pradžios ekraną“.';
    addEventListener('beforeinstallprompt', function (e) {
      e.preventDefault(); deferred = e; installBtn.hidden = false;
    });
    installBtn.addEventListener('click', function () {
      if (!deferred) return;
      deferred.prompt();
      deferred.userChoice.then(function () { deferred = null; installBtn.hidden = true; });
    });
  }

  // Notifications
  var pushBtn = $('push'), pushNote = $('push-note');
  if (!pushBtn) return;
  var say = function (t) { pushNote.textContent = t; };
  if (!cfg.worker || !cfg.vapid) { say('Pranešimai netrukus bus įjungti.'); return; }
  if (ios && !standalone) { say('iPhone ir iPad pranešimai veikia tik įdiegus programėlę. Pirma įdiekite ją, tada atidarykite iš pradžios ekrano ir grįžkite čia.'); return; }
  if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) { say('Ši naršyklė pranešimų nepalaiko.'); return; }

  var toBytes = function (b64) {
    var s = atob((b64 + '='.repeat((4 - b64.length % 4) % 4)).replace(/-/g, '+').replace(/_/g, '/'));
    return Uint8Array.from(s, function (c) { return c.charCodeAt(0); });
  };
  var post = function (path, body) {
    return fetch(cfg.worker + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      .then(function (r) { if (!r.ok) throw new Error(r.status); });
  };
  var show = function (sub) {
    pushBtn.hidden = false;
    pushBtn.textContent = sub ? 'Išjungti pranešimus' : 'Įjungti pranešimus';
    say(sub ? 'Pranešimai įjungti. Kas rytą gausite žinutę apie naują numerį.' :
      Notification.permission === 'denied' ? 'Pranešimai užblokuoti. Leiskite juos naršyklės nustatymuose.' : '');
  };

  navigator.serviceWorker.ready.then(function (reg) {
    var current = null;
    reg.pushManager.getSubscription().then(function (s) { current = s; show(s); });
    pushBtn.addEventListener('click', function () {
      pushBtn.disabled = true;
      var sub = current;
      // Ask for permission first thing in the click, so Safari still sees a user gesture.
      (sub ? Promise.resolve() : Notification.requestPermission()).then(function (p) {
        if (sub) return post('/unsubscribe', { endpoint: sub.endpoint }).catch(function () {})
          .then(function () { return sub.unsubscribe(); }).then(function () { current = null; show(null); });
        return Promise.resolve(p).then(function (p) {
          if (p !== 'granted') { show(null); return; }
          return reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: toBytes(cfg.vapid) })
            .then(function (s) { return post('/subscribe', s.toJSON()).then(function () { current = s; show(s); }); });
        });
      }).catch(function () { say('Nepavyko. Bandykite dar kartą vėliau.'); })
        .then(function () { pushBtn.disabled = false; });
    });
  });
})();
