// Form transaksi dinamis (penjualan & barang masuk)
(function () {
  const root = document.getElementById('item-form');
  if (!root) return;
  const mode = root.dataset.mode;                       // 'jual' | 'masuk'
  const barang = JSON.parse(document.getElementById('barang-data').textContent);
  const byId = Object.fromEntries(barang.map(b => [b.id, b]));
  const tbody = root.querySelector('tbody');
  const rp = n => 'Rp ' + Math.round(n || 0).toLocaleString('id-ID');
  const options = '<option value="">Pilih barang</option>' +
    barang.map(b => `<option value="${b.id}">${b.kode} - ${b.nama}</option>`).join('');

  function addRow() {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><select name="barang_id" class="form-select form-select-sm" required>${options}</select>
          <div class="small text-muted info"></div></td>
      <td style="width:130px"><input type="number" min="1" step="1" name="jumlah" value="1" class="form-control form-control-sm" required></td>
      <td style="width:170px"><input type="number" min="0" step="1" name="harga" class="form-control form-control-sm" ${mode === 'jual' ? 'readonly' : ''}></td>
      <td class="text-end sub" style="width:150px">Rp 0</td>
      <td style="width:46px"><button type="button" class="btn btn-sm btn-outline-danger rm" title="Hapus baris"><i class="bi bi-x-lg"></i></button></td>`;
    tbody.appendChild(tr);
  }

  function recalc() {
    let total = 0;
    tbody.querySelectorAll('tr').forEach(tr => {
      const q = parseInt(tr.querySelector('[name=jumlah]').value) || 0;
      const h = parseInt(tr.querySelector('[name=harga]').value) || 0;
      tr.querySelector('.sub').textContent = rp(q * h);
      total += q * h;
    });
    document.getElementById('grand-total').textContent = rp(total);
  }

  tbody.addEventListener('change', e => {
    const tr = e.target.closest('tr');
    if (e.target.name === 'barang_id') {
      const b = byId[e.target.value];
      const harga = tr.querySelector('[name=harga]');
      const qty = tr.querySelector('[name=jumlah]');
      if (b) {
        harga.value = mode === 'jual' ? b.harga_jual : b.harga_beli;
        tr.querySelector('.info').textContent = 'Stok saat ini: ' + b.stok + ' ' + b.satuan;
        if (mode === 'jual') qty.max = b.stok;
      } else { harga.value = ''; tr.querySelector('.info').textContent = ''; }
    }
    recalc();
  });
  tbody.addEventListener('input', recalc);
  tbody.addEventListener('click', e => {
    const btn = e.target.closest('.rm');
    if (btn && tbody.children.length > 1) { btn.closest('tr').remove(); recalc(); }
  });
  document.getElementById('add-row').addEventListener('click', addRow);
  addRow();
})();
