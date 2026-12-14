const authForm = document.querySelector("[data-auth-form]");
const formError = authForm.querySelector("[data-form-error]");
const submitButton = authForm.querySelector('button[type="submit"]');

authForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submitButton.disabled) {
        return;
    }

    submitButton.disabled = true;
    formError.hidden = true;

    try {
        const headers = { "Content-Type": "application/json" };
        if (authForm.dataset.csrfToken) {
            headers["X-CSRF-Token"] = authForm.dataset.csrfToken;
        }
        const response = await fetch(authForm.action, {
            method: "POST",
            headers,
            credentials: "same-origin",
            body: JSON.stringify(Object.fromEntries(new FormData(authForm))),
        });

        if (response.ok) {
            window.location.assign(authForm.dataset.successUrl);
            return;
        }

        const error = await response.json().catch(() => null);
        formError.textContent = error?.message ?? "Не удалось выполнить запрос. Попробуйте ещё раз.";
        formError.hidden = false;
    } catch {
        formError.textContent = "Сервер недоступен. Попробуйте ещё раз.";
        formError.hidden = false;
    } finally {
        submitButton.disabled = false;
    }
});
