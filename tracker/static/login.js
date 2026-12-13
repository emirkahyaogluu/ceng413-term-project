const password = document.getElementById("password");
const reveal = document.querySelector(".field button");
reveal.hidden = false;
reveal.addEventListener("click", () => {
  const show = password.type === "password";
  password.type = show ? "text" : "password";
  reveal.setAttribute("aria-pressed", String(show));
});
