import re

arquivo_entrada = "corpus_38_limpo.ris"
arquivo_saida = "corpus_38_vosviewer.ris"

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

# Garantir tags únicas obrigatórias no VOSviewer (AB, TI, PY, DO, JO, T2)
tags_unicas = ["TI", "T2", "JO", "PY", "VL", "IS", "SP", "EP", "DO", "SN", "AB"]

for reg in registros:
    for tag in tags_unicas:
        if tag in reg and len(reg[tag]) > 1:
            # Remove duplicatas exatas mantendo a ordem
            unicos = list(dict.fromkeys([v.strip() for v in reg[tag] if v.strip()]))
            # Se for AB (resumo), prioriza o resumo em inglês (que não começa com "Resumen" ou "Resumo")
            if tag == "AB":
                em_ingles = [u for u in unicos if not u.lower().startswith(("resumen", "resumo"))]
                reg[tag] = [em_ingles[0]] if em_ingles else [unicos[0]]
            else:
                reg[tag] = [unicos[0]]

with open(arquivo_saida, "w", encoding="utf-8") as out:
    for reg in registros:
        for tag, vals in reg.items():
            if tag != "ER":
                for val in vals:
                    if val.strip():
                        out.write(f"{tag}  - {val.strip()}\n")
        out.write("ER  - \n\n")

print(f"Sucesso! Arquivo corrigido salvo em: {arquivo_saida} ({len(registros)} registros).")
