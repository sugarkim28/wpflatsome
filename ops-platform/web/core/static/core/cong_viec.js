// Ẩn phần "Công việc quy trình" khi chọn Công việc thường
document.addEventListener("DOMContentLoaded", function () {
  var kieu = document.getElementById("id_kieu");
  var khoi = document.querySelector("fieldset.quy-trinh");
  if (!kieu || !khoi) return;
  function capNhat() { khoi.style.display = kieu.value === "quy_trinh" ? "" : "none"; }
  kieu.addEventListener("change", capNhat);
  capNhat();
});
