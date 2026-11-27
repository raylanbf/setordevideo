# Alterar data dos certificados (PDF)

Troca **somente a data** (dia / mês / ano da linha "BELO HORIZONTE, __ DE __ DE ____")
dos certificados de reconhecimento gerados no Canva. Nome, CNPJ, imagens, assinatura
e linhas ficam intactos. O texto novo usa a mesma fonte do certificado (Open Sans).

## Instalação (uma vez)

```bash
pip install -r requirements.txt
```

## Uso

Uma pasta inteira de certificados:

```bash
python alterar_data.py --data 27/11/2025 "C:/caminho/dos/certificados"
```

Um ou mais arquivos:

```bash
python alterar_data.py --data 27/11/2025 cert1.pdf cert2.pdf
```

Os arquivos corrigidos são salvos em `corrigidos/` (os originais não são tocados).

Opções:

| opção | o que faz |
|---|---|
| `--ano-avaliacao 2025` | também troca o ano em "fornecedores do ano de ____" |
| `--saida PASTA` | salva os corrigidos em outra pasta |
| `--sobrescrever` | substitui os arquivos originais |
| `--sem-zero` | escreve `5` em vez de `05` |

PDFs que não estiverem nesse formato são ignorados e aparecem como `IGNORADO` no resumo.

`OpenSans-Regular.ttf` é distribuída sob a SIL Open Font License 1.1.

## Versão no navegador (`editor.html`)

Abra `editor.html` no navegador: arraste os PDFs, escolha a nova data e baixe os
corrigidos (um a um ou todos num .zip). Nada é enviado para servidor; o
processamento acontece no próprio navegador.

O editor também pode trocar a porcentagem ("pontuação maior ou igual a ___%").
Como essa frase faz parte da imagem de fundo do modelo, o trecho é coberto e
reescrito com Montserrat Medium (`Montserrat-Medium.ttf`, SIL OFL 1.1), na mesma
posição. Só funciona em páginas A4 deitadas deste modelo do Canva. O texto antigo da data é removido do
PDF (não fica escondido por baixo) e o novo é escrito com a mesma fonte.
