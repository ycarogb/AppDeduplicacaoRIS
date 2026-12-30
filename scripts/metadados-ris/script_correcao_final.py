import re
import urllib.request
import json

arquivo_entrada = "corpus_38_vosviewer.ris"
arquivo_saida = "corpus_38_final_pronto.ris"

# Correções de autoria específicas dos 14 DOIs listados nesta revisão
CORRECOES_AUTORES = {
    "10.1016/j.trd.2025.105090": ["Zhou, Maozhen", "Yang, Ziqi", "Li, Xinghua", "Teng, Lu", "Guo, Yuntao"],
    "10.47197/retos.v48.96843": ["Pans, Miquel", "Antón-González, Laura", "Villarrasa-Sapiña, Israel"],
    "10.3141/2387-13": ["Buck, Darren", "Buehler, Ralph", "Happ, Patricia", "Rawls, Bradley", "Chung, Payton", "Borecki, Natalie"],
    "10.1177/0885412220966732": ["Dill, Jennifer", "McNeil, Nathan"],
    "10.3390/su12187600": ["Grasso, Susan Hull", "Barnes, Philip", "Chavis, Celeste"],
    "10.1016/j.tra.2020.06.009": ["Böcker, Lars", "Priya Uteng, Tanu", "Throndsen, Torstein", "Anderson, Ellinor"],
    "10.1016/j.trc.2015.01.030": ["Zhao, Jinbao", "Deng, Wei", "Wang, Jian"],
    "10.1016/j.ccs.2023.100503": ["Kutela, Boniphace", "Kidando, Emmanuel", "Langa, Neema", "Novat, Norris", "Mwende, Sia", "Kitali, Angela E."],
    "10.1177/23998083241258521": ["Chen, Guiyu", "Li, Chaosu"],
    "10.1016/j.rtbm.2025.101445": ["Ma, Xinwei", "Li, Jiaao", "Liu, Zhenyu", "Tian, Xiaolin", "Ji, Yanjie", "Cheng, Long"],
    "10.1016/j.jtrangeo.2019.02.003": ["Wang, Kailai", "Akar, Gulsah"],
    "10.1016/j.cities.2024.104822": ["Fortes, Laura M.", "Freitas, Flavio Soares de", "Giannotti, Mariana"],
    "10.1016/j.jcmr.2024.100025": ["Bean, Richard", "Pojani, Dorina", "Corcoran, Jonathan"],
    "10.1016/j.tra.2023.103581": ["Narayanan, Santhanakrishnan", "Antoniou, Constantinos"]
}

def reconstruir_abstract(inverted_index):
    if not inverted_index:
        return ""
    palavras = {}
    for word, positions in inverted_index.items():
        for pos in positions:
            palavras[pos] = word
    return " ".join(palavras[i] for i in sorted(palavras.keys()))

def buscar_openalex(doi):
    url = f"https://api.openalex.org/works/https://doi.org/{doi}"
    req = urllib.request.Request(url, headers={"User-Agent": "AppDeduplicacaoRIS (+https://github.com/ycarogb/AppDeduplicacaoRIS)"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            keywords = [k["display_name"] for k in data.get("keywords", []) if k.get("display_name")]
            if not keywords:
                keywords = [c["display_name"] for c in data.get("concepts", [])[:6] if c.get("display_name")]
            abstract = reconstruir_abstract(data.get("abstract_inverted_index"))
            return {"KW": keywords, "AB": [abstract] if abstract else []}
    except Exception as e:
        print(f"Aviso ao consultar {doi}: {e}")
        return {}

registros = []
reg_atual = {}
tag_atual = None

with open(arquivo_entrada, "r", encoding="utf-8") as f:
    for linha in f:
        linha_limpa = linha.rstrip("\r\n")
        if not linha_limpa.strip():
            continue
        match = re.match(r"^([A-Z0-9]{2})\s{1,2}-\s?(.*)", linha_limpa)
        if match:
            tag, val = match.groups()
            if tag == "TY":
                reg_atual = {"TY": [val.strip()]}
                tag_atual = "TY"
            elif tag == "ER":
                registros.append(reg_atual)
                reg_atual = {}
                tag_atual = None
            else:
                reg_atual.setdefault(tag, []).append(val.strip())
                tag_atual = tag
        elif tag_atual and reg_atual:
            reg_atual[tag_atual][-1] += " " + linha_limpa.strip()

tags_unicas = ["TI", "T2", "JO", "PY", "VL", "IS", "SP", "EP", "DO", "SN", "AB"]

for reg in registros:
    doi = reg.get("DO", [""])[0].strip().lower()

    # 1. Aplicar separação exata de autores
    if doi in CORRECOES_AUTORES:
        reg["AU"] = CORRECOES_AUTORES[doi]

    # 2. Buscar resumo e palavras-chave se ainda estiverem ausentes
    if "AB" not in reg and doi:
        print(f"Completando metadados via API para DOI: {doi}...")
        dados_api = buscar_openalex(doi)
        if dados_api.get("AB"):
            reg["AB"] = dados_api["AB"]
        if dados_api.get("KW") and "KW" not in reg:
            reg["KW"] = dados_api["KW"]

    # 3. Garantir campos únicos para o VOSviewer
    for tag in tags_unicas:
        if tag in reg and len(reg[tag]) > 1:
            unicos = list(dict.fromkeys([v.strip() for v in reg[tag] if v.strip()]))
            reg[tag] = [unicos[0]]

with open(arquivo_saida, "w", encoding="utf-8") as out:
    for reg in registros:
        for tag, vals in reg.items():
            if tag != "ER":
                for val in vals:
                    if val.strip():
                        out.write(f"{tag}  - {val.strip()}\n")
        out.write("ER  - \n\n")

print(f"\nConcluído! Arquivo definitivo salvo em: {arquivo_saida} ({len(registros)} registros).")
