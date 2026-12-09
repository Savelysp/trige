const app = document.querySelector("#app");
const TOKEN_KEY = "trige_token";

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatDate(value) {
  return new Date(value).toLocaleString("ru-RU");
}

async function api(path, options = {}) {
  const token = localStorage.getItem(TOKEN_KEY);
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`/api/v1${path}`, { ...options, headers });

  if (response.status === 401) {
    localStorage.removeItem(TOKEN_KEY);
    location.hash = "#/login";
    throw new Error("Требуется вход");
  }
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

function renderLogin(error = "") {
  app.innerHTML = `
    <div class="card login">
      <h1>Trige Support</h1>
      <p class="meta">Вход оператора</p>
      ${error ? `<p class="error">${escapeHtml(error)}</p>` : ""}
      <form id="login-form">
        <input id="email" type="email" placeholder="Email" autocomplete="username" required />
        <input id="password" type="password" placeholder="Пароль" autocomplete="current-password" required />
        <button type="submit">Войти</button>
      </form>
    </div>
  `;

  document.querySelector("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.querySelector("#email").value;
    const password = document.querySelector("#password").value;
    try {
      const data = await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      localStorage.setItem(TOKEN_KEY, data.access_token);
      location.hash = "#/tickets";
    } catch (err) {
      renderLogin(err.message);
    }
  });
}

function renderHeader(me) {
  return `
    <header>
      <div>
        <h1>Trige Support</h1>
        <div class="meta">${escapeHtml(me.full_name)} · ${escapeHtml(me.role)}</div>
      </div>
      <button class="secondary" id="logout">Выйти</button>
    </header>
  `;
}

function bindLogout() {
  document.querySelector("#logout").addEventListener("click", () => {
    localStorage.removeItem(TOKEN_KEY);
    location.hash = "#/login";
  });
}

async function renderTickets() {
  const [me, tickets] = await Promise.all([api("/auth/me"), api("/tickets")]);

  app.innerHTML = `
    ${renderHeader(me)}
    <h2>Обращения</h2>
    ${
      tickets.length === 0
        ? '<div class="card empty">Пока нет обращений</div>'
        : tickets
            .map(
              (ticket) => `
                <a class="card ticket" href="#/tickets/${ticket.id}">
                  <strong>${escapeHtml(ticket.subject)}</strong>
                  <div class="meta">
                    <span>${escapeHtml(ticket.client_channel.client.display_name || "Без имени")}</span>
                    <span class="badge">${escapeHtml(ticket.client_channel.channel)}</span>
                    <span class="badge">${escapeHtml(ticket.status)}</span>
                    <span>${formatDate(ticket.last_message_at)}</span>
                  </div>
                </a>
              `,
            )
            .join("")
    }
  `;

  bindLogout();
}

async function renderTicket(ticketId) {
  const [me, ticket] = await Promise.all([api("/auth/me"), api(`/tickets/${ticketId}`)]);

  app.innerHTML = `
    ${renderHeader(me)}
    <p><a href="#/tickets">← К списку</a></p>
    <div class="card">
      <h2>${escapeHtml(ticket.subject)}</h2>
      <div class="meta">
        <span>${escapeHtml(ticket.client_channel.client.display_name || "Без имени")}</span>
        <span class="badge">${escapeHtml(ticket.client_channel.channel)}</span>
        <span>${escapeHtml(ticket.client_channel.external_id)}</span>
      </div>
      <div class="row" style="margin-top: 12px">
        <select id="status">
          ${["new", "open", "pending", "resolved", "closed"]
            .map(
              (status) =>
                `<option value="${status}" ${status === ticket.status ? "selected" : ""}>${status}</option>`,
            )
            .join("")}
        </select>
        <button class="secondary" id="save-status">Сохранить статус</button>
      </div>
    </div>

    <div class="card">
      ${ticket.messages
        .map(
          (message) => `
            <div class="message ${escapeHtml(message.author_type)}">
              <div class="meta">
                <strong>${escapeHtml(message.author_type)}</strong>
                <span>${formatDate(message.created_at)}</span>
                <span class="badge">${escapeHtml(message.status)}</span>
              </div>
              <p>${escapeHtml(message.body_text)}</p>
              ${message.error ? `<p class="error">${escapeHtml(message.error)}</p>` : ""}
            </div>
          `,
        )
        .join("")}
    </div>

    <div class="card">
      <form id="reply-form">
        <textarea id="reply-text" placeholder="Ответ клиенту" required></textarea>
        <div class="row" style="margin-top: 10px">
          <button type="submit">Отправить</button>
        </div>
      </form>
      <p id="reply-error" class="error"></p>
    </div>
  `;

  bindLogout();

  document.querySelector("#save-status").addEventListener("click", async () => {
    const status = document.querySelector("#status").value;
    await api(`/tickets/${ticketId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    await renderTicket(ticketId);
  });

  document.querySelector("#reply-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const body_text = document.querySelector("#reply-text").value.trim();
    if (!body_text) return;
    try {
      await api(`/tickets/${ticketId}/messages`, {
        method: "POST",
        body: JSON.stringify({ body_text }),
      });
      await renderTicket(ticketId);
    } catch (err) {
      document.querySelector("#reply-error").textContent = err.message;
    }
  });
}

async function route() {
  const token = localStorage.getItem(TOKEN_KEY);
  if (!token) {
    renderLogin();
    return;
  }

  try {
    const match = location.hash.match(/^#\/tickets\/([0-9a-f-]+)$/);
    if (match) {
      await renderTicket(match[1]);
    } else {
      await renderTickets();
    }
  } catch (err) {
    if (localStorage.getItem(TOKEN_KEY)) {
      app.innerHTML = `<div class="card"><p class="error">${escapeHtml(err.message)}</p></div>`;
    }
  }
}

window.addEventListener("hashchange", route);
route();
