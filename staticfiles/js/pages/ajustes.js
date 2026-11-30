const saldosEstoque = JSON.parse(
    document.getElementById('saldos-estoque').textContent
);

const materialSelect = document.getElementById('id_material');
const quantidadeInput = document.getElementById('id_quantidade_contada');
const saldoAtual = document.getElementById('saldo_atual');

const quantidadeAnteriorPreview = document.getElementById('quantidade_anterior_preview');
const novoSaldoPreview = document.getElementById('novo_saldo_preview');
const diferencaPreview = document.getElementById('diferenca_preview');
const previewStatus = document.getElementById('ajuste_preview_status');

const formAjuste = document.getElementById('form_ajuste');
const btnRegistrar = document.getElementById('btn_registrar');

// Atualiza os indicadores da previa
function atualizarPrevia() {
    const materialId = materialSelect.value;

    // Limpa os indicadores anteriores
    quantidadeAnteriorPreview.textContent = '—';
    novoSaldoPreview.textContent = '—';
    diferencaPreview.textContent = '—';

    diferencaPreview.classList.remove(
        'ajuste-positive',
        'ajuste-negative',
        'ajuste-neutral'
    );

    diferencaPreview.classList.add('ajuste-neutral');

    previewStatus.textContent = '';

    // Verifica se existe um material selecionado
    if (!materialId || saldosEstoque[materialId] === undefined) {
        saldoAtual.textContent = 'Selecione um material.';
        previewStatus.textContent = 'Selecione um material.';
        return;
    }

    const saldo = Number(saldosEstoque[materialId]);

    saldoAtual.textContent = `${saldo} unidade(s)`;
    quantidadeAnteriorPreview.textContent = saldo;

    // Verifica se a quantidade digitada e invalida
    if (quantidadeInput.validity.badInput) {
        previewStatus.textContent = 'Quantidade inválida.';
        return;
    }

    // Aguarda o preenchimento da quantidade
    if (quantidadeInput.value === '') {
        previewStatus.textContent = 'Informe a quantidade contada.';
        return;
    }

    const quantidade = Number(quantidadeInput.value);

    if (!Number.isInteger(quantidade) || quantidade < 0) {
        previewStatus.textContent = 'Quantidade inválida.';
        return;
    }

    // Calcula a diferenca para exibicao
    const diferenca = quantidade - saldo;

    novoSaldoPreview.textContent = quantidade;

    diferencaPreview.textContent =
        diferenca > 0 ? `+${diferenca}` : diferenca;

    diferencaPreview.classList.remove('ajuste-neutral');

    // Aplica a cor correspondente
    if (diferenca > 0) {
        diferencaPreview.classList.add('ajuste-positive');
    } else if (diferenca < 0) {
        diferencaPreview.classList.add('ajuste-negative');
    } else {
        diferencaPreview.classList.add('ajuste-neutral');
    }
}

// Atualiza a previa ao alterar os campos
materialSelect.addEventListener('change', atualizarPrevia);
quantidadeInput.addEventListener('input', atualizarPrevia);

// Evita cliques repetidos durante o envio
formAjuste.addEventListener('submit', function(event) {
    if (btnRegistrar.disabled) {
        event.preventDefault();
        return;
    }

    btnRegistrar.disabled = true;
    btnRegistrar.textContent = 'Registrando...';
});

// Restaura o botao ao retornar para a pagina
window.addEventListener('pageshow', function() {
    btnRegistrar.disabled = false;
    btnRegistrar.textContent = 'Registrar ajuste';
});

// Inicializa a previa
atualizarPrevia();
