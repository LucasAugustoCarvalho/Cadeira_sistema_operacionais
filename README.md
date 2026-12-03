# Simulador integrado de Sistema Operacional

Projeto didático em Python 3.10+, composto de cinco etapas cumulativas. Todos os dados são mantidos em RAM; o disco, SSD, RAID, CPU e memória são abstrações, não dispositivos reais.

## Instalação e execução

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py --stage 5
```

O terminal começa como root (senha didática `root`). Digite `help` para a lista de comandos e `exit` para sair. Não use senhas reais. Os comandos utilizam argumentos posicionais e tamanhos em bytes, diferentemente de algumas flags dos exemplos do professor.

## Estrutura e dependências

| Arquivo | Responsabilidade | Integração |
|---|---|---|
| etapa1.py | Árvore, CRUD, i-nodes, blocos, mapa | Base |
| etapa2.py | SSTF/FCFS, SSD, RAID 5 | E/S acionada por leitura/gravação da etapa 1 |
| etapa3.py | Identidade, ACL POSIX, criptografia, auditoria | Autoriza operações da etapa 1, criptografa antes da etapa 2 |
| etapa4.py | RAM reservada, paginação, LRU, swap | Swap gera E/S na etapa 2; comandos administrativos protegidos pela etapa 3 |
| etapa5.py | Processos, threads, mutex, prioridade + RR | Usa memória da etapa 4, E/S da etapa 2 e privilégios da etapa 3 |
| main.py | Terminal e composição dos módulos | Ativa etapas cumulativamente |
| demo.py | Demonstrações cumulativas | Executa cenários sem interação |
| test_simulador.py | Testes automatizados | unittest |

## Etapa 1 — Sistema de arquivos

Execute `python main.py --stage 1`.

```text
mkdir /sistema
mkdir /sistema/logs
create /sistema/logs/app.log 10240
tree
fs_status
cd /sistema/logs
write_file app.log "Novo Registro"
read_file app.log
mv app.log novo.log
rm novo.log
cd /
```

128 blocos de 4096 bytes. Cada objeto possui um bloco de metadados (i-node simulado) e arquivos possuem uma lista de blocos de dados. O mapa usa I (inode), D (dados), . (livre). O arquivo de 10240 bytes ocupa três blocos de dados, com 2048 bytes de fragmentação interna. A alocação indexada não exige contiguidade; fragmentação externa e compactação do disco não são necessárias. Diretórios não vazios não podem ser removidos.

## Etapa 2 — Entrada e saída

Execute `python main.py --stage 2`.

```text
disk_schedule 53 98 183 37 122 14
create /planilha.csv 8192
io_status
raid_status
raid_fail 1
read_file /planilha.csv
raid_rebuild 1
medium SSD
write_file /planilha.csv "Teste SSD"
ssd_status
```

SSTF atende a trilha mais próxima (208 trilhas no exemplo); FCFS pode ser selecionado com `disk_algorithm FCFS`. Cada gravação de dados é espelhada no arranjo RAID 5 simulado, com paridade XOR rotativa entre três discos. Uma falha pode ser recuperada e reconstruída; duas falhas tornam o arranjo indisponível. A leitura valida os dados reconstruídos contra a representação lógica. SSD usa remapeamento para páginas com menor desgaste, sem deslocamento de braço.

## Etapa 3 — Segurança

Execute `python main.py --stage 3`.

```text
create /config.sys
write_file /config.sys "segredo"
chmod /config.sys 600
groupadd devs
useradd carlos devs
login carlos
read_file /config.sys
login root
encrypt_file /config.sys
antivirus_scan /
decrypt_file /config.sys
audit
```

As senhas são solicitadas interativamente. O hash usa PBKDF2-HMAC-SHA256 com salt aleatório e 200 mil iterações. Permissões rwx para proprietário, grupo e outros; root tem acesso administrativo. Fernet fornece criptografia autenticada, com chave derivada de senha. O conteúdo cifrado é gravado nos blocos e no RAID. A varredura compara SHA-256 e procura marcadores didáticos `EICAR` e `MALWARE_TEST` em arquivos não cifrados. Não é um antivírus real.

## Etapa 4 — Memória

Execute `python main.py --stage 4`.

```text
mem_create driver 524288 critical
mem_create net 1048576 critical
mem_create crypto 524288 critical
mem_release net
memory_status
memory_compact
mem_create app 40960
translate_address app 0
translate_address app 1
translate_address app 2
translate_address app 3
translate_address app 4
translate_address app 5
translate_address app 6
translate_address app 7
translate_address app 8
translate_address app 0
memory_status
```

Região reservada de 4 MiB, dos quais 1 MiB pertence ao kernel. Região dinâmica de oito molduras de 4 KiB, com paginação sob demanda e LRU global. A compactação move somente alocações simuladas da área reservada. O swap registra páginas expulsas e gera eventos de E/S; não guarda bytes reais de memória. Endereço físico = base da região dinâmica + moldura × tamanho da página + deslocamento.

## Etapa 5 — Processos

Execute `python main.py --stage 5`.

```text
create_process App_Web 8 1 32768 normal 3:4
create_process App_Render 5 2 32768 normal random
create_process App_Outro 4 1 32768 normal
schedule 2 3
memory_status
schedule 2
metrics
```

Prioridade numérica menor significa prioridade maior. RR dentro de cada prioridade; chegada de tarefa de prioridade superior pode interromper a atual. Cada tick representa 1 ms e referencia uma página pseudoaleatória (semente 42). Syscalls são agendadas pelo tempo de CPU consumido, não pelo relógio global; `3:4` significa bloquear após três instruções por quatro ticks. WT conta somente tempo na fila pronta; TAT = conclusão - chegada; tempo bloqueado é contado separadamente. Trocas contam mudanças diretas entre contextos de CPU, não transições para ociosidade.

### Threads e mutex (nova sessão)

```text
create_process Pai 4 1 32768 normal
mutex_action 101 0 lock buffer
mutex_action 101 3 unlock buffer
thread_create 101 T2 2 0:lock:buffer
schedule 2
metrics
```

Threads possuem contextos escalonáveis próprios e compartilham a memória virtual do processo pai. Um mutex ocupado bloqueia o contexto concorrente. O desbloqueio permite nova tentativa de aquisição. A memória é liberada quando o último contexto encerra. Uma tentativa de aquisição bloqueada consome um tick de despacho sem instrução útil. Deadlock global de mutex é detectado.

## Demonstrações e testes

```bash
python demo.py --stage 1
python demo.py --stage 2
python demo.py --stage 3
python demo.py --stage 4
python demo.py --stage 5
python -m unittest -v
```

## Limites e decisões

- Uma estratégia física (indexada) foi escolhida conforme autorização do professor; RAID 5, SSTF/FCFS e LRU são as estratégias implementadas.
- I-nodes são estruturas Python, não estruturas binárias persistidas. O disco lógico é a fonte primária; o RAID valida/reconstrói dados, mas não é um backend exclusivo. Remoções liberam blocos lógicos, sem limpeza física do RAID.
- Swap e syscalls usam eventos de E/S abstratos; não executam leitura de um arquivo específico nem simulam latência a partir do deslocamento do braço. Page faults são tratados no próprio tick, sem bloqueio adicional. SSD é um modelo simplificado de desgaste.
- Kernel/usuário são privilégios simulados dentro do terminal, não isolamento real do sistema operacional hospedeiro. Grupos são únicos por usuário. A senha inicial é apenas para demonstração.
- Métricas e linhas do tempo são calculadas pelo simulador; podem divergir dos exemplos ilustrativos do enunciado, que não são totalmente consistentes com os bursts e quantum informados.
- Não há persistência nem interface gráfica externa; o mapa visual é textual no terminal. O projeto não usa threads reais do Python, pois a concorrência é simulada por ticks.

## Versão web

Abra `index.html` em um navegador moderno com internet. A página incorpora os cinco módulos Python e utiliza Pyodide. Consulte `PUBLICACAO.md` para instruções de execução, hospedagem no GitHub Pages e limitações da validação. `build_web.py` regenera o HTML quando o código é alterado.

## Correção de compatibilidade web

A derivação PBKDF2-HMAC-SHA256 passou a usar `cryptography.hazmat.primitives.kdf.pbkdf2.PBKDF2HMAC`, com os mesmos 200.000 ciclos, salt e chave de 32 bytes, sem depender de `hashlib.pbkdf2_hmac` (ausente no ambiente Pyodide observado). A alteração vale para cadastro, login e criptografia. O HTML foi reconstruído com o código corrigido. O teste de regressão simula a ausência da função e valida as cinco etapas, autenticação e criptografia/descriptografia, inclusive a rejeição de credenciais e chave inválidas. O teste completo no navegador continua pendente.
