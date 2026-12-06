// small helpers: add/remove bill lines, live totals, role-dependent fields, delete confirmation
document.addEventListener('click', function (e) {
  var add = e.target.closest('[data-add]');
  if (add) { var box = document.querySelector(add.dataset.add), t = box.querySelector('template'); box.insertBefore(t.content.cloneNode(true).firstElementChild, t); recalc(); return; }
  var rm = e.target.closest('[data-remove]');
  if (rm) { var rows = rm.closest('.lines').querySelectorAll('.line'); if (rows.length > 1) rm.closest('.line').remove(); else rm.closest('.line').querySelectorAll('input').forEach(function (i) { i.value = ''; }); recalc(); }
});
document.addEventListener('submit', function (e) {
  var m = e.target.dataset.confirm;
  if (m && !window.confirm(m)) e.preventDefault();
});
function recalc() {
  var total = 0;
  document.querySelectorAll('.lines .line[data-sale]').forEach(function (row) {
    var sel = row.querySelector('select'), o = sel.options[sel.selectedIndex], qty = parseInt(row.querySelector('[name=qty]').value || '0', 10);
    var price = o && o.dataset.price ? parseFloat(o.dataset.price) : 0, stock = o && o.dataset.stock ? o.dataset.stock : '';
    row.querySelector('.price').textContent = price ? price.toFixed(2) : '';
    var line = price * (isNaN(qty) ? 0 : qty); row.querySelector('.ltotal').textContent = line ? line.toFixed(2) : '';
    row.querySelector('.stk').textContent = o && o.value ? ('in stock: ' + stock + (o.dataset.rx === '1' ? ' · Rx' : '')) : '';
    total += line;
  });
  var t = document.getElementById('bill-total'); if (t) t.textContent = 'Rs ' + total.toFixed(2);
}
document.addEventListener('input', function (e) { if (e.target.closest('.lines')) recalc(); });
document.addEventListener('change', function (e) {
  if (e.target.closest('.lines')) recalc();
  if (e.target.name === 'role') roleFields(e.target.value);
});
function roleFields(role) { document.querySelectorAll('[data-role]').forEach(function (el) { el.style.display = el.dataset.role === role ? '' : 'none'; }); }
document.addEventListener('DOMContentLoaded', function () { var r = document.querySelector('[name=role]'); if (r) roleFields(r.value); recalc(); });
