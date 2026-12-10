// forms.js - Frontend validation using Bootstrap's built-in styles.
// The server validates everything again, so this is only for quick feedback.
document.querySelectorAll("form.needs-validation").forEach(function (form) {
    form.addEventListener("submit", function (event) {
        form.querySelectorAll("[data-match]").forEach(function (field) {
            var other = form.querySelector("#" + field.dataset.match);
            field.setCustomValidity(other && other.value !== field.value ? "mismatch" : "");
        });

        if (!form.checkValidity()) {
            event.preventDefault();
            event.stopPropagation();
        }
        form.classList.add("was-validated");
    });
});
