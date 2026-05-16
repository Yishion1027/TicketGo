const roleSelect = document.getElementById("roleSelect");
const roleFields = document.querySelectorAll("[data-role-fields]");

function updateRoleFields() {
    roleFields.forEach((section) => {
        const active = section.dataset.roleFields === roleSelect.value;
        section.hidden = !active;
        section.querySelectorAll("input").forEach((input) => {
            input.required = active && ["email", "company_name"].includes(input.name);
        });
    });
}

roleSelect.addEventListener("change", updateRoleFields);
updateRoleFields();
