const form = document.querySelector('#form');
const resultado = document.querySelector('#resultado');
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const campos = [
    ['nome', v => v.trim().length >= 3, 'Informe um nome com pelo menos 3 caracteres.'],
    ['email', v => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim()), 'Informe um e-mail válido.'],
    ['assunto', v => v !== '', 'Selecione um assunto.'],
    ['mensagem', v => v.trim().length >= 10, 'Escreva uma mensagem com pelo menos 10 caracteres.']
  ];
  campos.forEach(([id]) => document.getElementById(id).removeAttribute('aria-invalid'));
  for (const [id, validar, erro] of campos) {
    const campo = document.getElementById(id);
    if (!validar(campo.value)) {
      campo.setAttribute('aria-invalid', 'true');
      resultado.className = 'error';
      resultado.textContent = erro;
      campo.focus();
      return;
    }
  }
  const botao = form.querySelector('button');
  botao.disabled = true;
  try {
    const dados = Object.fromEntries(campos.map(([id]) => [id, document.getElementById(id).value.trim()]));
    const resposta = await fetch('/api/solicitacoes', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(dados)});
    const retorno = await resposta.json();
    if (!resposta.ok) throw new Error(retorno.erro);
    resultado.className = 'success';
    resultado.textContent = `Solicitação registrada com sucesso! Protocolo: ${retorno.id}.`;
    form.reset();
  } catch (erro) {
    resultado.className = 'error';
    resultado.textContent = 'Não foi possível registrar. Verifique se o servidor está em execução. ' + erro.message;
  } finally { botao.disabled = false; }
});
