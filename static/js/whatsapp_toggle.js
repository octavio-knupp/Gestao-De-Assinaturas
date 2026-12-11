document.addEventListener("DOMContentLoaded", async () => {
    const toggle = document.getElementById("toggleWhats");
    if (!toggle) return;

    const feedback = document.getElementById("whatsapp-feedback");
    const token = document.querySelector("#whatsapp-csrf input").value;
    const manualButtons = document.querySelectorAll(".btn-whatsapp");
    let active = false;

    function applyState(value) {
        active = value;
        toggle.classList.toggle("active", active);
        toggle.setAttribute("aria-pressed", String(active));
        manualButtons.forEach(button => { button.hidden = active; });
    }

    try {
        const response = await fetch(toggle.dataset.statusUrl);
        if (!response.ok) throw new Error();
        applyState((await response.json()).active);
    } catch {
        feedback.textContent = "Não foi possível consultar a automação. Recarregue a página.";
        return;
    }

    toggle.disabled = false;
    toggle.addEventListener("click", async () => {
        toggle.disabled = true;
        feedback.textContent = "Salvando…";
        try {
            const response = await fetch(toggle.dataset.toggleUrl, {
                method: "POST",
                headers: {"Content-Type": "application/json", "X-CSRFToken": token},
                body: JSON.stringify({active: !active}),
            });
            if (!response.ok) throw new Error();
            applyState((await response.json()).active);
            feedback.textContent = active ? "Automação ativada." : "Automação desativada.";
        } catch {
            feedback.textContent = "Não foi possível salvar a configuração.";
        } finally {
            toggle.disabled = false;
        }
    });
});
