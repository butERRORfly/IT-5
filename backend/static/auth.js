async function uploadRegistrationDocuments(formData, uploadUrl, headers) {
    for (const purpose of ["passport", "driver_license"]) {
        const documentField = `${purpose}_document`;
        const upload = new FormData();
        upload.set("purpose", purpose);
        upload.set("file", formData.get(documentField));

        const response = await fetch(uploadUrl, {
            method: "POST",
            headers,
            credentials: "same-origin",
            body: upload,
        });
        const result = await response.json().catch(() => null);
        if (!response.ok || !result?.upload_id) {
            const label = purpose === "passport" ? "паспорт" : "водительское удостоверение";
            return `Не удалось загрузить ${label}. ${result?.message ?? "Попробуйте ещё раз."}`;
        }

        formData.delete(documentField);
        formData.set(`${purpose}_upload_id`, result.upload_id);
    }

    return null;
}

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
            if (form.dataset.uploadUrl) {
                const error = await uploadRegistrationDocuments(formData, form.dataset.uploadUrl, headers);
                if (error) {
                    formError.textContent = error;
                    formError.hidden = false;
                    return;
                }
            }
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
