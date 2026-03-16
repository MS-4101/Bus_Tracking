// Auto-dismiss toasts after 5 seconds
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.toast').forEach(toast => {
    setTimeout(() => {
      if (toast.parentElement) toast.remove();
    }, 5000);
  });
});
