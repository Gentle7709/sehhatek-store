// كود ربط موقع منصة رتّل بجدول قوقل
// يُلصق في: الإضافات ← برمجة التطبيقات، داخل جدول «طلبات منصة رتّل»

function doPost(e) {
  var p = (e && e.parameter) || {};
  if (p['bot-field']) return ContentService.createTextOutput('ok');

  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var now = Utilities.formatDate(new Date(), 'Asia/Riyadh', 'yyyy-MM-dd HH:mm');
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    if (p.type === 'click') {
      ss.getSheetByName('الضغطات').appendRow([now, clean(p.source)]);
    } else {
      ss.getSheetByName('الطلبات').appendRow([
        now, clean(p.name), clean(p.plan), clean(p.cycle),
        Number(p.price) || clean(p.price), clean(p.sessions), clean(p.who),
        clean(p.time), clean(p.age), clean(p.notes)
      ]);
    }
  } finally {
    lock.releaseLock();
  }
  return ContentService.createTextOutput('ok');
}

// يمنع تحويل النص إلى معادلة داخل الجدول ويحدّ طوله
function clean(v) {
  v = String(v == null ? '' : v).slice(0, 500);
  return /^[=+\-@]/.test(v) ? "'" + v : v;
}
