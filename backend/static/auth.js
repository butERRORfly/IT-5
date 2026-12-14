for (const form of document.querySelectorAll("[data-auth-form]")) {
    const formError = form.querySelector("[data-form-error]");
    const formSuccess = form.querySelector("[data-form-success]");
    const submitButton = form.querySelector('button[type="submit"]');

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (submitButton.disabled) {
            return;
        }

        submitButton.disabled = true;
        formError.hidden = true;
        if (formSuccess) {
            formSuccess.hidden = true;
        }

        try {
            const headers = {};
            if (form.dataset.csrfToken) {
                headers["X-CSRF-Token"] = form.dataset.csrfToken;
            }
            const formData = new FormData(form);
            let body = formData;
            if (form.enctype !== "multipart/form-data") {
                headers["Content-Type"] = "application/json";
                body = JSON.stringify(Object.fromEntries(formData));
            }
            const response = await fetch(form.action, {
                method: "POST",
                headers,
                credentials: "same-origin",
                body,
            });

            if (response.ok) {
                if (form.dataset.successUrl) {
                    window.location.assign(form.dataset.successUrl);
                } else {
                    form.reset();
                    formSuccess.hidden = false;
                }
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
}
