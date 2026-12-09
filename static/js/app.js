// Buka modal form tambah/ubah. data=null -> tambah baru.
function openForm(modalId, title, data) {
  const el = document.getElementById(modalId);
  const f = el.querySelector('form');
  f.reset();
  el.querySelector('.modal-title').textContent = title;
  f.querySelectorAll('[name]').forEach(i => {
    if (i.type === 'checkbox') i.checked = data ? !!data[i.name] : i.dataset.default === '1';
    else if (data && i.name in data) i.value = data[i.name] == null ? '' : data[i.name];
  });
  f.querySelectorAll('[data-edit-disable]').forEach(i => { i.disabled = !!(data && data.id); });
  bootstrap.Modal.getOrCreateInstance(el).show();
}

function openReset(uid, nama) {
  const el = document.getElementById('modalReset');
  el.querySelector('form').action = '/master/users/' + uid + '/reset';
  el.querySelector('.nama').textContent = nama;
  bootstrap.Modal.getOrCreateInstance(el).show();
}

document.addEventListener('DOMContentLoaded', () => {
  const t = document.getElementById('toggleSidebar');
  if (t) t.addEventListener('click', () => document.getElementById('sidebar').classList.toggle('open'));
});
