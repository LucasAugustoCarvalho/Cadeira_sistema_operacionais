# Executável web e publicação

## Executar sem instalar Python
1. Abra `index.html` com Chrome, Edge ou Firefox atual, com conexão à internet.
2. Aguarde o carregamento do Pyodide 0.29.0 e da biblioteca cryptography pelo CDN jsDelivr.
3. Selecione uma etapa e use **Reiniciar / aplicar etapa**. A etapa 5 inclui todas as anteriores.
4. Digite `help` ou use os comandos rápidos. Para login, cadastro e criptografia, use o campo de senha/chave.
5. Para visualizar as cinco etapas em sequência, mantenha a etapa 5 e use **Executar demonstração cumulativa**.

Se abrir o arquivo diretamente for bloqueado por alguma política do navegador, publique-o conforme abaixo ou sirva localmente com `python -m http.server 8000` e abra http://localhost:8000.

## Deploy gratuito no GitHub Pages
1. Crie um repositório público em https://github.com/new, por exemplo `simulador-so`.
2. Envie os arquivos desta pasta para a raiz do repositório, especialmente `index.html` e `.nojekyll`. O HTML inclui os módulos Python embutidos; os arquivos .py são fornecidos para estudo e manutenção. Não envie arquivos pessoais ou segredos.
3. Acesse Settings > Pages > Build and deployment > Source > Deploy from a branch.
4. Selecione `main` e `/(root)` e clique em Save.
5. Após o GitHub concluir a publicação, abra o endereço indicado em Settings > Pages e teste a demonstração. O endereço normalmente segue `https://SEU-USUARIO.github.io/simulador-so/` (exemplo, não é um link já publicado).

Documentação oficial: https://docs.github.com/pt/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site

## Atualizar o HTML
Após alterar qualquer módulo Python ou a interface em `web_template.html`, execute `python build_web.py` e envie o novo `index.html` ao repositório.

## Validação e limitações
Os sete testes originais passaram. O adaptador foi testado em Python nativo com 12 comandos, inclusive autenticação, criptografia e escalonamento. O JavaScript passou na checagem de sintaxe do Node.js. Não foi possível testar a execução integral do Pyodide neste ambiente, que não resolve o domínio do CDN. Teste no navegador antes de entregar. Nenhum deploy público foi realizado. A página precisa de internet para carregar o runtime, e toda a sessão simulada é volátil. As limitações dos módulos originais permanecem. As credenciais root/root e demo são exclusivamente didáticas; não use senhas pessoais.

### Atualização de compatibilidade

Substitua o `index.html` antigo pelo corrigido e recarregue a página. O HTML incorpora os módulos Python, portanto não basta atualizar apenas `etapa3.py` no repositório. O ZIP atualizado contém ambos. O teste de regressão local passou; a execução completa no navegador ainda precisa ser verificada.
