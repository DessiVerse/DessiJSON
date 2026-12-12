import ast
import json
import operator
import os
import random
import re
import unicodedata

PASTA_CODIGO = os.path.dirname(os.path.abspath(__file__))
NOME_PADRAO = "DessiJSON"
STOPWORDS = {
    "a", "o", "as", "os", "um", "uma", "de", "do", "da", "dos", "das",
    "e", "em", "no", "na", "nos", "nas", "pra", "pro", "para", "por",
    "com", "que", "se", "eu", "vc", "voce", "me", "te", "ele", "ela",
    "eh", "é", "ta", "tá", "to", "tô", "nao", "não",
}
OPERADORES = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}


def caminhos_memoria():
    pasta = PASTA_CODIGO
    try:
        from kivy.app import App

        app = App.get_running_app()
        if app and app.user_data_dir:
            os.makedirs(app.user_data_dir, exist_ok=True)
            pasta = app.user_data_dir
    except Exception:
        pass
    return os.path.join(pasta, "memoria.json"), os.path.join(pasta, "memoria.tmp")


def memoria_inicial():
    return {
        "nome_ia": NOME_PADRAO,
        "fatos": {},
        "respostas": [],
        "ultimo_assunto": "",
        "ultimo_indice": None,
        "ultima_fala": "",
        "ultima_pergunta": "",
    }


def carregar_memoria():
    arq, _ = caminhos_memoria()
    if not os.path.exists(arq):
        dados = memoria_inicial()
        salvar_memoria(dados)
        return dados
    try:
        with open(arq, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except (json.JSONDecodeError, OSError):
        dados = memoria_inicial()
    for k, v in memoria_inicial().items():
        dados.setdefault(k, v)
    if not str(dados.get("nome_ia", "")).strip():
        dados["nome_ia"] = NOME_PADRAO
    for item in dados["respostas"]:
        if "respostas" not in item:
            antiga = item.pop("resposta", "").strip()
            item["respostas"] = [antiga] if antiga else []
    return dados


def salvar_memoria(dados):
    arq, tmp = caminhos_memoria()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    os.replace(tmp, arq)


def obter_nome(dados):
    nome = str(dados.get("nome_ia", "")).strip()
    return nome if nome else NOME_PADRAO


def definir_nome(dados, novo_nome):
    limpo = " ".join(novo_nome.strip().split())
    if not limpo:
        return False
    dados["nome_ia"] = limpo[:30]
    salvar_memoria(dados)
    return True


def limpar_texto(texto):
    sem = unicodedata.normalize("NFKD", texto)
    sem = "".join(c for c in sem if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9\s]", " ", sem).strip()


def extrair_palavras(texto):
    palavras = limpar_texto(texto).split()
    uteis = [p for p in palavras if p not in STOPWORDS and len(p) > 1]
    return set(uteis if uteis else palavras)


def ensinar_resposta(dados, pergunta, resposta):
    nova = resposta.strip()
    if not nova:
        return
    palavras = sorted(extrair_palavras(pergunta))
    for i, item in enumerate(dados["respostas"]):
        if item["palavras"] == palavras:
            if nova not in item["respostas"]:
                item["respostas"].append(nova)
            dados["ultimo_indice"] = i
            dados["ultima_fala"] = nova
            if palavras:
                dados["ultimo_assunto"] = palavras[0]
            salvar_memoria(dados)
            return
    dados["respostas"].append({"pergunta": pergunta.strip(), "palavras": palavras, "respostas": [nova]})
    dados["ultimo_indice"] = len(dados["respostas"]) - 1
    dados["ultima_fala"] = nova
    if palavras:
        dados["ultimo_assunto"] = palavras[0]
    salvar_memoria(dados)


def adicionar_variacao_ultima(dados, resposta):
    i = dados.get("ultimo_indice")
    nova = resposta.strip()
    if i is None or not nova or i >= len(dados["respostas"]):
        return False
    lista = dados["respostas"][i]["respostas"]
    if nova not in lista:
        lista.append(nova)
    salvar_memoria(dados)
    return True


def corrigir_ultima(dados, resposta):
    i = dados.get("ultimo_indice")
    ruim = dados.get("ultima_fala", "")
    nova = resposta.strip()
    if not nova:
        return False
    if i is None or i >= len(dados["respostas"]):
        pergunta = dados.get("ultima_pergunta", "").strip()
        if not pergunta:
            return False
        ensinar_resposta(dados, pergunta, nova)
        return True
    lista = dados["respostas"][i]["respostas"]
    if ruim in lista:
        lista.remove(ruim)
    if nova not in lista:
        lista.append(nova)
    dados["ultima_fala"] = nova
    salvar_memoria(dados)
    return True


def salvar_fato(dados, chave, valor):
    chave_limpa = limpar_texto(chave)
    if not chave_limpa:
        return False
    dados["fatos"][chave_limpa] = valor.strip()
    salvar_memoria(dados)
    return True


def buscar_fato(dados, texto):
    limpo = limpar_texto(texto)
    for chave, valor in dados["fatos"].items():
        if chave in limpo:
            return f"{chave}: {valor}"
    return ""


def _avaliar_no(no):
    if isinstance(no, ast.Expression):
        return _avaliar_no(no.body)
    if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
        return no.value
    if isinstance(no, ast.UnaryOp) and isinstance(no.op, (ast.UAdd, ast.USub)):
        v = _avaliar_no(no.operand)
        return v if isinstance(no.op, ast.UAdd) else -v
    if isinstance(no, ast.BinOp) and type(no.op) in OPERADORES:
        if isinstance(no.op, ast.Pow) and abs(_avaliar_no(no.right)) > 100:
            raise ValueError("expoente alto")
        return OPERADORES[type(no.op)](_avaliar_no(no.left), _avaliar_no(no.right))
    raise ValueError("nao eh conta")


def resolver_conta(mensagem):
    texto = unicodedata.normalize("NFKD", mensagem)
    texto = "".join(c for c in texto if not unicodedata.combining(c)).lower()
    for padrao, simbolo in (
        (r"\bdividido\s+por\b", "/"),
        (r"\bdividida\s+por\b", "/"),
        (r"\belevado\s+a\b", "**"),
        (r"\bmais\b", "+"),
        (r"\bmenos\b", "-"),
        (r"\bvezes\b", "*"),
        (r"÷", "/"),
        (r"×", "*"),
    ):
        texto = re.sub(padrao, f" {simbolo} ", texto)
    texto = re.sub(r"(\d)\s*x\s*(\d)", r"\1 * \2", texto)
    texto = re.sub(r"(\d),(\d)", r"\1.\2", texto)
    trechos = re.findall(r"[0-9\.\+\-\*/\(\)\s]+", texto)
    cand = max((t.strip() for t in trechos), key=len, default="")
    if not re.search(r"[\+\-\*/]", cand) or not re.search(r"\d", cand):
        return ""
    if re.fullmatch(r"\d{1,2}/\d{1,2}(/\d{2,4})?", cand):
        return ""
    try:
        res = _avaliar_no(ast.parse(cand, mode="eval"))
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError):
        return ""
    if isinstance(res, float):
        if res.is_integer():
            return str(int(res))
        return f"{res:.4f}".rstrip("0").rstrip(".").replace(".", ",")
    return str(res)


def responder(dados, mensagem):
    dados["ultima_pergunta"] = mensagem.strip()
    conta = resolver_conta(mensagem)
    if conta:
        dados["ultimo_indice"] = None
        dados["ultima_fala"] = conta
        salvar_memoria(dados)
        return conta
    fato = buscar_fato(dados, mensagem)
    if fato:
        dados["ultimo_indice"] = None
        dados["ultima_fala"] = fato
        salvar_memoria(dados)
        return fato
    palavras = extrair_palavras(mensagem)
    melhor_i = None
    mais_iguais = 0
    for i, item in enumerate(dados["respostas"]):
        if not item["respostas"]:
            continue
        iguais = len(palavras & set(item["palavras"]))
        if iguais > mais_iguais:
            mais_iguais = iguais
            melhor_i = i
    if melhor_i is not None:
        item = dados["respostas"][melhor_i]
        opcoes = item["respostas"]
        ultima = dados.get("ultima_fala", "")
        if len(opcoes) > 1 and ultima in opcoes:
            opcoes = [f for f in opcoes if f != ultima]
        fala = random.choice(opcoes)
        if item["palavras"]:
            dados["ultimo_assunto"] = item["palavras"][0]
        dados["ultimo_indice"] = melhor_i
        dados["ultima_fala"] = fala
        salvar_memoria(dados)
        return fala
    if palavras:
        dados["ultimo_assunto"] = next(iter(palavras))
    dados["ultimo_indice"] = None
    dados["ultima_fala"] = ""
    salvar_memoria(dados)
    return ""
