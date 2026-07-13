(function () {
    "use strict";
    const endpoint = document.currentScript.dataset.eventsOcrUrl;

    function getCookie(name) {
        const cookie = document.cookie
            .split(";")
            .map(value => value.trim())
            .find(value => value.startsWith(name + "="));
        return cookie ? decodeURIComponent(cookie.slice(name.length + 1)) : "";
    }

    function resize(textarea) {
        textarea.style.height = "auto";
        textarea.style.height = textarea.scrollHeight + "px";
    }

    document.addEventListener("DOMContentLoaded", function () {
        const chooser = document.querySelector("#id_image-chooser");
        const ocrField = document.querySelector('[name="ocr_text"]');
        if (!chooser || !ocrField || document.getElementById("run-ocr-button")) {
            return;
        }

        const button = document.createElement("button");
        button.textContent = "Run OCR";
        button.id = "run-ocr-button";
        button.type = "button";
        button.className = "button";
        button.style.marginTop = "1rem";
        chooser.appendChild(button);

        button.addEventListener("click", async function () {
            const imageInput = document.querySelector('input[name="image"]');
            const imageId = imageInput ? imageInput.value : "";
            if (!imageId) {
                window.alert("Please select an image first.");
                return;
            }

            button.disabled = true;
            button.textContent = "Running OCR...";
            try {
                const body = new URLSearchParams({image_id: imageId});
                const response = await fetch(endpoint, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/x-www-form-urlencoded",
                        "X-CSRFToken": getCookie("csrftoken"),
                    },
                    body: body.toString(),
                });
                const data = await response.json();
                if (!response.ok || !data.text) {
                    throw new Error(data.error || "OCR failed.");
                }
                ocrField.value = data.text.replace(/\n\n/g, "___DOUBLE_NL___")
                    .replace(/\n/g, " ")
                    .replace(/___DOUBLE_NL___/g, "\n\n");
                resize(ocrField);
            } catch (error) {
                window.alert(error.message || "OCR failed.");
            } finally {
                button.disabled = false;
                button.textContent = "Run OCR";
            }
        });
    });
}());
