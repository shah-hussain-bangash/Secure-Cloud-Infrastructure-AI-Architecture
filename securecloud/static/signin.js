"use strict";
// Fictional visual interaction only: no account, session, storage or network requests.
const user = document.getElementById("demo-user");
const password = document.getElementById("demo-password");
const feedback = document.getElementById("signin-feedback");
const toggle = document.getElementById("toggle-password");
const demoUsername = "demo.architect";
const demoPassword = "SecureCloud-Demo-2026";

document.getElementById("fill-demo").addEventListener("click", () => {
  user.value = demoUsername;
  password.value = demoPassword;
  document.getElementById("demo-signin").querySelector("[type=submit]").focus();
});
toggle.addEventListener("click", () => {
  const showing = password.type === "password";
  password.type = showing ? "text" : "password";
  toggle.textContent = showing ? "Hide" : "Show";
  toggle.setAttribute("aria-pressed", String(showing));
});
document.getElementById("demo-signin").addEventListener("submit", event => {
  event.preventDefault();
  if (user.value !== demoUsername || password.value !== demoPassword) {
    feedback.textContent = "Use the fictional demo credentials shown below.";
    password.value = "";
    password.focus();
    return;
  }
  password.value = "";
  window.location.assign("/");
});
