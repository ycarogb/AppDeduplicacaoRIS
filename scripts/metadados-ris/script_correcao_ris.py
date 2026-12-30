import glob
import os
import re
import unicodedata


def normalizar_texto(texto):
  if not texto:
    return ""
  texto = unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode("utf-8")
  texto = re.sub(r"[^a-z0-9]", "", texto.lower())
  return texto


def normalizar_doi(doi):
  if not doi:
    return ""
  doi = doi.lower().strip()
  doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)
  return doi


def ler_arquivo_ris(caminho):
  registros = []
  registro_atual = {}
  tag_atual = None

  with open(caminho, "r", encoding="utf-8", errors="replace") as f:
    for linha in f:
      linha_limpa = linha.rstrip("\r\n")
      if not linha_limpa.strip():
        continue

      # Verifica se a linha começa com uma tag RIS padrão (ex: "TI  - ")
      match = re.match(r"^([A-Z0-9]{2})\s{1,2}-\s?(.*)", linha_limpa)
      if match:
        tag, valor = match.groups()
        valor = valor.strip()
        if tag == "TY":
          registro_atual = {"TY": [valor]}
          tag_atual = "TY"
        elif tag == "ER":
          if registro_atual:
            registros.append(registro_atual)
          registro_atual = {}
          tag_atual = None
        else:
          registro_atual.setdefault(tag, []).append(valor)
          tag_atual = tag
      elif tag_atual and registro_atual:
        # Continuação de linha (comum em resumos AB e títulos TI)
        registro_atual[tag_atual][-1] += " " + linha_limpa.strip()

  return registros


def obter_chave(reg):
  dois = reg.get("DO", [])
  if dois and normalizar_doi(dois[0]):
    return ("DOI", normalizar_doi(dois[0]))
  titulos = reg.get("TI", []) or reg.get("T1", [])
  if titulos and normalizar_texto(titulos[0]):
    return ("TI", normalizar_texto(titulos[0])[:80])
  return None


# 1. Identificar arquivos na pasta
arquivo_final = "ris_final.ris"  # Ajuste se o nome for diferente
todos_ris = [f for f in glob.glob("*.ris") if f != arquivo_final and not f.startswith("corpus_38")]

if not os.path.exists(arquivo_final):
  raise FileNotFoundError(
      f"Arquivo '{arquivo_final}' não encontrado. Verifique o nome do arquivo enviado."
  )

print(f"Lendo selecionados de: {arquivo_final}")
selecionados = ler_arquivo_ris(arquivo_final)
print(f"Total de registros no arquivo final: {len(selecionados)}")

# 2. Indexar todos os registros brutos por DOI e Título normalizado
indice_bruto_doi = {}
indice_bruto_ti = {}

for arq in todos_ris:
  print(f"Indexando base bruta: {arq}")
  for reg in ler_arquivo_ris(arq):
    # Guarda o registro mais rico (com mais tags/caracteres) caso apareça em mais de uma base
    peso_novo = sum(len("".join(v)) for v in reg.values())

    if "DO" in reg:
      d = normalizar_doi(reg["DO"][0])
      if d:
        peso_atual = sum(len("".join(v)) for v in indice_bruto_doi.get(d, {}).values())
        # Prioriza registros que tenham Referências Citadas (CR) ou Resumo (AB)
        bonus_novo = 5000 if "CR" in reg else 0
        bonus_atual = 5000 if "CR" in indice_bruto_doi.get(d, {}) else 0
        if (peso_novo + bonus_novo) > (peso_atual + bonus_atual):
          indice_bruto_doi[d] = reg

    titulos = reg.get("TI", []) or reg.get("T1", [])
    if titulos:
      t = normalizar_texto(titulos[0])[:80]
      if t:
        peso_atual = sum(len("".join(v)) for v in indice_bruto_ti.get(t, {}).values())
        bonus_novo = 5000 if "CR" in reg else 0
        bonus_atual = 5000 if "CR" in indice_bruto_ti.get(t, {}) else 0
        if (peso_novo + bonus_novo) > (peso_atual + bonus_atual):
          indice_bruto_ti[t] = reg

# 3. Enriquecer e padronizar os 38 registros selecionados
registros_limpos = []
enriquecidos = 0

for reg in selecionados:
  d = normalizar_doi(reg["DO"][0]) if "DO" in reg else ""
  t_lista = reg.get("TI", []) or reg.get("T1", [])
  t = normalizar_texto(t_lista[0])[:80] if t_lista else ""

  fonte_rica = indice_bruto_doi.get(d) or indice_bruto_ti.get(t)

  # Começa com os dados da fonte rica (se encontrada) e preserva campos do ris_final
  novo_reg = {}
  if fonte_rica:
    enriquecidos += 1
    for k, v in fonte_rica.items():
      novo_reg[k] = list(v)

  for k, v in reg.items():
    if k not in novo_reg or not novo_reg[k]:
      novo_reg[k] = list(v)

  # Padronizações essenciais para VOSviewer e Biblioshiny
  # 1) Tipo de documento
  ty = novo_reg.get("TY", ["JOUR"])[0]
  if ty.lower() in ["article", "journal article"]:
    novo_reg["TY"] = ["JOUR"]
  elif ty.lower() in ["cpaper", "conference paper"]:
    novo_reg["TY"] = ["CONF"]

  # 2) Periódico (padronizar JO e T2)
  periodico = novo_reg.get("T2") or novo_reg.get("JO") or novo_reg.get("JF")
  if periodico:
    novo_reg["T2"] = periodico
    novo_reg["JO"] = periodico

  # 3) Título (garantir TI)
  if "TI" not in novo_reg and "T1" in novo_reg:
    novo_reg["TI"] = novo_reg["T1"]

  # 4) DOI limpo (sem https://doi.org/)
  if "DO" in novo_reg:
    novo_reg["DO"] = [normalizar_doi(novo_reg["DO"][0])]
  elif d:
    novo_reg["DO"] = [d]

  # 5) Garantir DOI do Zuluaga (2021) se estiver sem DOI
  if "aplicaciondelaprediccionespacial" in t and "DO" not in novo_reg:
    novo_reg["DO"] = ["10.4067/S0718-07642021000400121"]

  registros_limpos.append(novo_reg)

# 4. Salvar o arquivo RIS consolidado e padronizado
arquivo_saida = "corpus_38_limpo.ris"
ordem_tags = [
    "TY", "AU", "TI", "T2", "JO", "PY", "VL", "IS", "SP", "EP",
    "DO", "SN", "AB", "KW", "AD", "C3", "CR", "UR", "DB"
]

with open(arquivo_saida, "w", encoding="utf-8") as out:
  for reg in registros_limpos:
    # Escreve tags na ordem padrão
    for tag in ordem_tags:
      if tag in reg:
        for val in reg[tag]:
          if val.strip():
            out.write(f"{tag}  - {val.strip()}\n")
    # Escreve eventuais outras tags restantes
    for tag, vals in reg.items():
      if tag not in ordem_tags and tag != "ER":
        for val in vals:
          if val.strip():
            out.write(f"{tag}  - {val.strip()}\n")
    out.write("ER  - \n\n")

print(f"\nConcluído! {enriquecidos}/{len(selecionados)} registros foram enriquecidos com metadados completos.")
print(f"Arquivo gerado: {arquivo_saida}")
