"""Adaptador da interface web: reutiliza o mesmo terminal Python."""
import getpass
import pprint
import shlex
from main import OS, HELP

class BrowserTerminal:
    def __init__(self, stage=5):
        self.os = OS(int(stage))

    def execute(self, line, secret=''):
        try:
            args = shlex.split(line)
            if not args:
                return ''
            if args[0] in ('exit', 'quit'):
                return 'Para encerrar, feche a página. Reiniciar limpa a simulação.'
            if args[0] in ('login', 'useradd', 'encrypt_file', 'decrypt_file') and not secret:
                return 'ERRO: preencha o campo Senha / chave antes de executar.'
            # O terminal original usa getpass; a interface fornece o segredo
            # sem colocar seu conteúdo no histórico de comandos.
            original = getpass.getpass
            try:
                getpass.getpass = lambda *a, **kw: secret
                result = self.os.execute(line)
            finally:
                getpass.getpass = original
            if isinstance(result, bytes):
                if len(result) > 16384:
                    return repr(result[:16384]) + '\n[Saída truncada]'
                try:
                    return result.decode('utf-8') if all(c == 9 or c == 10 or c == 13 or c >= 32 for c in result) else repr(result)
                except UnicodeDecodeError:
                    return repr(result)
            return 'OK' if result is None else result if isinstance(result, str) else pprint.pformat(result, width=100)
        except Exception as e:
            return f'ERRO: {type(e).__name__}: {e}'

    def prompt(self):
        s = self.os.security
        return f'{s.user if s else "sim"}:{self.os.fs.cwd}> '
