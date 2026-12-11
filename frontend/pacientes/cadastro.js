import { montarSidebar } from "./sidebar.js";

document.addEventListener("DOMContentLoaded", () => {
  montarSidebar();

  const form = document.getElementById("cadastro-form");
  const cpf = document.getElementById("cpf");
  const telefone = document.getElementById("telefone") || document.getElementById("celular");

  const onlyDigits = (v) => v.replace(/\D/g, "");

  const maskCpf = (v) =>
    onlyDigits(v)
      .slice(0, 11)
      .replace(/(\d{3})(\d)/, "$1.$2")
      .replace(/(\d{3})(\d)/, "$1.$2")
      .replace(/(\d{3})(\d{1,2})$/, "$1-$2");

  const maskTelefone = (v) =>
    onlyDigits(v)
      .slice(0, 11)
      .replace(/^(\d{2})(\d)/, "($1) $2")
      .replace(/(\d{5})(\d{1,4})$/, "$1-$2");

  if (cpf) cpf.addEventListener("input", () => (cpf.value = maskCpf(cpf.value)));
  if (telefone) telefone.addEventListener("input", () => (telefone.value = maskTelefone(telefone.value)));

  if (form) {
    form.addEventListener("submit", (e) => {
      if (!form.checkValidity()) {
        e.preventDefault();
        form.reportValidity();
      }
    });
  }
});