(() => {
  const apiUrl = (window.VOLTZ_API_URL || "").replace(/\/+$/, "");
  const cpfForm = document.querySelector("#cpf-form");
  const voteForm = document.querySelector("#vote-form");
  const ballot = document.querySelector("#ballot");
  const categoryList = document.querySelector("#categories");
  const status = document.querySelector("#status");
  const adminLink = document.querySelector("#admin-link");
  let voteToken = "";

  if (apiUrl) {
    adminLink.href = `${apiUrl}/admin`;
  } else {
    adminLink.hidden = true;
    status.textContent =
      "A votação ainda não está configurada. Defina a URL da API para publicar o site.";
  }

  async function send(path, body) {
    const response = await fetch(`${apiUrl}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail || "Não foi possível concluir esta etapa.");
    }
    return result;
  }

  function setStatus(message, kind = "error") {
    status.textContent = message;
    status.dataset.kind = kind;
  }

  cpfForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!apiUrl) return;

    const button = cpfForm.querySelector("button");
    button.disabled = true;
    setStatus("Verificando CPF...", "info");

    try {
      const result = await send("/api/verify-cpf", {
        cpf: cpfForm.elements.cpf.value,
      });
      voteToken = result.token;
      document.querySelector("#cpf-badge").textContent =
        `CPF verificado  ${result.masked_cpf}`;
      categoryList.replaceChildren();

      for (const [category, options] of Object.entries(result.categories)) {
        const fieldset = document.createElement("fieldset");
        fieldset.className = "category-card";
        const legend = document.createElement("legend");
        legend.textContent = category;
        const grid = document.createElement("div");
        grid.className = "option-grid";

        options.forEach((option) => {
          const label = document.createElement("label");
          label.className = "choice";
          const radio = document.createElement("input");
          radio.type = "radio";
          radio.name = category;
          radio.value = option;
          radio.required = true;
          radio.setAttribute("aria-label", `${category}: ${option}`);
          const text = document.createElement("span");
          text.textContent = option;
          label.append(radio, text);
          grid.append(label);
        });

        fieldset.append(legend, grid);
        categoryList.append(fieldset);
      }

      ballot.hidden = false;
      ballot.scrollIntoView({ behavior: "smooth", block: "start" });
      setStatus("CPF verificado. Escolha uma opção em cada categoria.", "success");
    } catch (error) {
      setStatus(error.message);
    } finally {
      button.disabled = false;
    }
  });

  voteForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!apiUrl || !voteToken) return;

    const button = voteForm.querySelector("button");
    button.disabled = true;
    setStatus("Registrando seu voto...", "info");
    const votes = Object.create(null);
    for (const [category, option] of new FormData(voteForm).entries()) {
      votes[category] = option;
    }

    try {
      const result = await send("/api/vote", { token: voteToken, votes });
      voteToken = "";
      ballot.hidden = true;
      cpfForm.reset();
      setStatus(result.message, "success");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (error) {
      setStatus(error.message);
    } finally {
      button.disabled = false;
    }
  });
})();
