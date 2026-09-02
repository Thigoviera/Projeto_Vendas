// Gerenciador de Autenticação para Login e Registro
const API_BASE = "/api/v1/auth";

document.addEventListener("DOMContentLoaded", () => {
  // Se já estiver autenticado, redireciona para o dashboard
  const token = localStorage.getItem("auth_token");
  if (token) {
    window.location.href = "/index.html";
    return;
  }

  const tabLogin = document.getElementById("tab-login");
  const tabRegister = document.getElementById("tab-register");
  const formLogin = document.getElementById("form-login");
  const formRegister = document.getElementById("form-register");
  const alertBox = document.getElementById("auth-alert");

  function showAlert(message) {
    alertBox.textContent = message;
    alertBox.classList.add("show");
  }

  function hideAlert() {
    alertBox.classList.remove("show");
    alertBox.textContent = "";
  }

  tabLogin.addEventListener("click", () => {
    tabLogin.classList.add("active");
    tabRegister.classList.remove("active");
    formLogin.style.display = "grid";
    formRegister.style.display = "none";
    hideAlert();
  });

  tabRegister.addEventListener("click", () => {
    tabRegister.classList.add("active");
    tabLogin.classList.remove("active");
    formLogin.style.display = "none";
    formRegister.style.display = "grid";
    hideAlert();
  });

  // Login
  formLogin.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert();
    const btn = formLogin.querySelector("button[type=submit]");
    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;

    btn.disabled = true;
    btn.textContent = "Entrando…";

    try {
      const response = await fetch(`${API_BASE}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Erro ao efetuar login.");
      }

      localStorage.setItem("auth_token", data.access_token);
      localStorage.setItem("auth_user", JSON.stringify(data.user));
      window.location.href = "/index.html";
    } catch (err) {
      showAlert(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "Entrar";
    }
  });

  // Registro
  formRegister.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert();
    const btn = formRegister.querySelector("button[type=submit]");
    const nome = document.getElementById("register-nome").value.trim();
    const email = document.getElementById("register-email").value.trim();
    const password = document.getElementById("register-password").value;

    btn.disabled = true;
    btn.textContent = "Criando conta…";

    try {
      const response = await fetch(`${API_BASE}/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ nome, email, password }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Erro ao criar conta.");
      }

      localStorage.setItem("auth_token", data.access_token);
      localStorage.setItem("auth_user", JSON.stringify(data.user));
      window.location.href = "/index.html";
    } catch (err) {
      showAlert(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "Criar conta gratuita";
    }
  });
});

