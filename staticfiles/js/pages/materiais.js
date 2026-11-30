function inicializarPreviaImagem() {
    const input = document.querySelector("[data-material-image-input]");
    const preview = document.querySelector("[data-material-preview]");
    const placeholder = document.querySelector("[data-material-placeholder]");

    if (!input || !preview || !placeholder) {
        return;
    }

    const imagemOriginal = preview.getAttribute("src");

    let imagemTemporaria = null;

    function restaurarImagem() {
        if (imagemOriginal) {
            preview.src = imagemOriginal;
            preview.hidden = false;
            placeholder.hidden = true;
        } else {
            preview.removeAttribute("src");
            preview.hidden = true;
            placeholder.hidden = false;
        }
    }

    // Atualiza a previa ao selecionar um arquivo
    input.addEventListener("change", () => {
        const arquivo = input.files[0];

        if (imagemTemporaria) {
            URL.revokeObjectURL(imagemTemporaria);
            imagemTemporaria = null;
        }

        if (!arquivo || (arquivo.type && !arquivo.type.startsWith("image/"))) {
            restaurarImagem();
            return;
        }

        imagemTemporaria = URL.createObjectURL(arquivo);

        preview.src = imagemTemporaria;
        preview.hidden = false;
        placeholder.hidden = true;
    });

    preview.addEventListener("error", () => {
        preview.hidden = true;
        placeholder.hidden = false;
    });
}

inicializarPreviaImagem();
