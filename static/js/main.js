// CloudDesk: main.js
// Opens and closes the sidebar on mobile screens.

document.addEventListener('DOMContentLoaded', function () {
  var sidebar = document.getElementById('sidebar');
  var backdrop = document.getElementById('sidebar-backdrop');
  var toggle = document.getElementById('sidebar-toggle');

  if (!sidebar || !backdrop || !toggle) return;

  function openSidebar() {
    sidebar.classList.add('is-open');
    backdrop.classList.add('is-visible');
  }

  function closeSidebar() {
    sidebar.classList.remove('is-open');
    backdrop.classList.remove('is-visible');
  }

  toggle.addEventListener('click', function () {
    if (sidebar.classList.contains('is-open')) {
      closeSidebar();
    } else {
      openSidebar();
    }
  });

  backdrop.addEventListener('click', closeSidebar);

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') closeSidebar();
  });
});