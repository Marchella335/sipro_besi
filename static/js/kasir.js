// Kasir: cari barang, keranjang belanja, total, uang bayar, kembalian
(function () {
  const data = JSON.parse(document.getElementById('barang-data').textContent);
  const byId = Object.fromEntries(data.map(b => [b.id, b]));
  const cart = new Map();                                  // id -> jumlah
  const $ = id => document.getElementById(id);
  const rp = n => 'Rp ' + Math.round(n || 0).toLocaleString('id-ID');
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

  function cari() {
    const q = $('cari').value.trim().toLowerCase();
    return (q ? data.filter(b => b.nama.toLowerCase().includes(q) || b.kode.toLowerCase().includes(q)) : data).slice(0, 12);
  }

  function renderHasil() {
    const list = cari();
    $('hasil').innerHTML = list.length ? list.map((b, i) => `
      <button type="button" data-id="${b.id}" class="list-group-item list-group-item-action d-flex justify-content-between align-items-center ${i === 0 ? 'first' : ''}" ${b.stok <= 0 ? 'disabled' : ''}>
        <span><strong>${esc(b.nama)}</strong><br><small class="text-muted">${esc(b.kode)}, ${b.stok > 0 ? 'stok ' + b.stok + ' ' + esc(b.satuan) : 'stok habis'}</small></span>
        <span class="fw-semibold">${rp(b.harga_jual)}</span></button>`).join('')
      : '<div class="empty">Barang tidak ditemukan. Coba kata kunci atau kode lain.</div>';
  }

  function pesan(t) { $('pesan').textContent = t || ''; }

  function tambah(id, n) {
    const b = byId[id]; if (!b) return;
    const now = (cart.get(id) || 0) + (n || 1);
    if (now > b.stok) { pesan(`Stok ${b.nama} hanya ${b.stok} ${b.satuan}.`); cart.set(id, b.stok); }
    else { pesan(''); cart.set(id, now); }
    if (cart.get(id) <= 0) cart.delete(id);
    renderCart();
  }

  function total() { let t = 0; cart.forEach((q, id) => t += q * byId[id].harga_jual); return t; }

  function renderCart() {
    const kel = $('keranjang');
    if (!cart.size) kel.innerHTML = '<div class="empty py-4">Keranjang kosong. Pilih barang di sebelah kiri.</div>';
    else kel.innerHTML = [...cart].map(([id, q]) => { const b = byId[id]; return `
      <div class="d-flex align-items-center gap-2 py-2 border-bottom" data-id="${id}">
        <div class="flex-grow-1"><div class="fw-semibold">${esc(b.nama)}</div><small class="text-muted">${rp(b.harga_jual)} per ${esc(b.satuan)}</small></div>
        <div class="input-group input-group-sm" style="width:122px">
          <button type="button" class="btn btn-outline-secondary" data-act="dec"><i class="bi bi-dash"></i></button>
          <input class="form-control text-center" data-act="qty" value="${q}" inputmode="numeric">
          <button type="button" class="btn btn-outline-secondary" data-act="inc"><i class="bi bi-plus"></i></button></div>
        <div class="text-end" style="width:92px">${rp(q * b.harga_jual)}</div>
        <button type="button" class="btn btn-sm btn-outline-danger" data-act="rm" title="Hapus"><i class="bi bi-x-lg"></i></button>
      </div>`; }).join('');
    hitung();
  }

  function cepat(t) {
    const c = [t, ...[5000, 10000, 50000, 100000].map(u => Math.ceil(t / u) * u)];
    return [...new Set(c)].filter(v => v > 0).slice(0, 4);
  }

  function hitung() {
    const t = total(), bayar = parseInt($('bayar').value) || 0, sel = bayar - t;
    $('total').textContent = rp(t);
    $('cepat').innerHTML = t ? cepat(t).map((v, i) => `<button type="button" class="btn btn-sm btn-outline-secondary" data-bayar="${v}">${i === 0 ? 'Uang pas' : rp(v)}</button>`).join('') : '';
    const k = $('kembali');
    if (!t) { k.textContent = 'Rp 0'; k.className = 'fs-5'; $('kembali-label').textContent = 'Kembalian'; }
    else if (sel < 0) { $('kembali-label').textContent = 'Kurang'; k.textContent = rp(-sel); k.className = 'fs-5 text-danger'; }
    else { $('kembali-label').textContent = 'Kembalian'; k.textContent = rp(sel); k.className = 'fs-5 text-success'; }
    $('simpan').disabled = !(cart.size && bayar >= t);
  }

  $('cari').addEventListener('input', renderHasil);
  $('cari').addEventListener('keydown', e => {
    if (e.key !== 'Enter') return;
    e.preventDefault();
    const q = e.target.value.trim().toLowerCase(), list = cari();
    const exact = data.find(b => b.kode.toLowerCase() === q);     // scan barcode / ketik kode lengkap
    const pick = exact || list[0];
    if (pick && pick.stok > 0) { tambah(pick.id); e.target.value = ''; renderHasil(); }
  });
  $('hasil').addEventListener('click', e => {
    const btn = e.target.closest('button[data-id]'); if (!btn) return;
    tambah(parseInt(btn.dataset.id)); $('cari').focus();
  });
  $('keranjang').addEventListener('click', e => {
    const btn = e.target.closest('[data-act]'); if (!btn) return;
    const id = parseInt(btn.closest('[data-id]').dataset.id);
    if (btn.dataset.act === 'inc') tambah(id, 1);
    if (btn.dataset.act === 'dec') tambah(id, -1);
    if (btn.dataset.act === 'rm') { cart.delete(id); pesan(''); renderCart(); }
  });
  $('keranjang').addEventListener('change', e => {
    if (e.target.dataset.act !== 'qty') return;
    const id = parseInt(e.target.closest('[data-id]').dataset.id), v = parseInt(e.target.value) || 1;
    cart.set(id, 0); tambah(id, Math.max(1, v));
  });
  $('keranjang').addEventListener('keydown', e => { if (e.key === 'Enter') e.preventDefault(); });
  $('cepat').addEventListener('click', e => {
    const b = e.target.closest('[data-bayar]'); if (!b) return;
    $('bayar').value = b.dataset.bayar; hitung();
  });
  $('bayar').addEventListener('input', hitung);
  $('kasir-form').addEventListener('submit', e => {
    const bayar = parseInt($('bayar').value) || 0;
    if (!cart.size || bayar < total()) { e.preventDefault(); return; }
    const box = $('hidden-items'); box.innerHTML = '';
    cart.forEach((q, id) => box.insertAdjacentHTML('beforeend', `<input type="hidden" name="barang_id" value="${id}"><input type="hidden" name="jumlah" value="${q}">`));
    $('bayar-final').value = bayar;
  });

  renderHasil(); renderCart();
})();
