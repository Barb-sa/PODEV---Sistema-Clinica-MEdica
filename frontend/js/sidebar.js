const ICONES = {
  cama: `<svg viewBox="0 0 40 40" fill="currentColor" aria-hidden="true">
    <path d="M3 6h3v17h28v-4.5A5.5 5.5 0 0 0 28.5 13H15v10H12V10h16.5A8.5 8.5 0 0 1 37 18.5V34h-3v-8H6v8H3V6Z" />
    <circle cx="10" cy="17" r="3.2" />
  </svg>`,
  grade: `<svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="3.2" aria-hidden="true">
    <rect x="5" y="5" width="12" height="12" rx="1.5" />
    <rect x="23" y="5" width="12" height="20" rx="1.5" />
    <rect x="5" y="23" width="12" height="12" rx="1.5" />
    <rect x="23" y="31" width="12" height="4" rx="1.5" />
  </svg>`,
  sair: `<svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M15 33H9a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2h6" />
    <polyline points="26 27 33 20 26 13" />
    <line x1="33" y1="20" x2="15" y2="20" />
  </svg>`,
};

const MENUS = {
  secretario: [
    { chave: "paciente", texto: "Paciente", href: "/pacientes/", icone: "cama" },
    { chave: "cadastro", texto: "Cadastro", href: "/pacientes/novo/", icone: "grade" },
  ],
  medico: [
    { chave: "paciente", texto: "Paciente", href: "/pacientes/", icone: "cama" },
    { chave: "cadastro", texto: "Cadastro", href: "/pacientes/novo/", icone: "grade" },
  ],
  admin: [
    { chave: "paciente", texto: "Paciente", href: "/pacientes/", icone: "cama" },
    { chave: "cadastro", texto: "Cadastro", href: "/pacientes/novo/", icone: "grade" },
    { chave: "usuarios", texto: "Usuários", href: "/admin/", icone: "grade" },
  ],
  paciente: [
    { chave: "perfil", texto: "Perfil", href: "/meu-perfil/", icone: "cama" },
  ],
};

const TITULO_PERFIL = {
  secretario: "Secretária",
  medico: "Médico",
  admin: "Administrador",
  paciente: "Paciente",
};

export function montarSidebar() {
  const alvo = document.querySelector("#sidebar");
  if (!alvo) return;

  const perfil = (alvo.dataset.perfil || "medico").toLowerCase();
  const ativo = alvo.dataset.ativo || "";

  const links = (MENUS[perfil] || [])
    .map((item) => {
      const ehAtivo = item.chave === ativo;
      return `<a class="nav__item${ehAtivo ? " nav__item--active" : ""}" href="${item.href}"${ehAtivo ? ' aria-current="page"' : ""}>${ICONES[item.icone]}${item.texto}</a>`;
    })
    .join("");

  const nomeExibicao = alvo.dataset.nome || TITULO_PERFIL[perfil] || "";
  const emailExibicao = alvo.dataset.email || "";

  alvo.innerHTML = `
    <img class="sidebar__logo" src="/static/assets/logo_escura.png" alt="CB Clinical Ultrassonografia" />
    <nav class="nav" aria-label="Menu principal">
      ${links}
      <a class="nav__item" href="/logout/">${ICONES.sair}Sair</a>
    </nav>
    <div class="sidebar__user">
      <p class="sidebar__name"></p>
      <p class="sidebar__email"></p>
    </div>`;

  alvo.querySelector(".sidebar__name").textContent = nomeExibicao;
  alvo.querySelector(".sidebar__email").textContent = emailExibicao;
}