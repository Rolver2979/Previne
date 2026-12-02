import json
import re
import sqlite3
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html import escape

BASE = Path(__file__).resolve().parent
BANCO = BASE / 'previne.db'

def iniciar_banco():
    with sqlite3.connect(BANCO) as con:
        con.execute('''CREATE TABLE IF NOT EXISTS solicitacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL, email TEXT NOT NULL,
            assunto TEXT NOT NULL, mensagem TEXT NOT NULL,
            criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')

class Servidor(BaseHTTPRequestHandler):
    def responder(self, status, dados, tipo='application/json; charset=utf-8'):
        corpo = json.dumps(dados, ensure_ascii=False).encode() if isinstance(dados, dict) else dados
        self.send_response(status)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(corpo)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        arquivos = {'/': ('index.html', 'text/html'), '/index.html': ('index.html', 'text/html'), '/style.css': ('style.css', 'text/css'), '/script.js': ('script.js', 'text/javascript'), '/logo.png': ('logo.png', 'image/png'), '/favicon.png': ('favicon.png', 'image/png')}
        if self.path in arquivos:
            nome, tipo = arquivos[self.path]
            return self.responder(200, (BASE / nome).read_bytes(), tipo if tipo.startswith('image/') else tipo + '; charset=utf-8')
        if self.path == '/consulta':
            with sqlite3.connect(BANCO) as con:
                registros = con.execute('SELECT id,nome,email,assunto,mensagem,criado_em FROM solicitacoes ORDER BY id DESC').fetchall()
            linhas = ''.join('<tr>' + ''.join('<td>' + escape(str(v)) + '</td>' for v in registro) + '</tr>' for registro in registros)
            pagina = '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Consulta local | Previne</title><link rel="stylesheet" href="/style.css"><main><section><a href="/">Voltar ao Previne</a><h1>Solicitações registradas</h1><p>Consulta local para demonstração acadêmica. Horários em UTC.</p><div style="overflow-x:auto"><table><thead><tr><th>ID</th><th>Nome</th><th>E-mail</th><th>Assunto</th><th>Mensagem</th><th>Registro</th></tr></thead><tbody>' + linhas + '</tbody></table></div><p>Total: ' + str(len(registros)) + '</p></section></main></html>'
            return self.responder(200, pagina.encode(), 'text/html; charset=utf-8')
        self.responder(404, {'erro': 'Página não encontrada.'})

    def do_POST(self):
        if self.path != '/api/solicitacoes':
            return self.responder(404, {'erro': 'Rota não encontrada.'})
        if self.headers.get_content_type() != 'application/json':
            return self.responder(415, {'erro': 'Formato inválido.'})
        try:
            tamanho = int(self.headers.get('Content-Length', '0'))
            if not 0 < tamanho <= 16384:
                return self.responder(400, {'erro': 'Tamanho inválido.'})
            dados = json.loads(self.rfile.read(tamanho))
            nome, email, assunto, mensagem = [dados[k].strip() for k in ('nome','email','assunto','mensagem')]
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.responder(400, {'erro': 'Dados inválidos.'})
        if not (3 <= len(nome) <= 120 and len(email) <= 254 and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email) and assunto in ('Prevenção','Regularização','Outros') and 10 <= len(mensagem) <= 2000):
            return self.responder(400, {'erro': 'Revise os campos do formulário.'})
        try:
            with sqlite3.connect(BANCO) as con:
                cursor = con.execute('INSERT INTO solicitacoes (nome,email,assunto,mensagem) VALUES (?,?,?,?)', (nome,email,assunto,mensagem))
                protocolo = cursor.lastrowid
        except sqlite3.Error:
            return self.responder(500, {'erro': 'Não foi possível gravar. Tente novamente.'})
        self.responder(201, {'id': protocolo})

if __name__ == '__main__':
    iniciar_banco()
    print('Previne: http://127.0.0.1:8000 | Consulta: http://127.0.0.1:8000/consulta', flush=True)
    ThreadingHTTPServer(('127.0.0.1', 8000), Servidor).serve_forever()
