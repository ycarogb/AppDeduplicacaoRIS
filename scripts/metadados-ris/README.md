# Padronização de metadados em arquivos RIS

Estes três scripts em Python foram usados na revisão **Como a segurança molda a mobilidade das mulheres em bicicletas compartilhadas: uma revisão sistemática**, de Ycaro Gabriel da Costa Batalha (COPPE/UFRJ). O pesquisador desenvolveu os scripts com apoio de IA generativa para tratar os metadados dos 38 trabalhos lidos na íntegra.

A [aplicação em C#](../../README.md) auxilia na identificação de duplicatas. Os scripts desta pasta trabalham com a seleção já feita pelo pesquisador. O número 38 nos nomes dos arquivos indica o tamanho da seleção usada no estudo. Os scripts aceitam outras quantidades de registros.

## Como testar sem os dados da pesquisa

Use Python 3 com a biblioteca padrão. A versão testada foi a 3.12.14. Na pasta deste README, execute o comando abaixo. No Windows, também é possível usar `py` no lugar de `python`.

```shell
python test_metadados.py
```

O teste cria dois registros de exemplo numa pasta temporária, executa as três etapas e confere os campos resultantes. Usa um DOI da lista de correções para verificar a autoria. Não requer internet nem grava dados na pasta do projeto.

## Como executar com arquivos próprios

1. Crie uma pasta de trabalho e copie para ela os três arquivos `script_*.py`. Guarde as entradas originais em outro local. Cada execução sobrescreve as saídas com os mesmos nomes.
2. Salve a seleção de referências como `ris_final.ris`, em UTF-8. Cada registro deve começar com `TY` e terminar com `ER`.
3. Coloque nessa pasta apenas as fontes RIS que deseja usar para complementar os dados. O primeiro script lê **todos** os demais arquivos `.ris` da pasta, exceto aqueles cujo nome começa com `corpus_38`.
4. Abra o terminal nessa pasta e execute os comandos na ordem indicada.

```shell
python script_correcao_ris.py
python script_correcao_AB_ris_final.py
python script_correcao_final.py
```

| Script | Entrada | Saída |
| --- | --- | --- |
| [script_correcao_ris.py](script_correcao_ris.py) | `ris_final.ris` e fontes RIS | `corpus_38_limpo.ris` |
| [script_correcao_AB_ris_final.py](script_correcao_AB_ris_final.py) | `corpus_38_limpo.ris` | `corpus_38_vosviewer.ris` |
| [script_correcao_final.py](script_correcao_final.py) | `corpus_38_vosviewer.ris` | `corpus_38_final_pronto.ris` |

## Critérios e limites

**1. Correspondência entre referências.** O primeiro script busca o DOI normalizado e, se necessário, os 80 primeiros caracteres do título normalizado. Entre as fontes que coincidem, prioriza registros com maior volume de texto e atribui peso adicional ao campo de referências citadas (`CR`). A fonte escolhida tem precedência sobre a seleção. O script uniformiza os campos de periódico (`T2`, `JO` e `JF`), título, DOI e tipo de documento. Também inclui uma regra específica para preencher um DOI ausente no estudo de Zuluaga (2021). Revise as correspondências por título, sobretudo quando há títulos semelhantes.

**2. Campos repetidos.** O segundo script mantém o primeiro valor distinto preenchido nos campos definidos em `tags_unicas`. Para resumos (`AB`), dá preferência ao primeiro texto que não começa com “Resumo” ou “Resumen”. Essa regra não identifica o idioma de forma conclusiva. Autores (`AU`) e palavras-chave (`KW`) podem ter várias ocorrências.

**3. Autoria e complementação dos dados.** O terceiro script substitui o campo de autoria por uma sequência de campos `AU` para os 14 DOIs de `CORRECOES_AUTORES`. Trata-se de uma lista específica desta revisão. Para outros trabalhos, confira os nomes e a ordem de autoria antes de adaptar o dicionário.

**Acesso à rede.** Quando há DOI e falta o campo de resumo, o terceiro script envia o DOI ao OpenAlex. Se disponíveis, aproveita o resumo e, quando também faltam, as palavras-chave. Uma consulta malsucedida gera um aviso e o processamento continua. A disponibilidade e o conteúdo dos metadados externos podem variar. Confira as saídas antes de importá-las.

## Conferência com os arquivos da revisão

Na verificação local, a primeira etapa usou `ris_final.ris` e as seguintes fontes presentes no acervo da pesquisa.

- `ris_scopus.ris`, `ris_wos.ris`, `ris_scielo2.ris`, `ris_scielo3.ris`, `ris_capes.ris` e `ris_bdtd.ris`
- `ris_total.ris`, `referencias_mantidas_apos_deduplicacao.ris` e `referencias_para_leitura_completa.ris`

As duas primeiras saídas coincidiram com as versões arquivadas após a uniformização das quebras de linha. Na terceira etapa, com a consulta externa bloqueada para o teste, os 38 registros conservaram a mesma sequência de autores da versão arquivada. Em três registros houve diferenças restritas aos campos de resumo ou palavras-chave. A seleção das fontes importa. Usar apenas os seis primeiros arquivos produziu diferenças em 14 dos 38 registros já na primeira etapa.

Os arquivos RIS da pesquisa e os textos dos estudos permanecem fora desta pasta. Na versão pública, o terceiro script recebeu a extensão `.py` e o identificador de contato nas requisições foi substituído pelo endereço do repositório. Os comentários foram ajustados sem alterar as regras de tratamento.
