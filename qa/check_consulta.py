#!/usr/bin/env python3
"""Teste leve de QA do site de consulta ao CulturAZ Santo André.

Verifica a estrutura e as decisões do arquivo index.html publicado no
GitHub Pages (repositório culturaz-santo-andre/consulta-culturaz), sem
acesso à rede: a API ao vivo não precisa estar no ar para o teste passar.

Uso: python3 qa/check_consulta.py [caminho/para/index.html]
Saída 0 = todos os testes passaram; 1 = algum falhou.
"""
import re
import sys

CHECKS = []


def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco


def must(cond, detail=''):
    if not cond:
        raise AssertionError(detail or 'condição falsa')


@check('01 - arquivo é um HTML válido básico')
def _(html):
    must(html.startswith('<!DOCTYPE html>'), 'sem <!DOCTYPE html> no início')
    must('<html lang="pt-BR">' in html, 'sem <html lang="pt-BR">')
    must('</html>' in html, 'sem </html>')
    must('<head>' in html and '</head>' in html, 'sem <head>')
    must('<body>' in html and '</body>' in html, 'sem <body>')


@check('02 - título da página')
def _(html):
    must('<title>Consulta CulturAZ Santo André</title>' in html,
         'título diferente do esperado')


@check('03 - quatro abas, uma por entidade')
def _(html):
    tabs = re.findall(r'<button class="tab" role="tab" data-tab="([^"]+)"', html)
    must(sorted(tabs) == ['agentes', 'espacos', 'eventos', 'projetos'],
         f'abas encontradas: {tabs}')
    must(len(tabs) == len(set(tabs)), 'aba duplicada')


@check('04 - só uma aba ativa por vez')
def _(html):
    estados = re.findall(
        r'<button class="tab"[^>]*aria-selected="(true|false)"', html)
    must(len(estados) == 4, f'abas com aria-selected: {len(estados)} (esperado 4)')
    must(estados.count('true') == 1,
         f'abas ativas: {estados.count("true")} (esperado 1)')


@check('05 - busca por nome/área/bairro')
def _(html):
    must(re.search(r'<input id="q" type="search"', html),
         'sem <input id="q" type="search">')
    must('<button type="submit" id="searchBtn">Buscar</button>' in html,
         'sem botão Buscar (id=searchBtn)')


@check('06 - filtros de área, tipo, bairro, ano e ordenação')
def _(html):
    for fid in ('fArea', 'fTipo', 'fBairro', 'fAno', 'fOrdem'):
        must(f'<select id="{fid}">' in html, f'sem <select id="{fid}">')


@check('07 - botão Mostrar mais resultados')
def _(html):
    must('<button class="more" id="more"' in html,
         'sem botão id="more"')
    must('Mostrar mais resultados' in html,
         'sem texto "Mostrar mais resultados"')


@check('08 - 10 resultados por vez')
def _(html):
    m = re.search(r'\bPAGE\s*=\s*(\d+)', html)
    must(m is not None, 'constante PAGE não encontrada')
    must(m.group(1) == '10', f'PAGE={m.group(1)} (esperado 10)')


@check('09 - amarelo do Buscar é #f2b705')
def _(html):
    must('--accent:#f2b705' in html.replace(' ', ''),
         'variável --accent diferente de #f2b705')


@check('10 - aba ativa usa o amarelo, não o verde')
def _(html):
    m = re.search(r'\.tab\[aria-selected="true"\]\{([^}]*)\}', html)
    must(m is not None, 'regra .tab[aria-selected="true"] não encontrada')
    regra = m.group(1)
    must('var(--accent)' in regra, f'regra sem var(--accent): {regra}')
    must('var(--brand)' not in regra, f'regra ainda usa var(--brand): {regra}')


@check('11 - botão Buscar usa o amarelo')
def _(html):
    m = re.search(r'\.searchbox button\{([^}]*)\}', html)
    must(m is not None, 'regra .searchbox button não encontrada')
    must('var(--accent)' in m.group(1),
         f'botão Buscar sem var(--accent): {m.group(1)}')


@check('12 - consulta a API pública ao vivo (sem amostra embutida)')
def _(html):
    must('https://culturaz.santoandre.sp.gov.br/api' in html,
         'sem URL base da API do CulturAZ')
    must('fetch(' in html, 'sem chamada fetch( à API')
    must(len(html) < 200_000,
         f'arquivo com {len(html)} bytes (esperado < 200 KB; amostra embutida?)')


@check('13 - rodapé com créditos e links')
def _(html):
    m = re.search(r'<div class="credits">(.*?)</div>', html, re.S)
    must(m is not None, 'sem <div class="credits">')
    rodape = m.group(1)
    must('2026' in rodape, 'sem 2026 no rodapé')
    must('Design' in rodape and '@leokoga' in rodape,
         'sem "Design @leokoga" no rodapé')
    must('Concepção' in rodape and '@rodrigosmul' in rodape,
         'sem "Concepção @rodrigosmul" no rodapé')
    must('href="https://crewid.com.br"' in rodape,
         'sem link https://crewid.com.br no @leokoga')
    must('href="https://www.instagram.com/rodrigosmul/"' in rodape,
         'sem link do Instagram no @rodrigosmul')


@check('14 - créditos centralizados')
def _(html):
    m = re.search(r'\.credits\{([^}]*)\}', html)
    must(m is not None, 'regra .credits não encontrada')
    must('text-align:center' in m.group(1).replace(' ', ''),
         f'.credits sem text-align:center: {m.group(1)}')


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else 'index.html'
    try:
        with open(path, encoding='utf-8') as f:
            html = f.read()
    except OSError as e:
        print(f'ERRO: não consegui ler {path}: {e}')
        return 1
    falhas = 0
    for name, fn in CHECKS:
        try:
            fn(html)
            print(f'PASS {name}')
        except AssertionError as e:
            falhas += 1
            print(f'FAIL {name}: {e}')
    print(f'\n{len(CHECKS) - falhas}/{len(CHECKS)} testes passaram')
    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
