/**
 * Main JavaScript for Life Management System
 */

document.addEventListener('DOMContentLoaded', () => {
  // ── Sidebar Toggle ──
  const menuToggle = document.getElementById('menuToggle');
  const sidebarClose = document.getElementById('sidebarClose');
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');

  if (menuToggle && sidebar && overlay && sidebarClose) {
    function openSidebar() {
      sidebar.classList.add('active');
      overlay.classList.add('active');
      document.body.style.overflow = 'hidden';
    }

    function closeSidebar() {
      sidebar.classList.remove('active');
      overlay.classList.remove('active');
      document.body.style.overflow = '';
    }

    menuToggle.addEventListener('click', openSidebar);
    sidebarClose.addEventListener('click', closeSidebar);
    overlay.addEventListener('click', closeSidebar);
  }

  // ── Flash Message Auto-dismiss ──
  const flashMessages = document.querySelectorAll('.flash');
  flashMessages.forEach(flash => {
    // Auto remove after 5 seconds
    setTimeout(() => {
      if (flash.parentElement) {
        flash.style.animation = 'slideIn 0.3s ease-in reverse forwards';
        setTimeout(() => flash.remove(), 300);
      }
    }, 5000);
  });

});

// ── Password Visibility Toggle ──
function togglePassword(inputId) {
  const input = document.getElementById(inputId);
  const icon = document.getElementById(inputId + '-eye');
  
  if (input && icon) {
    if (input.type === 'password') {
      input.type = 'text';
      icon.classList.remove('fa-eye');
      icon.classList.add('fa-eye-slash');
    } else {
      input.type = 'password';
      icon.classList.remove('fa-eye-slash');
      icon.classList.add('fa-eye');
    }
  }
}
