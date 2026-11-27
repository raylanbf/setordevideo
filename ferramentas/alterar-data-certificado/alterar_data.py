#!/usr/bin/env python3
"""
Altera a data (dia / mês / ano) dos certificados PDF da Pedilar
gerados no Canva, sem mexer em mais nada do arquivo.

Uso:
    python alterar_data.py --data 27/11/2025 certificado.pdf
    python alterar_data.py --data 27/11/2025 pasta_com_pdfs/
    python alterar_data.py --data 27/11/2025 --ano-avaliacao 2025 *.pdf

Por padrão os arquivos corrigidos vão para a pasta "corrigidos/" ao lado
de cada original (os originais não são alterados). Use --saida para
escolher outra pasta ou --sobrescrever para substituir os originais.
"""
import argparse
import re
import sys
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:  # versões antigas
    try:
        import fitz
    except ImportError:
        sys.exit("Instale a dependência primeiro:  pip install pymupdf")

PASTA = Path(__file__).resolve().parent
FONTE = PASTA / "OpenSans-Regular.ttf"  # mesma fonte usada no certificado
NUM = re.compile(r"^\d+$")


def spans_numericos(pagina):
    out = []
    for bloco in pagina.get_text("dict")["blocks"]:
        for linha in bloco.get("lines", []):
            for s in linha["spans"]:
                t = s["text"].strip()
                if NUM.match(t):
                    out.append({**s, "text": t, "rect": fitz.Rect(s["bbox"])})
    return out


def localizar_campos(pagina):
    """Retorna (dia, mes, ano, ano_avaliacao) — spans encontrados na página."""
    nums = spans_numericos(pagina)
    altura = pagina.rect.height

    # Linha "BELO HORIZONTE, __ DE __ DE ____": números na metade de baixo,
    # alinhados na mesma altura (±10 pt), ordenados da esquerda p/ direita.
    baixo = [s for s in nums if s["rect"].y0 > altura * 0.6]
    linha_data = None
    for ref in baixo:
        grupo = [s for s in baixo if abs(s["origin"][1] - ref["origin"][1]) < 10]
        if len(grupo) == 3:
            linha_data = sorted(grupo, key=lambda s: s["rect"].x0)
            break
    if not linha_data:
        return None

    dia, mes, ano = linha_data
    if not (len(dia["text"]) <= 2 and len(mes["text"]) <= 2 and len(ano["text"]) == 4):
        return None

    # "fornecedores do ano de ____": ano com 4 dígitos acima da linha da data
    acima = [s for s in nums if len(s["text"]) == 4 and s["rect"].y1 < dia["rect"].y0
             and s["rect"].y0 > altura * 0.4]
    ano_aval = acima[0] if len(acima) == 1 else None
    return dia, mes, ano, ano_aval


def trocar(pagina, span, novo_texto, fonte):
    """Remove o texto antigo e escreve o novo centralizado no mesmo lugar."""
    r = span["rect"]
    # margem interna pequena para não encostar em textos vizinhos
    pagina.add_redact_annot(fitz.Rect(r.x0 + 0.5, r.y0 + 1, r.x1 - 0.5, r.y1 - 1), fill=False)
    return (span, novo_texto, fonte)


def escrever(pagina, pendentes, fonte):
    pagina.insert_font(fontname="certfont", fontfile=str(FONTE))
    for span, texto, _ in pendentes:
        tam = span["size"]
        largura = fonte.text_length(texto, fontsize=tam)
        centro = (span["rect"].x0 + span["rect"].x1) / 2
        x = centro - largura / 2
        y = span["origin"][1]
        cor = span["color"]
        rgb = ((cor >> 16) & 255) / 255, ((cor >> 8) & 255) / 255, (cor & 255) / 255
        pagina.insert_text((x, y), texto, fontname="certfont", fontsize=tam, color=rgb)


def processar(arquivo, destino, dia, mes, ano, ano_aval, zero_esquerda):
    doc = fitz.open(arquivo)
    pagina = doc[0]
    campos = localizar_campos(pagina)
    if not campos:
        doc.close()
        return "IGNORADO (não está no formato esperado)"
    s_dia, s_mes, s_ano, s_aval = campos
    antes = f"{s_dia['text']}/{s_mes['text']}/{s_ano['text']}"

    fmt = "{:02d}" if zero_esquerda else "{:d}"
    fonte = fitz.Font(fontfile=str(FONTE))
    pend = [
        trocar(pagina, s_dia, fmt.format(dia), fonte),
        trocar(pagina, s_mes, fmt.format(mes), fonte),
        trocar(pagina, s_ano, str(ano), fonte),
    ]
    extra = ""
    if ano_aval is not None:
        if s_aval is None:
            extra = " | aviso: campo 'ano de' não encontrado"
        else:
            pend.append(trocar(pagina, s_aval, str(ano_aval), fonte))
            extra = f" | ano avaliação {s_aval['text']} -> {ano_aval}"

    # remove só o texto; mantém imagens, linhas e fundo intactos
    pagina.apply_redactions(
        images=fitz.PDF_REDACT_IMAGE_NONE,
        graphics=getattr(fitz, "PDF_REDACT_LINE_ART_NONE", 0),
        text=getattr(fitz, "PDF_REDACT_TEXT_REMOVE", 0),
    )
    escrever(pagina, pend, fonte)

    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp.pdf")
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    tmp.replace(destino)
    return f"OK  {antes} -> {fmt.format(dia)}/{fmt.format(mes)}/{ano}{extra}"


def main():
    ap = argparse.ArgumentParser(description="Altera a data dos certificados PDF.")
    ap.add_argument("caminhos", nargs="+", help="arquivos PDF ou pastas")
    ap.add_argument("--data", required=True, help="nova data, ex.: 27/11/2025")
    ap.add_argument("--ano-avaliacao", type=int,
                    help="também troca o ano em 'fornecedores do ano de ____'")
    ap.add_argument("--saida", help="pasta de saída (padrão: <pasta do PDF>/corrigidos)")
    ap.add_argument("--sobrescrever", action="store_true", help="substitui os arquivos originais")
    ap.add_argument("--sem-zero", action="store_true", help="escreve 5/3 em vez de 05/03")
    a = ap.parse_args()

    m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", a.data.strip())
    if not m:
        sys.exit("Data inválida. Use o formato DD/MM/AAAA.")
    dia, mes, ano = map(int, m.groups())
    if not (1 <= dia <= 31 and 1 <= mes <= 12):
        sys.exit("Data inválida.")

    pdfs = []
    for c in map(Path, a.caminhos):
        if c.is_dir():
            pdfs += sorted(p for p in c.glob("*.pdf") if p.parent.name != "corrigidos")
        elif c.suffix.lower() == ".pdf" and c.exists():
            pdfs.append(c)
        else:
            print(f"não encontrado: {c}")
    if not pdfs:
        sys.exit("Nenhum PDF encontrado.")

    ok = 0
    for pdf in pdfs:
        if a.sobrescrever:
            dest = pdf
        else:
            base = Path(a.saida) if a.saida else pdf.parent / "corrigidos"
            dest = base / pdf.name
        try:
            res = processar(pdf, dest, dia, mes, ano, a.ano_avaliacao, not a.sem_zero)
        except Exception as e:  # segue para o próximo arquivo
            res = f"ERRO: {e}"
        ok += res.startswith("OK")
        print(f"{pdf.name}: {res}")
    print(f"\n{ok}/{len(pdfs)} arquivo(s) alterado(s).")


if __name__ == "__main__":
    main()
